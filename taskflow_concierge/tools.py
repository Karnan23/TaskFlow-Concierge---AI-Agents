"""
tools.py — Function tools used by the TaskFlow Concierge agents.

ADK auto-generates each tool's schema from the function signature, type hints,
and docstring, so keep these accurate and descriptive — the LLM reads them
to decide when and how to call each tool.
"""

from . import db

db.init_db()


# ---------- Scheduler Agent tools ----------

def list_tasks(status: str = "all") -> dict:
    """Lists the user's tasks.

    Args:
        status: Filter by status. One of "all", "pending", or "completed".

    Returns:
        A dict with a "tasks" list, each containing id, title, category,
        priority, status, and scheduled_time.
    """
    tasks = db.fetch_all_tasks(status)
    return {"status": "success", "count": len(tasks), "tasks": tasks}


def create_task(title: str, category: str, priority: str = "medium") -> dict:
    """Creates a new task.

    Args:
        title: Short description of the task.
        category: Subject/category, e.g. "Python", "Flask", "AI", "Java", "Career".
        priority: One of "low", "medium", "high".

    Returns:
        A dict confirming creation with the new task's id.
    """
    new_id = db.insert_task(title, category, priority)
    return {"status": "success", "task_id": new_id, "message": f"Created task '{title}'."}


def reschedule_task(task_id: int, new_time_iso: str) -> dict:
    """Reschedules an existing task to a new date/time.

    Args:
        task_id: The numeric id of the task to reschedule.
        new_time_iso: New scheduled time in ISO 8601 format, e.g. "2026-06-25T18:00:00".

    Returns:
        A dict indicating whether the update succeeded.
    """
    ok = db.update_task_schedule(task_id, new_time_iso)
    if ok:
        return {"status": "success", "message": f"Task {task_id} rescheduled to {new_time_iso}."}
    return {"status": "error", "message": f"No task found with id {task_id}."}


def complete_task(task_id: int) -> dict:
    """Marks a task as completed.

    Args:
        task_id: The numeric id of the task to complete.

    Returns:
        A dict indicating whether the update succeeded.
    """
    ok = db.mark_task_completed(task_id)
    if ok:
        return {"status": "success", "message": f"Task {task_id} marked completed."}
    return {"status": "error", "message": f"No task found with id {task_id}."}


# ---------- Insight Agent tools ----------

def get_productivity_insights() -> dict:
    """Computes per-category completion stats to surface productivity patterns.

    Returns:
        A dict mapping each category to its total task count, completed count,
        and completion_rate (percentage).
    """
    stats = db.category_stats()
    return {"status": "success", "category_stats": stats}


# ---------- Action Agent tools (sensitive — security gate) ----------

def find_task_by_title(title_query: str) -> dict:
    """Searches tasks by a partial title match. Use this BEFORE delete_task
    whenever the user refers to a task by name instead of by numeric id.

    Args:
        title_query: A word or phrase from the task title, e.g. "resume".

    Returns:
        A dict with "matches": a list of tasks (id, title, category, status)
        whose title contains title_query (case-insensitive). If exactly one
        match is found, use its id directly. If multiple matches, ask the
        user which one they mean. If zero matches, tell the user you couldn't
        find it and ask them to check the title.
    """
    matches = db.search_tasks_by_title(title_query)
    return {"status": "success", "count": len(matches), "matches": matches}


def send_daily_report(confirm: bool = False) -> dict:
    """Sends (simulates sending) the user's daily productivity report.

    SECURITY GATE: This is a sensitive action. When called with confirm=False
    (the default), it only returns a PREVIEW of the report and does not send
    anything. It must be called again with confirm=True — and only after the
    user has explicitly approved the preview in the conversation — to actually
    "send" it.

    Args:
        confirm: Must be True to actually send. False just previews.

    Returns:
        A dict with either a "preview" (confirm=False) or "sent" (confirm=True) report.
    """
    stats = db.category_stats()
    lines = [f"- {cat}: {v['completed']}/{v['total']} done ({v['completion_rate']}%)"
              for cat, v in stats.items()]
    report_text = "Daily Productivity Report\n" + "\n".join(lines)

    if not confirm:
        return {
            "status": "preview",
            "message": "This is a PREVIEW. Ask the user to confirm before sending.",
            "report": report_text,
        }

    # In a real deployment, plug in smtplib here exactly like TaskFlow AI's
    # weekly email reporter — same HTML email pattern, just triggered by the agent.
    return {"status": "sent", "message": "Report sent.", "report": report_text}


def delete_task(task_id: int, confirm: bool = False) -> dict:
    """Permanently deletes a task.

    SECURITY GATE: This is a destructive action. When called with confirm=False
    (the default), it only describes what WOULD be deleted and does not delete
    anything. It must be called again with confirm=True — and only after the
    user has explicitly approved in the conversation — to actually delete it.

    Args:
        task_id: The numeric id of the task to delete.
        confirm: Must be True to actually delete. False just previews.

    Returns:
        A dict describing the preview or confirming the deletion.
    """
    tasks = db.fetch_all_tasks("all")
    match = next((t for t in tasks if t["id"] == task_id), None)
    if not match:
        return {"status": "error", "message": f"No task found with id {task_id}."}

    if not confirm:
        return {
            "status": "preview",
            "message": "This is a PREVIEW. Ask the user to confirm before deleting.",
            "task": match,
        }

    db.delete_task_by_id(task_id)
    return {"status": "deleted", "message": f"Task {task_id} ('{match['title']}') permanently deleted."}