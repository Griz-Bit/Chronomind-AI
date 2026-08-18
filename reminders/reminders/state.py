import time
import reflex as rx
from datetime import date, datetime
from .checklist_manager import get_tasks_for_date, load_all_tasks, save_all_tasks
from .aws_functions import bedrock_runtime, generate_speech_audio, create_prompt, execute_db_query, add_chat_log_db

class ChatState(rx.State):
    question: str
    chat_history: list[tuple[str, str]]
    audio_url: str = ""
    is_generating_audio: bool = False
    is_playing: bool = False

    def set_question(self, value: str):
        self.question = value

    def ask_txt_question(self):
        if not self.question.strip():
            return

        self.respond()
        
        return rx.redirect("/chat")

    def respond(self):
        if not self.question.strip():
            return

        # prompt injection
        prompt = create_prompt(self.question)

        try:
            # send to claude on aws bedrock
            response_obj = bedrock_runtime.converse(
                modelId="jp.anthropic.claude-sonnet-4-5-20250929-v1:0",  # or amazon.nova-micro-v1:0
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": 500, "temperature": 0.7},
            )
            ai_response = response_obj["output"]["message"]["content"][0]["text"]
        except Exception as e:
            ai_response = f"Bedrock Error: {str(e)}"

        # append completed msg pair to history
        add_chat_log_db(self.question, ai_response)
        self.chat_history.append((self.question, ai_response))

    def speak(self, text: str):
        if not text.strip():
            return

        self.is_generating_audio = True
        self.is_playing = False
        yield

        try:
            base_url = generate_speech_audio(text)
            # Cache-busting URL
            self.audio_url = f"{base_url}?t={int(time.time() * 1000)}"
            # Setting is_playing to True tells rx.audio to start playing on the client
            self.is_playing = True
        except Exception as e:
            print(f"Audio generation failed: {e}")
        finally:
            self.is_generating_audio = False

    def reset_audio_state(self):
        self.is_playing = False
        self.audio_url = ""

    def clear(self):
        self.chat_history = []

class ChecklistState(rx.State):
    selected_date: str = str(date.today())
    tasks: list[dict] = []
    new_task_title: str = ""

    def set_new_task_title(self, val: str):
        self.new_task_title = val

    def set_date(self, new_date):
        if not new_date:
            return

        if isinstance(new_date, list) and len(new_date) > 0:
            new_date = new_date[0]

        if isinstance(new_date, (date, datetime)):
            self.selected_date = new_date.strftime("%Y-%m-%d")
        elif isinstance(new_date, str):
            self.selected_date = new_date.split("T")[0]
        else:
            self.selected_date = str(new_date).split("T")[0]

        self.load_tasks()

    def on_load(self):
        self.load_tasks()

    def load_tasks(self):
        self.tasks = get_tasks_for_date(self.selected_date)

    def toggle_task(self, task_id: str):
        all_tasks = load_all_tasks()
        for task in all_tasks:
            if task["id"] == task_id:
                task["is_completed"] = True
                query = """
                UPDATE tasks
                SET is_completed = %s
                WHERE id = %s;
                """
                execute_db_query(query, (True, task_id))
                break
        save_all_tasks(all_tasks)
        self.load_tasks()

    def add_new_task(self):
        if not self.new_task_title.strip():
            return
        
        all_tasks = load_all_tasks()
        task_id = str(len(all_tasks) + 1)

        new_task = {
            "id": task_id,
            "title": self.new_task_title,
            "scheduled_date": self.selected_date,
            "is_meeting": False,
            "is_completed": False,
            "is_missed_meeting": False
        }

        query = """
        INSERT INTO tasks (id, title, scheduled_date, is_meeting, is_completed, is_missed_meeting)
        VALUES (%s, %s, %s, %s, %s, %s);
        """
        execute_db_query(
            query,
            (
                new_task["id"],
                new_task["title"],
                str(new_task["scheduled_date"]),
                new_task["is_meeting"],
                new_task["is_completed"],
                new_task["is_missed_meeting"],
            ),
        )

        all_tasks.append(new_task)
        save_all_tasks(all_tasks)
        self.new_task_title = ""
        self.load_tasks()