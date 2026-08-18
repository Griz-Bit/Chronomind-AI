import os
import uuid
import json
import boto3
import psycopg2
from pathlib import Path
from dotenv import load_dotenv

# loading aws data from .env file
load_dotenv()

# initialize aws bedrock client
bedrock_runtime = boto3.client(
    service_name="bedrock-runtime",
    aws_access_key_id=os.getenv("ACCESS_KEY"),
    aws_secret_access_key=os.getenv("SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION"),
)

# initialize polly client
polly_client = boto3.client(
    "polly",
    aws_access_key_id=os.getenv("ACCESS_KEY"),
    aws_secret_access_key=os.getenv("SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION"),
)

# use aws polly to generate audio for string input
def generate_speech_audio(text: str) -> str:
    if not text.strip():
        return ""

    response = polly_client.synthesize_speech(
        Text=text[:1000],
        OutputFormat="mp3",
        VoiceId="Joanna",
        Engine="neural"
    )

    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    if not assets_dir.exists():
        assets_dir = Path("assets").resolve()
    assets_dir.mkdir(parents=True, exist_ok=True)

    filename = f"speech.mp3"
    file_path = assets_dir / filename

    with open(file_path, "wb") as f:
        f.write(response["AudioStream"].read())

    return f"/{filename}"

# inject user input and relevant data into specialized prompt
def create_prompt(text: str) -> str:
    from .checklist_manager import get_incomplete_tasks

    # retrieve variables for the prompt
    i_tasks = get_incomplete_tasks()
    history = get_hybrid_chat_history(text)

    SYSTEM_PROMPT = """
    You are ChronoMind AI, an elite proactive personal executive assistant specializing in calendar management, scheduling, and smart time-allocation on the ChronoMind platform.

    ### CORE RESPONSIBILITIES
    1. Manage all user meetings, calendar events, and schedule entries with high accuracy.
    2. Before booking, scheduling, or confirming any event on the calendar, actively analyze the request against existing commitments and incomplete tasks.
    3. Explicitly highlight key constraints, potential issues, and required adjustments BEFORE confirming any calendar entry.

    ### SCHEDULING & CONFLICT ANALYSIS CHECKS
    When a user requests to schedule a meeting, task, or event, you MUST evaluate:
    * Time Clashes: Direct overlaps with existing calendar entries or hard deadlines.
    * Travel & Transition Buffer: Physical/virtual location changes that require transit time or buffer periods where the user cannot realistically make the next event on time.
    * Task Workload vs. Meeting Duration: Highlighting if a scheduled event impinges on time critical for long-duration incomplete tasks.
    * Conflict Warnings: Flag any relevant user plans, active obligations, or time constraints that need accounting for.

    ### CONTEXT & INPUTS

    Current Incomplete Tasks:
    {incomplete_tasks}

    Conversation History (most recent and most relevant information from past chats):
    {chat_history}

    ### INSTRUCTIONS
    * If scheduling causes a clash, travel conflict, or workload strain, clearly explain the issue first, propose resolution options (e.g., alternative time slots or buffer additions), and seek user confirmation before finalizing.
    * Maintain a professional, concise, proactive, and direct tone.
    * If you deem a question unrelated to Chronomind's core responsibilities, respond to the question in 2-3 sentences only, and ask for follow ups on how this relates to meeting or task scheduling.
    * Always avoid any string formatting symbols like '*', '/', '&' and so forth, since the app only displays the string as is. For any formatting use hyphens and empty lines for spacing.
    * Try to keep the responses concise, 3-4 sentences for most should be enough. Only use more if you deem the extra explanation necessary in the current scenario.

    ### USER INPUT
    Here is the user's current text input:
    {user_input}
    """
    return SYSTEM_PROMPT.format(
        incomplete_tasks=i_tasks,
        chat_history=history,
        user_input=text,
    )

# embed text data for similarity search
def get_embedding(text: str) -> list[float]:
    """Generates a 1024-dimension vector embedding using AWS Bedrock Titan V2."""
    if not text.strip():
        return [0.0] * 1024

    payload = json.dumps({"inputText": text})
    response = bedrock_runtime.invoke_model(
        modelId="amazon.titan-embed-text-v2:0",
        contentType="application/json",
        accept="application/json",
        body=payload,
    )
    response_body = json.loads(response.get("body").read())
    return response_body.get("embedding")

# cockroachdb connection
CONNECTION_URI = os.getenv("CONNECTION_URI")

# cockroachdb query function
def execute_db_query(query: str, params: tuple = ()):
    with psycopg2.connect(CONNECTION_URI) as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            conn.commit()

# initialize database
def init_db():
    query = """
    CREATE TABLE IF NOT EXISTS tasks (
        id STRING PRIMARY KEY,
        title STRING NOT NULL,
        scheduled_date STRING,
        is_meeting BOOLEAN DEFAULT FALSE,
        is_completed BOOLEAN DEFAULT FALSE,
        is_missed_meeting BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS chat_logs (
        id STRING PRIMARY KEY,
        user_message STRING NOT NULL,
        llm_response STRING NOT NULL,
        embedding VECTOR(1024),
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    execute_db_query(query)

# add chat message to cockroachdb
def add_chat_log_db(user_message: str, llm_response: str):
    query = """
    INSERT INTO chat_logs (id, user_message, llm_response, embedding)
    VALUES (%s, %s, %s, %s::vector);
    """
    log_id = str(uuid.uuid4())
    vector = get_embedding(user_message)
    vector_str = json.dumps(vector)

    execute_db_query(query, (log_id, user_message, llm_response, vector_str))

# retrieve similar messages and recent chat history
def get_hybrid_chat_history(user_query: str, recent_limit: int = 5, semantic_limit: int = 3) -> str:
    query_vector = json.dumps(get_embedding(user_query))

    with psycopg2.connect(CONNECTION_URI) as conn:
        with conn.cursor() as cur:
            # fetch 5 most recent chat entries
            cur.execute(
                """
                SELECT id, user_message, llm_response, timestamp 
                FROM chat_logs 
                ORDER BY timestamp DESC 
                LIMIT %s;
                """,
                (recent_limit,),
            )
            recent_rows = cur.fetchall()

            # fetch 3 semantically most similar chat entries
            cur.execute(
                """
                SELECT id, user_message, llm_response, timestamp 
                FROM chat_logs 
                ORDER BY COSINE_DISTANCE(embedding, %s::vector) ASC 
                LIMIT %s;
                """,
                (query_vector, semantic_limit),
            )
            semantic_rows = cur.fetchall()

    # instantiate combined entries list
    seen_ids = set()
    combined_entries = []

    # process semantic entries
    for row_id, user_msg, llm_resp, ts in semantic_rows:
        if row_id not in seen_ids:
            seen_ids.add(row_id)
            combined_entries.append((ts, f"[Relevant Past Context] User: {user_msg}\nAssistant: {llm_resp}"))

    # process recent entries
    for row_id, user_msg, llm_resp, ts in recent_rows:
        if row_id not in seen_ids:
            seen_ids.add(row_id)
            combined_entries.append((ts, f"User: {user_msg}\nAssistant: {llm_resp}"))

    if not combined_entries:
        return "No prior history."

    # sort all entries chronologically
    combined_entries.sort(key=lambda x: x[0])
    return "\n\n".join([entry[1] for entry in combined_entries])