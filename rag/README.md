# Ask Hospilot — Ajyendu Chaudhary

Plain-English hospital Q&A grounded in a local SQLite database (text-to-SQL via Gemini).

## Architecture

```
Question
   ↓
Gemini planner  →  { answerable?, sql? }
   ↓ (if answerable)
SQLite (read-only SELECT)  →  rows
   ↓
Gemini narrator  →  natural-language answer
   ↓
UI shows: answer + SQL + rows
```

Correctness comes from executing SQL against real rows, not from the model “remembering” numbers. If the schema can’t support the question (e.g. patient satisfaction), the planner refuses instead of inventing data.

## Schema choices

- Adapted the provided Postgres schema to SQLite (`data/schema.sqlite.sql`): uuid/jsonb/arrays → `TEXT`, booleans → `INTEGER`.
- Kept the operational tables that staff questions hit most: beds, admissions, staff, visits, supplies, infections, claims, etc.
- Added two views for better retrieval:
  - `bed_occupancy_by_ward` — availability / occupancy rollups
  - `staff_pressure` — load vs headcount / short-staffed flag
- Seeded a coherent synthetic hospital snapshot in `data/seed.py` (inspired by the example Q&A shapes; not a copy of production rows).

## Setup

```bash
cd rag/ajyendu
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# put GEMINI_API_KEY in .env  (Google AI Studio)
# default model: gemini-3.5-flash (override with GEMINI_MODEL if needed)
python data/seed.py
```

## Run

Web UI:

```bash
uvicorn app:app --reload --port 8000
```

Open http://localhost:8000

CLI:

```bash
python cli.py "How many ICU beds are available right now?"
python cli.py "Which wards have the highest bed occupancy?"
python cli.py "What is our average patient satisfaction rating this month?"
```

## Safety

- Only `SELECT` / `WITH…SELECT` is executed.
- DDL/DML keywords are rejected before execution.
- Secrets stay in `.env` (gitignored).

## What I’d improve with more time

- Schema linking / table retrieval so the planner only sees relevant DDL
- Self-repair loop when SQLite throws a syntax error
- Few-shot examples from `example-qa.md` in the planner prompt
- Eval harness with golden questions + expected SQL shapes
- Optional Postgres for closer production parity
