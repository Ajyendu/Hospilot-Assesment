"""Seed a coherent synthetic hospital SQLite DB for Ask Hospilot demos."""

from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "hospilot.db"
SCHEMA_PATH = ROOT / "schema.sqlite.sql"


def uid() -> str:
    return str(uuid.uuid4())


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())
    now = "2026-08-13T08:00:00+00:00"
    branch = uid()

    # Departments
    depts = [
        (uid(), "ICU", "critical", 30, 85),
        (uid(), "Emergency", "acute", 20, 80),
        (uid(), "General Ward", "inpatient", 40, 75),
        (uid(), "Cardiology", "specialty", 12, 70),
        (uid(), "Orthopedics", "specialty", 12, 70),
        (uid(), "Pediatrics", "specialty", 12, 70),
        (uid(), "Private", "inpatient", 10, 65),
        (uid(), "Semi-Private", "inpatient", 8, 70),
    ]
    conn.executemany(
        "INSERT INTO departments (id, name, type, synced_at, capacity, target_occupancy_pct) VALUES (?,?,?,?,?,?)",
        [(d[0], d[1], d[2], now, d[3], d[4]) for d in depts],
    )
    dept_by_name = {d[1]: d[0] for d in depts}

    # Bed inventory shaped like example-qa breakdowns (coherent snapshot).
    # Status counts by ward: (available, occupied, reserved, dirty)
    ward_plan = {
        "ICU": (6, 17, 3, 4),
        "Emergency": (4, 3, 6, 0),
        "General Ward": (4, 6, 9, 0),
        "Cardiology": (2, 2, 4, 0),
        "Orthopedics": (1, 1, 6, 0),
        "Pediatrics": (2, 2, 4, 0),
        "Private": (2, 4, 2, 0),
        "Semi-Private": (1, 4, 1, 0),
    }
    room_types = {
        "ICU": "ICU",
        "Emergency": "ER",
        "General Ward": "General",
        "Cardiology": "Specialty",
        "Orthopedics": "Specialty",
        "Pediatrics": "Pediatric",
        "Private": "Private",
        "Semi-Private": "Semi-Private",
    }

    beds: list[tuple] = []
    occupied_bed_ids: list[tuple[str, str]] = []  # (bed_id, ward)

    for ward, counts in ward_plan.items():
        statuses = (
            ["Available"] * counts[0]
            + ["Occupied"] * counts[1]
            + ["Reserved"] * counts[2]
            + ["Dirty"] * counts[3]
        )
        for i, status in enumerate(statuses, start=1):
            bed_id = uid()
            beds.append(
                (
                    bed_id,
                    branch,
                    ward,
                    f"{ward[:3].upper()}-{i:02d}",
                    room_types[ward],
                    status,
                    1,
                    now,
                    "central" if ward == "ICU" else "natural",
                    "shared" if ward in {"General Ward", "Semi-Private"} else "single",
                    i % 5,
                    1 if ward != "ICU" else 2,
                    "East" if i % 2 else "West",
                    1,
                    "low" if ward != "Emergency" else "high",
                    "[]",
                )
            )
            if status == "Occupied":
                occupied_bed_ids.append((bed_id, ward))

    conn.executemany(
        """
        INSERT INTO beds (
          id, branch_id, ward, bed_number, room_type, status, is_active, synced_at,
          ventilation, room_sharing, proximity, floor, wing, natural_light, noise_level, features
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        beds,
    )

    # Admissions for occupied beds
    patients = []
    admissions = []
    for idx, (bed_id, ward) in enumerate(occupied_bed_ids, start=1):
        patient_id = uid()
        token = f"PT-{idx:04d}"
        patients.append((patient_id, f"Patient{idx}", "Demo", f"UHID{idx:05d}", now))
        dept_name = ward if ward in dept_by_name else "General Ward"
        admissions.append(
            (
                uid(),
                token,
                bed_id,
                dept_by_name[dept_name],
                "2026-08-10T10:00:00+00:00",
                "2026-08-15T10:00:00+00:00",
                "admitted",
                now,
                0,
                None,
                0,
            )
        )

    # A few discharged admissions (should not count as current occupancy via status)
    for i in range(3):
        admissions.append(
            (
                uid(),
                f"PT-D{i}",
                beds[i][0],
                dept_by_name["General Ward"],
                "2026-08-01T10:00:00+00:00",
                "2026-08-05T10:00:00+00:00",
                "discharged",
                now,
                1,
                None,
                0,
            )
        )

    conn.executemany(
        "INSERT INTO patients (id, first_name, last_name, uhid, synced_at) VALUES (?,?,?,?,?)",
        patients,
    )
    conn.executemany(
        """
        INSERT INTO ipd_admissions (
          id, patient_token, bed_id, department_id, admitted_at, expected_discharge_at,
          status, synced_at, discharge_ready, discharge_blocked_reason, transfer_pending
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        admissions,
    )

    # Staff roster — ICU night short-staffed
    roster = [
        (uid(), "icu", "ICU", "nurse", "night", 3, 12, 3, branch, now),
        (uid(), "icu", "ICU", "nurse", "day", 6, 14, 3, branch, now),
        (uid(), "er", "Emergency", "nurse", "night", 4, 10, 3, branch, now),
        (uid(), "general", "General Ward", "nurse", "night", 5, 8, 2, branch, now),
        (uid(), "icu", "ICU", "doctor", "night", 1, 3, 2, branch, now),
        (uid(), "ortho", "Orthopedics", "nurse", "day", 3, 4, 2, branch, now),
    ]
    conn.executemany(
        """
        INSERT INTO staff_roster (
          id, area, area_label, role, shift, headcount, assigned_load, load_per_staff, branch_id, synced_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?)
        """,
        roster,
    )

    # Supplies
    supplies = [
        (uid(), "PPE-N95", "N95 Mask", "PPE", 120, 200, "box", 8.5, now, now, now),
        (uid(), "IV-SET", "IV Infusion Set", "Consumable", 45, 80, "pcs", 2.1, now, now, now),
        (uid(), "O2-MASK", "Oxygen Mask", "Respiratory", 30, 25, "pcs", 4.0, now, now, now),
    ]
    conn.executemany(
        """
        INSERT INTO supplies (
          id, item_code, item_name, category, current_stock, min_stock, unit, unit_cost,
          last_ordered_at, last_received_at, synced_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        supplies,
    )

    # Visits / OT / infections / waitlist / claims (enough for broader questions)
    visits = [
        (uid(), "PT-0001", dept_by_name["Emergency"], "2026-08-13T06:30:00+00:00", "in_progress", "Chest pain", now, 3, "ER", None),
        (uid(), "PT-0002", dept_by_name["ICU"], "2026-08-13T05:00:00+00:00", "admitted", "Respiratory distress", now, 2, "IPD", None),
        (uid(), "PT-0099", dept_by_name["Orthopedics"], "2026-08-13T07:15:00+00:00", "waiting", "Knee pain", now, 5, "OPD", None),
    ]
    conn.executemany(
        """
        INSERT INTO visits (
          id, patient_token, department_id, arrived_at, status, chief_complaint,
          synced_at, triage_score, visit_type, appointment_id
        ) VALUES (?,?,?,?,?,?,?,?,?,?)
        """,
        visits,
    )

    conn.execute(
        """
        INSERT INTO ot_surgeries (id, admission_id, patient_token, ward, status, created_at, synced_at)
        VALUES (?,?,?,?,?,?,?)
        """,
        (uid(), admissions[0][0], "PT-0001", "OT", "scheduled", now, now),
    )

    conn.execute(
        """
        INSERT INTO infection_cases (
          id, patient_token, admission_id, ward, pathogen, severity,
          isolation_required, isolation_confirmed, isolation_room, status, reported_at, notes, synced_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            uid(),
            "PT-0002",
            admissions[1][0],
            "ICU",
            "MRSA",
            "moderate",
            1,
            1,
            "ISO-1",
            "active",
            now,
            "Contact precautions",
            now,
        ),
    )

    conn.execute(
        """
        INSERT INTO waitlist (
          id, patient_id, patient_name, phone, email, specialization, priority,
          requested_date, status, reason, created_at, synced_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            uid(),
            uid(),
            "Anita Rao",
            "9999990001",
            "anita@example.com",
            "Cardiology",
            "high",
            "2026-08-14",
            "waitlisted",
            "No slot today",
            now,
            now,
        ),
    )

    conn.execute(
        """
        INSERT INTO claims (
          id, patient_token, visit_id, tpa_id, tpa_name, claim_amount, status,
          created_at, submitted_date, approved_amount, denial_reason, claim_number,
          payer_type, risk_level, risk_score, stage, compliance_status, diagnosis_code,
          branch_id, synced_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            uid(),
            "PT-0001",
            None,
            "TPA1",
            "MediAssist",
            45000,
            "submitted",
            now,
            now,
            None,
            None,
            "CLM-1001",
            "insurance",
            "medium",
            0.42,
            "adjudication",
            "ok",
            "I21.9",
            branch,
            now,
        ),
    )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}")


if __name__ == "__main__":
    main()
