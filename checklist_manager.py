import json
import os
from datetime import date
from typing import List, Dict, Any
from pydantic import BaseModel
from .aws_functions import execute_db_query

DATA_FILE = "checklist.json"

class ChecklistItem(BaseModel):
    id: str
    title: str
    scheduled_date: str  # YYYY-MM-DD
    is_meeting: bool = False
    is_completed: bool = False
    is_missed_meeting: bool = False

def load_all_tasks() -> List[Dict[str, Any]]:
    # loads tasks from JSON file, or creates a default file if it doesn't exist
    if not os.path.exists(DATA_FILE):
        default_data = [
            {
                "id": "1",
                "title": "Set up CockroachDB vector schema",
                "scheduled_date": str(date.today()),
                "is_meeting": False,
                "is_completed": False,
                "is_missed_meeting": False
            },
            {
                "id": "2",
                "title": "Bedrock Agentic Integration Sync",
                "scheduled_date": str(date.today()),
                "is_meeting": True,
                "is_completed": False,
                "is_missed_meeting": False
            }
        ]
        save_all_tasks(default_data)
        return default_data

    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading JSON data: {e}")
        return []

def get_incomplete_tasks() -> list[dict]:
    tasks = load_all_tasks()
    return [task for task in tasks if not task.get("is_completed", False)]

def save_all_tasks(tasks: List[Dict[str, Any]]) -> None:
    # saves current task list to JSON file
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f, indent=4)

def get_tasks_for_date(selected_date_str: str) -> List[Dict[str, Any]]:
    # applies rollover rules and returns tasks for requested date
    all_tasks = load_all_tasks()
    today_str = str(date.today())
    updated = False

    processed_tasks = []
    for task in all_tasks:
        # skip completed tasks for active UI rendering
        if task.get("is_completed"):
            processed_tasks.append(task)
            continue

        # rollover logic: if task was scheduled before today and isn't completed
        if task["scheduled_date"] < today_str:
            task["scheduled_date"] = today_str
            updated = True
            
            # handle meetings vs standard tasks
            if task.get("is_meeting") and not task.get("is_missed_meeting"):
                task["is_missed_meeting"] = True

                # update meeting attribute if it's a missed meeting 
                query = """
                UPDATE tasks
                SET scheduled_date = %s, is_missed_meeting = %s
                WHERE id = %s;
                """
                execute_db_query(query, (today_str, True, task["id"]))

                # update text for missed meeting
                if not task["title"].startswith("Missed Meeting:"):
                    task["title"] = f"Missed Meeting: {task['title']}"
            else:
                # only update date if it's just a rollover task
                query = """
                UPDATE tasks
                SET scheduled_date = %s
                WHERE id = %s;
                """
                execute_db_query(query, (today_str, task["id"]))

        processed_tasks.append(task)

    if updated:
        save_all_tasks(processed_tasks)

    # Return active items for requested date
    return [
        t for t in processed_tasks 
        if t["scheduled_date"] == selected_date_str and not t.get("is_completed", False)
    ]