# Hospilot Full-Stack Assessment — Complete Project Document

**Candidate:** Ajyendu Chaudhary  
**Fork:** https://github.com/Ajyendu/Hospilot  
**Upstream:** https://github.com/Carer-Healthcare-AI/Hospilot  
**Branch:** `candidate/ajyendu`  
**Folders:** `widget/ajyendu/` · `rag/ajyendu/`  
**Session prefix:** `[CANDIDATE-ajyendu]`

---

## 1. What is Hospilot?

Hospilot is an **agentic AI operating layer for hospitals**. It sits on top of existing Hospital Information Systems (HIS/HMIS). Staff describe a goal in plain English (e.g. “we have a surge of ED patients tonight, help us figure out bed and staffing needs”), and Hospilot plans a sequence of specialized agents to work on it.

Hospitals embed Hospilot into their own internal software as a **small widget** — a chat-like panel on their existing dashboard. This assessment asks candidates to build their own version of that widget, plus a separate “Ask Hospilot” Q&A service over hospital data.

---

## 2. What was the take-home task?

**Time target:** ~3 hours (guideline, not a hard cutoff).  
**Priority if short on time:** Part 2 (RAG) over Part 1.

### Materials provided

| Item | Purpose |
|------|---------|
| Assessment brief (`.docx`) | Full instructions |
| `schema.sql` / `schema.sql1` | Production DB structure (no real patient rows) |
| `example-qa.md` | Target quality for answers (correct, grounded, reasoned) |
| Sandbox credentials | Login to Hospilot API for Part 1 |
| Starter repo | `widget/demo.html` mock HIS + empty `rag/` folder |

### Credentials (Part 1 only)

```
Username: medcity_doc_1
Password: 123456
Base URL: https://hospilot.carer.ai
```

These authenticate against the **Hospilot sandbox** (not real hospital PHI). They are **not** used by Part 2 (Ask Hospilot / RAG).

---

## 3. Part 1 — Widget + Live Plan Viewer

### 3.1 What they asked for

1. Copy `widget/demo.html` into `widget/<your-name>/` (do not edit the original in place).
2. Build an embeddable widget on that mock CarePlus HIS dashboard.
3. Split browser UI and backend **on purpose**:
   - Hospilot API rejects browser calls from `localhost` via CORS.
   - Real integrations: hospital backend talks to Hospilot; browser only does UI + iframe handoff.
4. Flow:
   - User types a goal
   - Local backend logs in → creates session (`autonomous: false`) → polls until `pipeline` is non-empty
   - “View Plan” opens `https://hospilot.carer.ai` in an iframe
   - After load, `postMessage({ type: "widget_init", token, sessionId }, "*")`
5. Prefix every goal with `[CANDIDATE-yourname]` (shared sandbox).
6. Create **≤ ~5** test sessions (real AI cost).
7. **Deploy publicly** (e.g. Vercel) with secrets in env vars — reviewers click the live link.
8. Never commit username/password in source.

### 3.2 Hospilot API (from backend only)

| Step | Method | Endpoint | Notes |
|------|--------|----------|-------|
| Login | `POST` | `/api/auth/login` | `{ username, password }` → JWT `token` |
| Create session | `POST` | `/api/sessions` | Bearer token; `{ goal, constraints, autonomous: false }` |
| Poll | `GET` | `/api/sessions/{session_id}` | Wait until `pipeline` is non-empty (~10–30s) |
| View | Browser iframe | `https://hospilot.carer.ai` | Then `widget_init` postMessage |

**Important:** Always keep `autonomous: false` (plan only; do not auto-execute).

### 3.3 What was built (`widget/ajyendu/`)

| File | Role |
|------|------|
| `index.html` | CarePlus mock HIS + Hospilot floating widget + full-screen plan theater |
| `server.js` | Local Express: static files + `/api/login`, `/api/sessions`, `/api/session` |
| `lib/hospilot.js` | Shared login / create session / get session / plan-ready helper |
| `api/login.js` | Vercel serverless login |
| `api/sessions.js` | Vercel serverless create session |
| `api/session.js` | Vercel serverless poll session |
| `vercel.json` | Static + API routing for deploy |
| `.env.example` | Env template (no secrets) |
| `.env` | Local secrets (**gitignored**) |
| `package.json` | `express`, `cors`, `dotenv` |
| `README.md` | How to run / deploy |

### 3.4 User experience (Part 1)

1. Open CarePlus dashboard.
2. Click teal Hospilot launcher (bottom-right).
3. Type a goal (or tap a suggestion chip).
4. Optional constraints.
5. **Create plan** → backend logs in as `medcity_doc_1`, creates prefixed session, polls.
6. UI shows steps: **Goal → Planning → Ready**.
7. **View plan** → full-screen theater → iframe loads real Hospilot → plan for that session appears (e.g. ICU Operations agent).
8. Back to CarePlus via ← CarePlus or Esc.

**Do not click Confirm & Execute** for the assessment unless asked — planning only.

### 3.5 Where credentials are used

| Place | Used? |
|-------|-------|
| `widget/ajyendu/.env` locally | Yes — `HOSPILOT_USERNAME` / `HOSPILOT_PASSWORD` |
| Vercel project env vars (deploy) | Yes — same keys |
| Browser JavaScript | **No** — never |
| Part 2 RAG / Gemini / SQLite | **No** |

### 3.6 Local run (Part 1)

```bash
cd widget/ajyendu
cp .env.example .env
# set HOSPILOT_USERNAME / HOSPILOT_PASSWORD
npm install
npm run dev
# → http://localhost:3000
```

### 3.7 Deploy (Part 1) — still required for full submission

1. Import fork in Vercel.
2. Root directory: `widget/ajyendu`.
3. Env: `HOSPILOT_USERNAME`, `HOSPILOT_PASSWORD` (optional `HOSPILOT_BASE_URL`, `CANDIDATE_PREFIX`).
4. Put live URL in the PR description.

**Status:** Code ready; public deploy URL not completed until Vercel is set up.

### 3.8 UI notes (what we control vs not)

| Surface | Who owns it | Notes |
|---------|-------------|--------|
| CarePlus mock dashboard | Candidate | Polished host HIS |
| Floating Hospilot panel | Candidate | Goals, chips, steps, status |
| Full-screen plan theater chrome | Candidate | Loader, command bar, session pill |
| Mission Brief / ICU Operations canvas | **Hospilot product** | Loaded in iframe from `hospilot.carer.ai` — **cannot be restyled** by the candidate |

---

## 4. Part 2 — Ask Hospilot (RAG / text-to-SQL)

### 4.1 What they asked for

Hospital staff ask plain-English questions about hospital data and get **correct, grounded** answers — not hallucinations.

Requirements:

- Correctness over cleverness (numbers must come from real query results).
- Show reasoning (SQL and/or retrieved rows) visibly.
- Refuse when the schema cannot answer (they will test this — e.g. patient satisfaction).
- Robust to rephrasing.
- README: how to run, architecture, choices, what you’d improve with more time.
- Any DB (SQLite fine), any LLM free tier (Gemini used here).
- May modify schema if justified in README.
- Auth / polished UI / multi-turn memory / embedding into Part 1 widget = out of scope / optional.
- Local-only submission is fine for Part 2.

### 4.2 Example Q&A bar (`example-qa.md`)

Examples included:

- Simple count: “How many ICU beds are available right now?”
- Joins / occupancy ranking by ward
- Ambiguous phrasing: “how are beds doing?” → useful breakdown
- Honest refusal: patient satisfaction not in schema

Note: live system’s internal table names may differ; matching exact production numbers is not required — matching the **quality bar** is.

### 4.3 Schema provided

Postgres-style production structure (tables such as):

`appointments`, `beds`, `claims*`, `departments`, `staff_roster`, `ipd_admissions`, `patients`, `visits`, `supplies`, `lab_*`, `infection_cases`, `ot_surgeries`, `invoices` / `payments`, agent registries, etc.

### 4.4 What was built (`rag/ajyendu/`)

| Path | Role |
|------|------|
| `ask.py` | Gemini planner → sanitize/execute SQL → Gemini narrator |
| `app.py` | FastAPI: `/`, `/api/ask`, `/api/health` |
| `cli.py` | Command-line Q&A |
| `static/index.html` | Simple web UI showing answer + SQL + rows |
| `data/schema.sqlite.sql` | SQLite adaptation + helpful views |
| `data/schema.postgres.sql` | Original schema copy for reference |
| `data/example-qa.md` | Reference examples |
| `data/seed.py` | Synthetic coherent hospital snapshot |
| `data/hospilot.db` | Generated locally (**gitignored**) |
| `requirements.txt` | fastapi, uvicorn, google-genai, dotenv, … |
| `.env.example` | `GEMINI_API_KEY`, `GEMINI_MODEL` |
| `.env` | Local Gemini key (**gitignored**) |
| `README.md` | Architecture + runbook |

### 4.5 Architecture

```
Staff question
      │
      ▼
Gemini planner  →  JSON { answerable?, sql?, refusal_reason? }
      │
      ├─ answerable=false → return honest refusal (no invented numbers)
      │
      └─ answerable=true
            │
            ▼
     Sanitize SQL (SELECT / WITH only; block DDL/DML)
            │
            ▼
     Execute on local SQLite
            │
            ▼
     Gemini narrator  →  plain-English answer from rows only
            │
            ▼
     UI/CLI returns: answer + SQL + rows
```

**Model used:** `gemini-3.5-flash` (older flash models returned 404 for this API key). Override via `GEMINI_MODEL`.

### 4.6 Schema / data choices

- Flattened `hospilot.` schema namespace for SQLite.
- Types adapted: uuid/jsonb/arrays → `TEXT`, booleans → `INTEGER`.
- Added views:
  - `bed_occupancy_by_ward`
  - `staff_pressure` (load vs headcount / short-staffed)
- Seeded synthetic data aligned with example shapes (e.g. **6 ICU beds Available**).

### 4.7 Verified behaviors

| Question | Result |
|----------|--------|
| How many ICU beds are available right now? | **6** (from SQL) |
| Which wards have highest occupancy? | Ranked wards from DB |
| how are beds doing? | Ward status breakdown |
| Average patient satisfaction this month? | **Refused** — no such data |

### 4.8 Local run (Part 2)

```bash
cd rag/ajyendu
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set GEMINI_API_KEY
python data/seed.py
uvicorn app:app --reload --port 8000
# → http://localhost:8000

# or CLI:
python cli.py "How many ICU beds are available right now?"
```

### 4.9 Safety

- Only `SELECT` / `WITH … SELECT` executed.
- Forbidden keywords blocked (`INSERT`, `UPDATE`, `DELETE`, `DROP`, …).
- Secrets in `.env` only.
- Planner JSON parse retries; soft failure if still broken.

---

## 5. End-to-end: how the two parts differ

| | Part 1 Widget | Part 2 Ask Hospilot |
|--|---------------|---------------------|
| **Question type** | Operational **goal** → agent **plan** | Data **question** → factual **answer** |
| **Backend talks to** | Hospilot cloud API | Local SQLite + Gemini |
| **Uses medcity_doc_1** | Yes | No |
| **Uses Gemini key** | No | Yes |
| **Shows** | Real Hospilot plan UI (iframe) | Answer + SQL + rows |
| **Must deploy?** | Yes (live URL) | Optional |

Simple mental model:

- Part 1: “Help me **plan work** for tonight’s ICU check.”
- Part 2: “**How many** ICU beds are free **in the data**?”

---

## 6. Repository layout (candidate work)

```
Hospilot/
├── widget/
│   ├── demo.html                 # original starter (untouched)
│   └── ajyendu/                  # Part 1 submission
│       ├── index.html
│       ├── server.js
│       ├── lib/hospilot.js
│       ├── api/
│       ├── vercel.json
│       ├── package.json
│       ├── .env.example
│       └── README.md
├── rag/
│   ├── README.md                 # upstream placeholder
│   └── ajyendu/                  # Part 2 submission
│       ├── ask.py
│       ├── app.py
│       ├── cli.py
│       ├── static/index.html
│       ├── data/
│       ├── requirements.txt
│       ├── .env.example
│       └── README.md
├── AJYENDU_ASSESSMENT.md         # this document
└── …
```

---

## 7. Status checklist

| Item | Status |
|------|--------|
| Fork of Hospilot under Ajyendu | Done |
| Part 1 widget + backend | Done |
| Part 1 iframe + postMessage | Done (verified in browser) |
| Part 1 UI polish | Done (widget + theater chrome) |
| Part 1 secrets via env | Done locally |
| Part 1 public Vercel URL | **Pending** |
| Part 2 SQLite + seed | Done |
| Part 2 Gemini text-to-SQL | Done (tested) |
| Part 2 refuse unanswerable | Done (tested) |
| Part 2 README | Done |
| Git commit + push to fork | **Pending** (not committed unless requested) |
| PR to `Carer-Healthcare-AI/Hospilot` | **Pending** |

---

## 8. How reviewers will judge (from the brief)

### Part 1

They open the **live URL**, create a plan, and check that the iframe opens showing the planned pipeline. Working integration matters more than code elegance.

### Part 2

They run locally via README, then ask:

- Questions close to examples
- Rephrased questions
- At least one question the schema cannot answer

They check grounding (not hallucination), honest failure, and whether architecture choices make sense.

---

## 9. Submission steps remaining

1. Commit and push `candidate/ajyendu` (or `main`) to https://github.com/Ajyendu/Hospilot  
2. Open PR to `Carer-Healthcare-AI/Hospilot` containing `widget/ajyendu/` and `rag/ajyendu/`  
3. Deploy widget to Vercel; paste live URL in PR description  
4. Mention in PR: how to run Part 2; Gemini key is **not** committed — reviewers use their own or you document setup  
5. Keep test sessions few (`[CANDIDATE-ajyendu] …`)

Suggested PR summary bullets:

- Part 1: CarePlus-embedded Hospilot widget with Express/Vercel proxy, plan polling, iframe `widget_init`
- Part 2: Gemini text-to-SQL over seeded SQLite with visible SQL/rows and schema refusals
- Live widget URL: `<paste after deploy>`

---

## 10. Security / hygiene notes

- Never commit `.env` files (gitignored).
- Sandbox password and Gemini key appeared in local setup / chat — rotate Gemini key after assessment if the chat may be shared.
- Do not put Hospilot or Gemini secrets in the PR body as plain text if avoidable; use env vars on the deploy platform.
- Shared sandbox: prefix sessions; limit volume.

---

## 11. What we’d improve with more time

**Part 1**

- WebSocket instead of polling (bonus mentioned in brief)
- Tighter error surfaces for expired tokens / API downtime
- Optional link from widget into Ask Hospilot

**Part 2**

- Schema linking (only send relevant tables to the planner)
- SQL self-repair loop on SQLite errors
- Few-shot examples from `example-qa.md` in the planner prompt
- Golden-question eval harness
- Optional Postgres parity

---

## 12. Quick command cheat sheet

```bash
# Part 1
cd widget/ajyendu && npm run dev
# http://localhost:3000

# Part 2
cd rag/ajyendu && source .venv/bin/activate
python data/seed.py
uvicorn app:app --reload --port 8000
# http://localhost:8000
```

---

## 13. One-sentence summary

**Built a hospital-dashboard Hospilot embed that logs into Carer’s sandbox, plans agent workflows, and opens the live plan in an iframe; plus a Gemini-powered Ask Hospilot service that answers operational questions from a local SQLite hospital database with visible SQL and honest refusals when data is missing.**

---

*Document generated for Ajyendu Chaudhary’s Hospilot full-stack assessment submission package.*
