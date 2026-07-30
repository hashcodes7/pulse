"""
SQLite data layer for the CE Application Monitoring Dashboard.
One database, app-agnostic schema — adding Seeburger/TWX/Polarion later
means adding rows, not tables.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, date

import config
import validators


def get_connection():
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_cursor(commit=False):
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    finally:
        conn.close()


def init_db():
    with db_cursor(commit=True) as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS apps (
                app_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                cadence TEXT NOT NULL
            )
        """)
        # Migration: apps created before UI-driven cadence config existed.
        app_cols = {row["name"] for row in cur.execute("PRAGMA table_info(apps)")}
        if "cadence_type" not in app_cols:
            cur.execute("ALTER TABLE apps ADD COLUMN cadence_type TEXT NOT NULL DEFAULT 'fixed_times'")
        if "interval_minutes" not in app_cols:
            cur.execute("ALTER TABLE apps ADD COLUMN interval_minutes INTEGER")
        if "default_grace_minutes" not in app_cols:
            cur.execute("ALTER TABLE apps ADD COLUMN default_grace_minutes INTEGER NOT NULL DEFAULT 90")
        if "active" not in app_cols:
            cur.execute("ALTER TABLE apps ADD COLUMN active INTEGER NOT NULL DEFAULT 1")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS cadence_slots (
                slot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id TEXT NOT NULL REFERENCES apps(app_id),
                code TEXT NOT NULL,
                label TEXT NOT NULL,
                start_time TEXT NOT NULL,
                grace_minutes INTEGER NOT NULL DEFAULT 90,
                sort_order INTEGER NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS checklist_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id TEXT NOT NULL REFERENCES apps(app_id),
                sl_no INTEGER,
                task TEXT NOT NULL,
                activity TEXT NOT NULL,
                navigation TEXT,
                sort_order INTEGER NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                submission_id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id TEXT NOT NULL REFERENCES apps(app_id),
                item_id INTEGER NOT NULL REFERENCES checklist_items(item_id),
                check_date TEXT NOT NULL,
                shift_code TEXT,
                performed_by TEXT NOT NULL,
                status TEXT NOT NULL,
                comment TEXT,
                verified INTEGER NOT NULL DEFAULT 0,
                submitted_at TEXT NOT NULL,
                actions_taken TEXT,
                ticket_ref TEXT
            )
        """)
        # Migration for databases created before actions_taken/ticket_ref existed.
        existing_cols = {row["name"] for row in cur.execute("PRAGMA table_info(submissions)")}
        if "actions_taken" not in existing_cols:
            cur.execute("ALTER TABLE submissions ADD COLUMN actions_taken TEXT")
        if "ticket_ref" not in existing_cols:
            cur.execute("ALTER TABLE submissions ADD COLUMN ticket_ref TEXT")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS escalations (
                escalation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                submission_id INTEGER NOT NULL REFERENCES submissions(submission_id),
                created_at TEXT NOT NULL,
                teams_sent INTEGER NOT NULL DEFAULT 0,
                email_sent INTEGER NOT NULL DEFAULT 0,
                acknowledged INTEGER NOT NULL DEFAULT 0,
                acknowledged_by TEXT,
                acknowledged_at TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                display_name TEXT,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'submitter',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sub_date ON submissions(check_date)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sub_app ON submissions(app_id)")


def seed_reference_data():
    """Idempotent seed: inserts apps + checklist items only if not already present.
    This is just the bootstrap (Windchill NA) — further apps are added through
    the Admin: apps page, not by editing this file."""
    with db_cursor(commit=True) as cur:
        for app in config.APPS:
            cur.execute(
                """INSERT OR IGNORE INTO apps
                   (app_id, name, cadence, cadence_type, default_grace_minutes, active)
                   VALUES (?, ?, ?, 'fixed_times', 90, 1)""",
                (app["app_id"], app["name"], app["cadence"]),
            )
            cur.execute("SELECT COUNT(*) AS c FROM cadence_slots WHERE app_id = ?", (app["app_id"],))
            if cur.fetchone()["c"] == 0:
                for i, shift in enumerate(config.SHIFTS):
                    cur.execute(
                        """INSERT INTO cadence_slots (app_id, code, label, start_time, grace_minutes, sort_order)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (app["app_id"], shift["code"], shift["label"], shift["start"],
                         shift["grace_minutes"], i),
                    )

        for app_id, items in config.CHECKLISTS.items():
            cur.execute("SELECT COUNT(*) AS c FROM checklist_items WHERE app_id = ?", (app_id,))
            if cur.fetchone()["c"] > 0:
                continue
            for i, item in enumerate(items):
                cur.execute(
                    """INSERT INTO checklist_items
                       (app_id, sl_no, task, activity, navigation, sort_order, active)
                       VALUES (?, ?, ?, ?, ?, ?, 1)""",
                    (app_id, item["sl_no"], item["task"], item["activity"], item["navigation"], i),
                )


def get_apps(include_inactive=False):
    with db_cursor() as cur:
        if include_inactive:
            cur.execute("SELECT * FROM apps ORDER BY name")
        else:
            cur.execute("SELECT * FROM apps WHERE active = 1 ORDER BY name")
        return [dict(r) for r in cur.fetchall()]


def get_app(app_id):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM apps WHERE app_id = ?", (app_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def create_app(app_id, name, cadence_type, interval_minutes=None, default_grace_minutes=90,
               fixed_slots=None):
    """cadence_type is 'fixed_times' or 'interval'. For 'fixed_times', pass
    fixed_slots as a list of {code, label, start_time, grace_minutes}. For
    'interval', pass interval_minutes (e.g. 60 for hourly)."""
    app_id = validators.validate_app_id(app_id)
    name = validators.validate_app_name(name)
    default_grace_minutes = validators.validate_grace_minutes(default_grace_minutes)
    if cadence_type == "interval":
        interval_minutes = validators.validate_interval_minutes(interval_minutes)
    elif cadence_type == "fixed_times" and fixed_slots:
        for slot in fixed_slots:
            validators.validate_start_time(slot.get("start_time") or slot.get("code") or "")
            validators.validate_grace_minutes(slot.get("grace_minutes", default_grace_minutes))

    cadence_label = "shift" if cadence_type == "fixed_times" else "interval"
    with db_cursor(commit=True) as cur:
        cur.execute("SELECT 1 FROM apps WHERE app_id = ?", (app_id,))
        if cur.fetchone():
            raise ValueError(f"An app with ID '{app_id}' already exists.")
        cur.execute(
            """INSERT INTO apps (app_id, name, cadence, cadence_type, interval_minutes,
                                  default_grace_minutes, active)
               VALUES (?, ?, ?, ?, ?, ?, 1)""",
            (app_id, name, cadence_label, cadence_type, interval_minutes, default_grace_minutes),
        )
        if cadence_type == "fixed_times" and fixed_slots:
            for i, slot in enumerate(fixed_slots):
                cur.execute(
                    """INSERT INTO cadence_slots (app_id, code, label, start_time, grace_minutes, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (app_id, slot["code"], slot["label"], slot["start_time"],
                     slot.get("grace_minutes", default_grace_minutes), i),
                )


def update_app_cadence(app_id, cadence_type, interval_minutes=None, default_grace_minutes=90,
                        fixed_slots=None):
    default_grace_minutes = validators.validate_grace_minutes(default_grace_minutes)
    if cadence_type == "interval":
        interval_minutes = validators.validate_interval_minutes(interval_minutes)
    elif cadence_type == "fixed_times" and fixed_slots:
        for slot in fixed_slots:
            validators.validate_start_time(slot.get("start_time") or slot.get("code") or "")
            validators.validate_grace_minutes(slot.get("grace_minutes", default_grace_minutes))

    cadence_label = "shift" if cadence_type == "fixed_times" else "interval"
    with db_cursor(commit=True) as cur:
        cur.execute(
            """UPDATE apps SET cadence = ?, cadence_type = ?, interval_minutes = ?,
               default_grace_minutes = ? WHERE app_id = ?""",
            (cadence_label, cadence_type, interval_minutes, default_grace_minutes, app_id),
        )
        cur.execute("DELETE FROM cadence_slots WHERE app_id = ?", (app_id,))
        if cadence_type == "fixed_times" and fixed_slots:
            for i, slot in enumerate(fixed_slots):
                cur.execute(
                    """INSERT INTO cadence_slots (app_id, code, label, start_time, grace_minutes, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (app_id, slot["code"], slot["label"], slot["start_time"],
                     slot.get("grace_minutes", default_grace_minutes), i),
                )


def set_app_active(app_id, active):
    with db_cursor(commit=True) as cur:
        cur.execute("UPDATE apps SET active = ? WHERE app_id = ?", (int(active), app_id))


def get_cadence_slots(app_id):
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM cadence_slots WHERE app_id = ? ORDER BY sort_order",
            (app_id,),
        )
        return [dict(r) for r in cur.fetchall()]


def replace_checklist(app_id, items):
    """Swaps in a new checklist for an app. Old items are deactivated, not deleted,
    so historical submissions (which reference item_id) still resolve correctly
    in escalations, exports, and trend queries — they just won't appear as
    'current' checks going forward."""
    with db_cursor(commit=True) as cur:
        cur.execute("UPDATE checklist_items SET active = 0 WHERE app_id = ?", (app_id,))
        for i, item in enumerate(items):
            cur.execute(
                """INSERT INTO checklist_items
                   (app_id, sl_no, task, activity, navigation, sort_order, active)
                   VALUES (?, ?, ?, ?, ?, ?, 1)""",
                (app_id, item.get("sl_no"), item["task"], item["activity"],
                 item.get("navigation", ""), i),
            )


def get_checklist(app_id):
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM checklist_items WHERE app_id = ? AND active = 1 ORDER BY sort_order",
            (app_id,),
        )
        return [dict(r) for r in cur.fetchall()]


def get_submissions_for_shift(app_id, check_date, shift_code):
    with db_cursor() as cur:
        cur.execute(
            """SELECT item_id, status FROM submissions
               WHERE app_id = ? AND check_date = ? AND shift_code = ?""",
            (app_id, check_date, shift_code),
        )
        return {r["item_id"]: r["status"] for r in cur.fetchall()}


def insert_submission(app_id, item_id, check_date, shift_code, performed_by, status, comment,
                       verified, actions_taken=None, ticket_ref=None):
    performed_by = validators.validate_person_name(performed_by)
    if status not in config.STATUS_OPTIONS:
        raise ValueError(f"Status must be one of {config.STATUS_OPTIONS}")
    comment = validators.validate_comment(comment)
    ticket_ref = validators.validate_ticket_ref(ticket_ref)
    if status in ("Fail", "Warning") and not actions_taken:
        raise ValueError("At least one action taken must be selected when status is Warning or Fail.")

    now = datetime.now().isoformat(timespec="seconds")
    actions_str = ", ".join(actions_taken) if actions_taken else None
    with db_cursor(commit=True) as cur:
        cur.execute(
            """INSERT INTO submissions
               (app_id, item_id, check_date, shift_code, performed_by, status, comment, verified,
                submitted_at, actions_taken, ticket_ref)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (app_id, item_id, check_date, shift_code, performed_by, status, comment, int(verified),
             now, actions_str, ticket_ref),
        )
        submission_id = cur.lastrowid
        if status in ("Fail", "Warning"):
            cur.execute(
                "INSERT INTO escalations (submission_id, created_at) VALUES (?, ?)",
                (submission_id, now),
            )
        return submission_id


def get_recent_submissions(app_id, days=14):
    with db_cursor() as cur:
        cur.execute(
            """SELECT s.*, c.task FROM submissions s
               JOIN checklist_items c ON c.item_id = s.item_id
               WHERE s.app_id = ? AND date(s.check_date) >= date('now', ?)
               ORDER BY s.submitted_at DESC""",
            (app_id, f"-{days} days"),
        )
        return [dict(r) for r in cur.fetchall()]


def get_open_escalations(app_id=None):
    with db_cursor() as cur:
        query = """
            SELECT e.*, s.app_id, s.check_date, s.shift_code, s.performed_by,
                   s.status, s.comment, s.submitted_at, s.actions_taken, s.ticket_ref, c.task
            FROM escalations e
            JOIN submissions s ON s.submission_id = e.submission_id
            JOIN checklist_items c ON c.item_id = s.item_id
            WHERE e.acknowledged = 0
        """
        params = ()
        if app_id:
            query += " AND s.app_id = ?"
            params = (app_id,)
        query += " ORDER BY e.created_at DESC"
        cur.execute(query, params)
        return [dict(r) for r in cur.fetchall()]


def acknowledge_escalation(escalation_id, acknowledged_by):
    acknowledged_by = validators.validate_person_name(acknowledged_by)
    now = datetime.now().isoformat(timespec="seconds")
    with db_cursor(commit=True) as cur:
        cur.execute(
            """UPDATE escalations SET acknowledged = 1, acknowledged_by = ?, acknowledged_at = ?
               WHERE escalation_id = ?""",
            (acknowledged_by, now, escalation_id),
        )


def mark_escalation_notified(escalation_id, teams_sent=None, email_sent=None):
    fields, params = [], []
    if teams_sent is not None:
        fields.append("teams_sent = ?")
        params.append(int(teams_sent))
    if email_sent is not None:
        fields.append("email_sent = ?")
        params.append(int(email_sent))
    if not fields:
        return
    params.append(escalation_id)
    with db_cursor(commit=True) as cur:
        cur.execute(f"UPDATE escalations SET {', '.join(fields)} WHERE escalation_id = ?", params)


def get_submissions_range(app_id, start_date, end_date):
    with db_cursor() as cur:
        cur.execute(
            """SELECT s.*, c.task, c.activity FROM submissions s
               JOIN checklist_items c ON c.item_id = s.item_id
               WHERE s.app_id = ? AND date(s.check_date) BETWEEN date(?) AND date(?)
               ORDER BY s.check_date, s.shift_code, c.sort_order""",
            (app_id, start_date, end_date),
        )
        return [dict(r) for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# Users (auth). Passwords are hashed in auth.py before reaching this layer —
# db.py never sees a plaintext password.
# ---------------------------------------------------------------------------

def create_user(username, display_name, password_hash, salt, role="submitter"):
    now = datetime.now().isoformat(timespec="seconds")
    with db_cursor(commit=True) as cur:
        cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise ValueError(f"Username '{username}' is already taken.")
        cur.execute(
            """INSERT INTO users (username, display_name, password_hash, salt, role, active, created_at)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            (username, display_name, password_hash, salt, role, now),
        )


def get_user(username):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return dict(row) if row else None


def list_users():
    with db_cursor() as cur:
        cur.execute("SELECT username, display_name, role, active, created_at FROM users ORDER BY username")
        return [dict(r) for r in cur.fetchall()]


def set_user_role(username, role):
    with db_cursor(commit=True) as cur:
        cur.execute("UPDATE users SET role = ? WHERE username = ?", (role, username))


def set_user_active(username, active):
    with db_cursor(commit=True) as cur:
        cur.execute("UPDATE users SET active = ? WHERE username = ?", (int(active), username))


def count_users():
    with db_cursor() as cur:
        cur.execute("SELECT COUNT(*) AS c FROM users")
        return cur.fetchone()["c"]
