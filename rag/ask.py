"""Ask Hospilot — text-to-SQL over a local SQLite hospital DB (Gemini)."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

DB_PATH = ROOT / "data" / "hospilot.db"
SCHEMA_PATH = ROOT / "data" / "schema.sqlite.sql"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|ATTACH|DETACH|PRAGMA|REPLACE|CREATE|GRANT|REVOKE|TRUNCATE)\b",
    re.IGNORECASE,
)


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return genai.Client(api_key=api_key)


def schema_text() -> str:
    return SCHEMA_PATH.read_text()


def connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database missing at {DB_PATH}. Run: python data/seed.py"
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def extract_json(text: str) -> dict[str, Any]:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise
        blob = match.group(0)
        try:
            return json.loads(blob)
        except json.JSONDecodeError:
            # Last resort: recover common LLM JSON mistakes (raw newlines in strings).
            repaired = re.sub(r"[\r\n]+", " ", blob)
            return json.loads(repaired)


def plan_query(question: str) -> dict[str, Any]:
    client = get_client()
    prompt = f"""You are a hospital analytics SQL planner for SQLite.

Given the schema and a staff question, decide if the question can be answered
from the available tables. If yes, write ONE read-only SQLite SELECT (or WITH…SELECT).
If no, set answerable=false and explain briefly.

Rules:
- Only SELECT / WITH queries. Never modify data.
- Use exact table/column names from the schema.
- beds.is_active is 0/1. Prefer is_active = 1 for current inventory.
- Bed statuses include Available, Occupied, Reserved, Dirty (case may vary — use lower()).
- ipd_admissions.status values include admitted / discharged.
- Prefer views bed_occupancy_by_ward and staff_pressure when they fit.
- There is NO patient satisfaction / NPS / ratings table. Refuse those.
- Limit result size with LIMIT when returning many rows (max 50).
- Return STRICT JSON only. Use double quotes. Keep notes/refusal_reason short and free of quotes.

Return STRICT JSON only:
{{
  "answerable": true/false,
  "refusal_reason": string or null,
  "sql": string or null,
  "notes": string
}}

SCHEMA:
{schema_text()}

QUESTION:
{question}
"""
    last_err: Exception | None = None
    for _ in range(2):
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
        try:
            return extract_json(response.text or "{}")
        except Exception as exc:  # noqa: BLE001
            last_err = exc
    return {
        "answerable": False,
        "refusal_reason": (
            "I couldn't confidently map that question onto the available schema. "
            "Try asking about beds, wards, staffing, admissions, visits, supplies, or claims."
        ),
        "sql": None,
        "notes": f"planner_json_parse_failed: {last_err}",
    }


def sanitize_sql(sql: str | None) -> str:
    if not sql or not sql.strip():
        raise ValueError("No SQL produced")
    cleaned = sql.strip().rstrip(";")
    if FORBIDDEN_SQL.search(cleaned):
        raise ValueError("Refusing non-SELECT SQL")
    if not re.match(r"^(WITH|SELECT)\b", cleaned, re.IGNORECASE):
        raise ValueError("Only SELECT/WITH queries are allowed")
    return cleaned


def run_sql(sql: str) -> list[dict[str, Any]]:
    with connect() as conn:
        cur = conn.execute(sql)
        rows = [dict(r) for r in cur.fetchall()]
    return rows


def narrate(question: str, sql: str, rows: list[dict[str, Any]]) -> str:
    client = get_client()
    # Keep payload small
    preview = rows[:40]
    prompt = f"""You answer hospital staff questions using ONLY the SQL result rows.
Do not invent numbers. If rows are empty, say so clearly.
Be concise, use markdown, highlight key numbers.

QUESTION: {question}

SQL:
{sql}

ROWS (JSON):
{json.dumps(preview, default=str)}
"""
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )
    return (response.text or "").strip()


def ask(question: str) -> dict[str, Any]:
    question = (question or "").strip()
    if not question:
        return {
            "answerable": False,
            "answer": "Please ask a question about hospital operations data.",
            "sql": None,
            "rows": [],
            "notes": None,
        }

    plan = plan_query(question)
    if not plan.get("answerable"):
        reason = plan.get("refusal_reason") or (
            "I don't have the data needed to answer that from the available schema."
        )
        return {
            "answerable": False,
            "answer": reason,
            "sql": None,
            "rows": [],
            "notes": plan.get("notes"),
        }

    try:
        sql = sanitize_sql(plan.get("sql"))
        rows = run_sql(sql)
        answer = narrate(question, sql, rows)
        return {
            "answerable": True,
            "answer": answer,
            "sql": sql,
            "rows": rows,
            "notes": plan.get("notes"),
        }
    except Exception as exc:  # noqa: BLE001 — surface to UI
        return {
            "answerable": False,
            "answer": f"I couldn't safely run a query for that: {exc}",
            "sql": plan.get("sql"),
            "rows": [],
            "notes": plan.get("notes"),
        }
