-- SQLite adaptation of Hospilot production schema (structure for Ask Hospilot).
-- Types: uuid/text arrays/jsonb -> TEXT; timestamps -> TEXT; numerics -> REAL.
-- Schema namespace flattened (no hospilot. prefix) for SQLite.

PRAGMA foreign_keys = ON;

CREATE TABLE appointments (
    id TEXT PRIMARY KEY,
    patient_id TEXT,
    provider_id TEXT,
    department_id TEXT,
    appointment_time TEXT,
    status TEXT,
    type TEXT,
    patient_name TEXT,
    phone TEXT,
    email TEXT,
    specialization TEXT,
    department_name TEXT,
    synced_at TEXT
);

CREATE TABLE beds (
    id TEXT PRIMARY KEY,
    branch_id TEXT,
    ward TEXT,
    bed_number TEXT,
    room_type TEXT,
    status TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    synced_at TEXT NOT NULL,
    ventilation TEXT,
    room_sharing TEXT,
    proximity INTEGER,
    floor INTEGER,
    wing TEXT,
    natural_light INTEGER,
    noise_level TEXT,
    features TEXT
);

CREATE TABLE departments (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT,
    synced_at TEXT NOT NULL,
    capacity INTEGER,
    target_occupancy_pct INTEGER
);

CREATE TABLE staff_roster (
    id TEXT PRIMARY KEY,
    area TEXT,
    area_label TEXT,
    role TEXT,
    shift TEXT,
    headcount INTEGER DEFAULT 0,
    assigned_load INTEGER DEFAULT 0,
    load_per_staff INTEGER DEFAULT 1,
    branch_id TEXT,
    synced_at TEXT
);

CREATE TABLE ipd_admissions (
    id TEXT PRIMARY KEY,
    patient_token TEXT,
    bed_id TEXT,
    department_id TEXT,
    admitted_at TEXT,
    expected_discharge_at TEXT,
    status TEXT,
    synced_at TEXT NOT NULL,
    discharge_ready INTEGER,
    discharge_blocked_reason TEXT,
    transfer_pending INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE patients (
    id TEXT PRIMARY KEY,
    first_name TEXT,
    last_name TEXT,
    uhid TEXT,
    synced_at TEXT
);

CREATE TABLE visits (
    id TEXT PRIMARY KEY,
    patient_token TEXT,
    department_id TEXT,
    arrived_at TEXT,
    status TEXT,
    chief_complaint TEXT,
    synced_at TEXT NOT NULL,
    triage_score INTEGER,
    visit_type TEXT,
    appointment_id TEXT
);

CREATE TABLE supplies (
    id TEXT PRIMARY KEY,
    item_code TEXT,
    item_name TEXT,
    category TEXT,
    current_stock REAL,
    min_stock REAL,
    unit TEXT,
    unit_cost REAL,
    last_ordered_at TEXT,
    last_received_at TEXT,
    synced_at TEXT
);

CREATE TABLE nursing_tasks (
    id TEXT PRIMARY KEY,
    admission_id TEXT,
    task TEXT NOT NULL,
    completed INTEGER,
    due_at TEXT,
    assigned_to TEXT,
    synced_at TEXT NOT NULL
);

CREATE TABLE ot_surgeries (
    id TEXT PRIMARY KEY,
    admission_id TEXT,
    patient_token TEXT,
    ward TEXT,
    status TEXT,
    created_at TEXT,
    synced_at TEXT
);

CREATE TABLE lab_orders (
    id TEXT PRIMARY KEY,
    visit_id TEXT,
    patient_token TEXT,
    ordered_by TEXT,
    status TEXT,
    priority TEXT,
    ordered_at TEXT,
    completed_at TEXT,
    synced_at TEXT
);

CREATE TABLE infection_cases (
    id TEXT PRIMARY KEY,
    patient_token TEXT,
    admission_id TEXT,
    ward TEXT,
    pathogen TEXT,
    severity TEXT,
    isolation_required INTEGER,
    isolation_confirmed INTEGER,
    isolation_room TEXT,
    status TEXT,
    reported_at TEXT,
    notes TEXT,
    synced_at TEXT
);

CREATE TABLE waitlist (
    id TEXT PRIMARY KEY,
    patient_id TEXT,
    patient_name TEXT,
    phone TEXT,
    email TEXT,
    specialization TEXT,
    priority TEXT DEFAULT 'medium',
    requested_date TEXT,
    status TEXT DEFAULT 'waitlisted',
    reason TEXT,
    created_at TEXT,
    synced_at TEXT
);

CREATE TABLE claims (
    id TEXT PRIMARY KEY,
    patient_token TEXT,
    visit_id TEXT,
    tpa_id TEXT,
    tpa_name TEXT,
    claim_amount REAL,
    status TEXT,
    created_at TEXT,
    submitted_date TEXT,
    approved_amount REAL,
    denial_reason TEXT,
    claim_number TEXT,
    payer_type TEXT,
    risk_level TEXT,
    risk_score REAL,
    stage TEXT,
    compliance_status TEXT,
    diagnosis_code TEXT,
    branch_id TEXT,
    synced_at TEXT
);

-- Convenience view: active bed occupancy by ward (helps text-to-SQL).
CREATE VIEW bed_occupancy_by_ward AS
SELECT
    b.ward,
    COUNT(*) AS total_active_beds,
    SUM(CASE WHEN lower(b.status) = 'available' THEN 1 ELSE 0 END) AS available_beds,
    SUM(CASE WHEN lower(b.status) = 'occupied' THEN 1 ELSE 0 END) AS occupied_beds,
    SUM(CASE WHEN lower(b.status) = 'reserved' THEN 1 ELSE 0 END) AS reserved_beds,
    SUM(CASE WHEN lower(b.status) = 'dirty' THEN 1 ELSE 0 END) AS dirty_beds,
    ROUND(
      100.0 * SUM(CASE WHEN lower(b.status) = 'occupied' THEN 1 ELSE 0 END)
      / NULLIF(COUNT(*), 0),
      1
    ) AS occupancy_percent
FROM beds b
WHERE b.is_active = 1
GROUP BY b.ward;

-- Staff pressure: load vs headcount.
CREATE VIEW staff_pressure AS
SELECT
    area,
    area_label,
    role,
    shift,
    headcount,
    assigned_load,
    load_per_staff,
    CASE
      WHEN headcount = 0 THEN NULL
      ELSE ROUND(1.0 * assigned_load / headcount, 2)
    END AS load_ratio,
    CASE
      WHEN headcount = 0 THEN 1
      WHEN assigned_load > headcount * load_per_staff THEN 1
      ELSE 0
    END AS is_short_staffed
FROM staff_roster;
