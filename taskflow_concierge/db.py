"""
db.py — Lightweight SQLite layer for TaskFlow Concierge.

This mirrors the core "tasks" table shape from Karna's real TaskFlow AI project
(github.com/Karnan23/task-manager). It is intentionally self-contained so the
capstone runs out-of-the-box with zero external setup.

TO PLUG IN YOUR REAL TASKFLOW AI DATABASE:
    Just change DB_PATH below to point at your existing TaskFlow AI sqlite file,
    and make sure the column names match (or add a small mapping layer here).
"""

import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "concierge.db")


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the tasks table and seed it with demo data if it doesn't exist yet."""
    first_run = not os.path.exists(DB_PATH)
    conn = _connect()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'medium',
            status TEXT NOT NULL DEFAULT 'pending',
            scheduled_time TEXT,
            created_at TEXT NOT NULL,
            completed_at TEXT
        )
    """)
    conn.commit()

    if first_run:
        now = datetime.now()
        seed = [
            ("Finish Flask CRUD endpoints", "Flask", "high", "completed",
             (now - timedelta(days=2)).isoformat(), (now - timedelta(days=2)).isoformat(),
             (now - timedelta(days=2)).isoformat()),
            ("Review Python decorators", "Python", "medium", "completed",
             (now - timedelta(days=1)).isoformat(), (now - timedelta(days=1)).isoformat(),
             (now - timedelta(days=1)).isoformat()),
            ("Build ADK capstone agent", "AI", "high", "pending",
             now.isoformat(), now.isoformat(), None),
            ("Practice Java OOP basics", "Java", "low", "pending",
             (now + timedelta(days=1)).isoformat(), now.isoformat(), None),
            ("Update resume with capstone project", "Career", "medium", "pending",
             (now + timedelta(days=2)).isoformat(), now.isoformat(), None),
            ("Push DecisionOS bugfix", "Flask", "medium", "completed",
             (now - timedelta(days=3)).isoformat(), (now - timedelta(days=3)).isoformat(),
             (now - timedelta(days=3)).isoformat()),
        ]
        cur.executemany("""
            INSERT INTO tasks (title, category, priority, status, scheduled_time, created_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, seed)
        conn.commit()

    conn.close()


def fetch_all_tasks(status_filter="all"):
    conn = _connect()
    cur = conn.cursor()
    if status_filter == "all":
        cur.execute("SELECT * FROM tasks ORDER BY scheduled_time ASC")
    else:
        cur.execute("SELECT * FROM tasks WHERE status = ? ORDER BY scheduled_time ASC", (status_filter,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def insert_task(title, category, priority):
    conn = _connect()
    cur = conn.cursor()
    now = datetime.now().isoformat()
    cur.execute("""
        INSERT INTO tasks (title, category, priority, status, scheduled_time, created_at)
        VALUES (?, ?, ?, 'pending', ?, ?)
    """, (title, category, priority, now, now))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def update_task_schedule(task_id, new_time):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET scheduled_time = ? WHERE id = ?", (new_time, task_id))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0


def mark_task_completed(task_id):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("""
        UPDATE tasks SET status = 'completed', completed_at = ?
        WHERE id = ?
    """, (datetime.now().isoformat(), task_id))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0


def delete_task_by_id(task_id):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0


def category_stats():
    """
    Mirrors the spirit of get_category_averages() from TaskFlow AI:
    completion rate per category, used to drive insights.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT category, status FROM tasks")
    rows = cur.fetchall()
    conn.close()

    stats = {}
    for r in rows:
        cat = r["category"]
        stats.setdefault(cat, {"total": 0, "completed": 0})
        stats[cat]["total"] += 1
        if r["status"] == "completed":
            stats[cat]["completed"] += 1

    for cat, v in stats.items():
        v["completion_rate"] = round(v["completed"] / v["total"] * 100, 1) if v["total"] else 0.0

    return stats
