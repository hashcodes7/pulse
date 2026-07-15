"""
Central configuration for Pulse ("One heartbeat for every app") — the CE
application monitoring dashboard. APPS/SHIFTS/CHECKLISTS below are the
one-time bootstrap for Windchill NA only — further apps are onboarded from
the Admin: apps and Admin: checklist pages in the UI, not by editing this file.
"""

import os

# ---------------------------------------------------------------------------
# Bootstrap app only. Add further apps via Admin: apps in the running app.
# ---------------------------------------------------------------------------
APPS = [
    {"app_id": "WC_NA", "name": "Windchill NA", "cadence": "shift"},
]

# ---------------------------------------------------------------------------
# Shift schedule (IST), used for Windchill-style 3x/day cadence apps.
# "grace_minutes" = how long after shift start a check can still be logged
# on-time before it's flagged overdue.
# ---------------------------------------------------------------------------
SHIFTS = [
    {"code": "morning", "label": "Morning (07:30 IST)", "start": "07:30", "grace_minutes": 90},
    {"code": "afternoon", "label": "Afternoon (15:30 IST)", "start": "15:30", "grace_minutes": 90},
    {"code": "night", "label": "Night (22:30 IST)", "start": "22:30", "grace_minutes": 90},
]

# ---------------------------------------------------------------------------
# Windchill NA checklist — seeded directly from the existing daily monitoring
# tracker so nothing gets lost in the switch to the new tool.
# ---------------------------------------------------------------------------
CHECKLISTS = {
    "WC_NA": [
        {"sl_no": 1, "task": "Login to Windchill",
         "activity": "Check Windchill is up and running, admin/user is able to login",
         "navigation": "Login to Windchill NA"},
        {"sl_no": 2, "task": "OfficeWorker",
         "activity": "Check Office worker is up and running",
         "navigation": "Site --> Utilities --> Workers Administration"},
        {"sl_no": 3, "task": "LDAP/AD Connectivity",
         "activity": "Search for Username in Participant Administration",
         "navigation": "Organization --> Utilities --> Participation Administration --> Add user --> Search for AD users"},
        {"sl_no": 4, "task": "Disconnected Principal",
         "activity": "Check for any disconnected Participant",
         "navigation": "Organization --> Utilities --> Participation Administration --> Actions --> Search Disconnected Participant"},
        {"sl_no": 5, "task": "Windchill Queues",
         "activity": "Check if the queues are enabled and started. Check for severe or failed entries.",
         "navigation": "Site --> Utilities --> Queue Management"},
        {"sl_no": 6, "task": "External storage and content administration",
         "activity": "Check for any external storage vaults which have switched to read-only, validate mount status",
         "navigation": "Site --> Utilities --> File Server Administration --> Vault Configuration"},
        {"sl_no": 6, "task": "External storage and content administration",
         "activity": "Check for disabled vaults or folders",
         "navigation": "Site --> Utilities --> File Server Administration --> Vault Configuration"},
        {"sl_no": 6, "task": "External storage and content administration",
         "activity": "Check upload and download functionality",
         "navigation": "Quick links --> My Settings --> References --> Vaulting and Replication"},
        {"sl_no": 7, "task": "Server Status check",
         "activity": "Verify File Server is up and running from Server Status page",
         "navigation": "Site --> Utilities --> Server Status page"},
        {"sl_no": 8, "task": "Index Search",
         "activity": "Check Index/Advance Search response time",
         "navigation": "Global Search"},
        {"sl_no": 9, "task": "Cluster Node",
         "activity": "Check availability of all cluster nodes",
         "navigation": "Site --> Utilities --> Server Status page"},
        {"sl_no": 10, "task": "Active User Count",
         "activity": "Check number of active users",
         "navigation": "Site --> Utilities --> Server Status page"},
        {"sl_no": 11, "task": "Take queue status",
         "activity": "Note number of jobs processed, waiting entries, failed entries and completed jobs",
         "navigation": "Site --> Utilities --> Queue Management"},
        {"sl_no": 12, "task": "Publishing queues",
         "activity": "Check if the publishing jobs are running",
         "navigation": "Site --> Utilities --> WVS Job Monitor"},
        {"sl_no": 13, "task": "Cognos reporting",
         "activity": "Run a standard report using a valid complaint number",
         "navigation": "Site --> Utilities --> Quality --> Z_FMC_Complaint_Printout"},
    ]
}

STATUS_OPTIONS = ["Pass", "Warning", "Fail"]

# ---------------------------------------------------------------------------
# Actions available when a check is logged as Warning or Fail. Multi-select
# on the submission form; stored alongside the check so escalations, the
# weekly export, and alerts all carry what was actually done about it.
# ---------------------------------------------------------------------------
ACTION_OPTIONS = [
    "Informed L2 team",
    "Logged ticket",
    "Escalated to on-call",
    "Retried / self-resolved",
    "Informed application owner",
    "Other (see comment)",
]

# ---------------------------------------------------------------------------
# Alerting — fill these in on the AWS server (use environment variables,
# do not hardcode secrets in this file). Both channels fire on Warning/Fail.
# ---------------------------------------------------------------------------
TEAMS_WEBHOOK_URL = os.environ.get("CE_MON_TEAMS_WEBHOOK", "")

SMTP_HOST = os.environ.get("CE_MON_SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("CE_MON_SMTP_PORT", "587"))
SMTP_USER = os.environ.get("CE_MON_SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("CE_MON_SMTP_PASSWORD", "")
ALERT_EMAIL_FROM = os.environ.get("CE_MON_ALERT_FROM", "")
ALERT_EMAIL_TO = [
    addr.strip() for addr in os.environ.get("CE_MON_ALERT_TO", "").split(",") if addr.strip()
]

DB_PATH = os.environ.get("CE_MON_DB_PATH", os.path.join(os.path.dirname(__file__), "monitoring.db"))

# ---------------------------------------------------------------------------
# L1.5 roster — admin-maintained Excel file, one 'Name' column.
# Update via the Admin: roster page, or by replacing this file directly on
# the server and restarting (no restart needed if updated through the page).
# ---------------------------------------------------------------------------
ROSTER_XLSX_PATH = os.environ.get(
    "CE_MON_ROSTER_PATH", os.path.join(os.path.dirname(__file__), "roster.xlsx")
)

TIMEZONE = "Asia/Kolkata"

# ---------------------------------------------------------------------------
# Bootstrap admin account — created automatically on first run if no users
# exist yet, so there's someone who can log in and grant access to others.
# Change the password via the Admin: users page after first login, or set
# these env vars before first run to pick your own.
# ---------------------------------------------------------------------------
BOOTSTRAP_ADMIN_USER = os.environ.get("CE_MON_ADMIN_USER", "admin")
BOOTSTRAP_ADMIN_PASSWORD = os.environ.get("CE_MON_ADMIN_PASSWORD", "changeme123")
