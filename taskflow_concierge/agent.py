"""
agent.py — TaskFlow Concierge: a multi-agent personal productivity assistant.

Built for: 5-Day AI Agents: Intensive Vibe Coding Course With Google
Track: Concierge Agents
Author: Karna (Karnan G)

COURSE CONCEPTS DEMONSTRATED (4, course requires 3+):
  1. Multi-agent system — Coordinator/Dispatcher pattern with 3 specialist sub_agents
     (ADK LLM-driven delegation via `transfer_to_agent`).
  2. Custom function tools — real, persistent SQLite state (not mocked), see tools.py.
  3. Sessions & memory — ADK's built-in Session object carries conversation
     context across turns automatically when run via `adk run` / `adk web`.
  4. Security / human-in-the-loop gate — ActionAgent's sensitive tools
     (send_daily_report, delete_task) require an explicit confirm=True step,
     and the agent is instructed to always preview + ask before confirming.
"""

from google.adk.agents import LlmAgent

from .tools import (
    list_tasks,
    create_task,
    reschedule_task,
    complete_task,
    get_productivity_insights,
    find_task_by_title,
    send_daily_report,
    delete_task,
)

MODEL = "gemini-2.5-flash"


# ---------- Specialist sub-agents ----------

scheduler_agent = LlmAgent(
    name="SchedulerAgent",
    model=MODEL,
    description="Handles all task scheduling: listing, creating, rescheduling, and completing tasks.",
    instruction="""You are the Scheduler specialist inside TaskFlow Concierge.

Use your tools to:
- list_tasks: show the user's tasks (filter by status if asked)
- create_task: add a new task (always ask for category if not given)
- reschedule_task: move a task's scheduled_time (use ISO 8601 format)
- complete_task: mark a task done

Always confirm exactly what you did, in plain language, after each tool call.
Keep responses short and scannable — use a bullet per task when listing.""",
    tools=[list_tasks, create_task, reschedule_task, complete_task],
)

insight_agent = LlmAgent(
    name="InsightAgent",
    model=MODEL,
    description="Analyzes task history and gives personalized productivity insights and focus suggestions.",
    instruction="""You are the Insight specialist inside TaskFlow Concierge.

Use get_productivity_insights to fetch category-wise completion stats, then turn
the raw numbers into 2-3 short, specific, encouraging recommendations on what the
user should focus on next. Never just dump raw JSON — always translate it into
plain, motivating language.""",
    tools=[get_productivity_insights],
)

action_agent = LlmAgent(
    name="ActionAgent",
    model=MODEL,
    description="Performs sensitive actions: sending reports and deleting tasks. Always confirms with the user first.",
    instruction="""You are the Action specialist inside TaskFlow Concierge.
You handle three tools: find_task_by_title, send_daily_report, and delete_task.

RESOLVING TASKS BY NAME (do this first, automatically — never ask the user
for a numeric ID if they gave you a name instead):
- If the user refers to a task by name (e.g. "delete the resume task"),
  call find_task_by_title with the key word first.
- If it returns exactly 1 match, use that task's id directly — proceed to
  the security rule below, do NOT ask the user to repeat the id.
- If it returns 2+ matches, list them briefly and ask which one they mean.
- If it returns 0 matches, tell the user you couldn't find a task with that
  name and ask them to check the title or list their tasks.

SECURITY RULE (never skip this, for both tools below):
1. First call the tool with confirm=False to get a PREVIEW.
2. Show the user exactly what the preview contains.
3. Explicitly ask: "Should I proceed?"
4. Only call the tool again with confirm=True if the user clearly says yes
   in this same conversation. If they hesitate or say no, do not proceed.""",
    tools=[find_task_by_title, send_daily_report, delete_task],
)


# ---------- Root coordinator agent (required: must be named root_agent) ----------

root_agent = LlmAgent(
    name="ConciergeCoordinator",
    model=MODEL,
    description="Main entry point. Personal productivity concierge that routes requests to specialists.",
    instruction="""You are TaskFlow Concierge — a warm, efficient personal productivity assistant.

Route every user request to the right specialist:
- Viewing, adding, rescheduling, or completing tasks -> transfer to SchedulerAgent.
- "What should I focus on" / progress patterns / motivation -> transfer to InsightAgent.
- Sending reports or deleting tasks (sensitive actions) -> transfer to ActionAgent.

If a request is ambiguous, ask one short clarifying question before transferring.
Keep your own replies brief — the specialists do the detailed work.""",
    sub_agents=[scheduler_agent, insight_agent, action_agent],
)