"""
Strict data validation for Pulse ("One heartbeat for every app").
Enforces data type and format restrictions on all inputs before data propagates to the database.
"""

import re


def validate_app_id(app_id: str) -> str:
    if not isinstance(app_id, str):
        raise ValueError("App ID must be a string.")
    clean = app_id.strip().upper()
    if not clean:
        raise ValueError("App ID is required.")
    if not re.match(r"^[A-Z0-9_]{2,20}$", clean):
        raise ValueError(
            "App ID must be 2-20 characters long and contain only letters, numbers, and underscores (e.g. WC_NA, SEEBURGER)."
        )
    return clean


def validate_app_name(name: str) -> str:
    if not isinstance(name, str):
        raise ValueError("Application name must be a string.")
    clean = name.strip()
    if not clean:
        raise ValueError("Application name is required.")
    if len(clean) < 2 or len(clean) > 50:
        raise ValueError("Application name must be between 2 and 50 characters.")
    return clean


def validate_start_time(start_str: str) -> str:
    if not isinstance(start_str, str):
        raise ValueError("Start time must be a string.")
    clean = start_str.strip()
    if not clean:
        raise ValueError("Start time is required.")
    # Enforce strict 24-hour HH:MM format (00:00 to 23:59)
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", clean):
        raise ValueError(
            f"Invalid time format '{clean}'. Must be 24-hour HH:MM format (e.g. 07:30, 15:30, 22:30)."
        )
    return clean


def validate_grace_minutes(grace) -> int:
    try:
        val = int(grace)
    except (ValueError, TypeError):
        raise ValueError("Grace period must be a valid integer.")
    if val < 5 or val > 1440:
        raise ValueError("Grace period must be between 5 and 1440 minutes (24 hours).")
    return val


def validate_interval_minutes(interval) -> int:
    try:
        val = int(interval)
    except (ValueError, TypeError):
        raise ValueError("Check interval must be a valid integer.")
    if val < 5 or val > 1440:
        raise ValueError("Check interval must be between 5 and 1440 minutes.")
    return val


def validate_username(username: str) -> str:
    if not isinstance(username, str):
        raise ValueError("Username must be a string.")
    clean = username.strip().lower()
    if not clean:
        raise ValueError("Username is required.")
    if not re.match(r"^[a-z0-9_]{3,30}$", clean):
        raise ValueError(
            "Username must be 3-30 characters long and contain only letters, numbers, and underscores."
        )
    return clean


def validate_display_name(display_name: str) -> str:
    if not isinstance(display_name, str):
        raise ValueError("Display name must be a string.")
    clean = display_name.strip()
    if not clean:
        raise ValueError("Display name is required.")
    if len(clean) < 2 or len(clean) > 50:
        raise ValueError("Display name must be between 2 and 50 characters.")
    return clean


def validate_password(password: str) -> str:
    if not isinstance(password, str):
        raise ValueError("Password must be a string.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password) > 100:
        raise ValueError("Password must not exceed 100 characters.")
    return password


def validate_ticket_ref(ticket_ref: str) -> str:
    if not ticket_ref:
        return ""
    clean = str(ticket_ref).strip()
    if not clean:
        return ""
    if len(clean) > 50:
        raise ValueError("Ticket reference must not exceed 50 characters.")
    if not re.match(r"^[A-Za-z0-9_\-/#]+$", clean):
        raise ValueError(
            "Ticket reference contains invalid characters. Use letters, numbers, hyphens, and slashes (e.g. INC0012345)."
        )
    return clean


def validate_comment(comment: str) -> str:
    if not comment:
        return ""
    clean = str(comment).strip()
    if len(clean) > 1000:
        raise ValueError("Comment must not exceed 1000 characters.")
    return clean


def validate_person_name(name: str) -> str:
    if not isinstance(name, str):
        raise ValueError("Name must be a string.")
    clean = name.strip()
    if not clean:
        raise ValueError("Name is required.")
    if len(clean) < 2 or len(clean) > 100:
        raise ValueError("Name must be between 2 and 100 characters.")
    return clean
