# TaskFlow Concierge

A multi-agent personal productivity assistant built with Google's Agent
Development Kit (ADK). A Coordinator agent routes requests to three
specialists — Scheduler, Insight, and Action — and every sensitive action
(sending a report, deleting a task) is gated behind an explicit
preview-then-confirm step before it executes.

Built for Google's **5-Day AI Agents: Intensive Vibe Coding Course**
capstone, Concierge Agents track.

## Problem

Personal task managers are passive. They store data but don't *reason*
about it, and any "smart" feature (reminders, reports) usually fires
blindly without checking in with the user first.

## Solution

A coordinator agent routes every request to the right specialist — a
Scheduler, an Insight analyst, or an Action agent — and the Action agent
is built with a hard security rule: it always previews a sensitive action
and asks for explicit confirmation before sending a report or deleting
data.

## Why this architecture

This is the structure of a real personal assistant, not a chatbot
wrapper. It's modular (add a 4th specialist anytime), safe by design
(confirm-before-act), and demonstrates genuine multi-agent delegation
rather than one prompt trying to do everything.

## Architecture

```
taskflow-concierge/
├── requirements.txt
└── taskflow_concierge/
    ├── __init__.py
    ├── agent.py          ← root_agent + 3 sub_agents (the whole system)
    ├── tools.py           ← function tools the agents call
    ├── db.py               ← SQLite persistence layer (seeded with demo data)
    └── .env.example          ← rename to .env and add your own API key

ConciergeCoordinator (root_agent)
│   routes via ADK's LLM-driven delegation (transfer_to_agent)
│
├── SchedulerAgent   → list_tasks, create_task, reschedule_task, complete_task
├── InsightAgent     → get_productivity_insights
└── ActionAgent      → find_task_by_title, send_daily_report, delete_task
                          (sensitive tools are confirm-gated)
```

**Course concepts demonstrated:**

| # | Concept | Where |
|---|---|---|
| 1 | Multi-agent system | `agent.py` — Coordinator/Dispatcher pattern, `sub_agents=[...]`, LLM-driven delegation |
| 2 | Custom function tools | `tools.py` — 7 tools, backed by persistent SQLite, not mocked data |
| 3 | Sessions & memory | ADK's built-in `Session` carries conversation context across turns automatically in `adk run` / `adk web` |
| 4 | Security / human-in-the-loop | `ActionAgent` — every sensitive tool call previews first (`confirm=False`), then requires explicit user approval before `confirm=True` |

## Setup

**1. Get a Gemini API key**
[Google AI Studio → API Keys](https://aistudio.google.com/app/apikey) → "Create API key" → copy it.

**2. Install dependencies**
```bash
cd taskflow-concierge
python -m venv .venv

# Mac/Linux:
source .venv/bin/activate
# Windows CMD:
.venv\Scripts\activate.bat

pip install -r requirements.txt
```

**3. Add your API key**
```bash
cd taskflow_concierge
mv .env.example .env
```
Open `.env` and replace the placeholder with your real key:
```
GOOGLE_API_KEY="AIza...your real key..."
```
Then return to the project root:
```bash
cd ..
```

**4. Run it**

Terminal chat:
```bash
adk run taskflow_concierge
```

Browser chat UI:
```bash
adk web --port 8000
```
Open `http://localhost:8000`, select **ConciergeCoordinator** from the
top-left dropdown, and start chatting.

## Usage

Try this sequence to see all three agents and the security gate in action:
1. `What tasks do I have pending?` → SchedulerAgent
2. `Add a task: revise resume, category Career, priority high` → SchedulerAgent
3. `What should I focus on this week?` → InsightAgent
4. `Send me my daily report` → ActionAgent previews the report and asks
   "Should I proceed?" before sending
5. `Delete the resume task` → ActionAgent resolves the task by name,
   previews exactly what will be deleted, and asks for confirmation
   before deleting

## Expected Output

- Listing tasks returns a clean, readable list with categories and priorities.
- Insight requests return plain, motivating language — not raw JSON
  (e.g. "You're crushing Flask (100% done) but AI tasks are stalling at
  0% completion — tackle one today.").
- Sensitive actions always show a preview before acting. Declining the
  confirmation cancels the action with no side effects.

## Future Work

- **MCP server:** wrap `tools.py` behind an MCP server (`pip install
  "google-adk[mcp]"`) so the tools are callable by other agents/clients.
- **Real email delivery:** swap the `send_daily_report` stub for a real
  SMTP integration.
- **Voice front-end:** drive this agent through a voice pipeline instead
  of typing, for a fully hands-free concierge.
- **Real data:** point `DB_PATH` in `db.py` at a production task database.

## Tech Stack

Python · Google ADK 2.3 · Gemini 2.5 Flash · SQLite
