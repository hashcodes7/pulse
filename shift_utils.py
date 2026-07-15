"""Shift/time helpers — kept separate so the cadence logic is testable and reusable."""

from datetime import datetime, date, time as dtime

import config

try:
    from zoneinfo import ZoneInfo
    IST = ZoneInfo(config.TIMEZONE)
except Exception:
    IST = None


def now_ist():
    if IST:
        return datetime.now(IST)
    return datetime.now()


def today_ist():
    return now_ist().date()


def shift_by_code(code):
    for s in config.SHIFTS:
        if s["code"] == code:
            return s
    return None


def current_shift():
    """Returns the shift that is currently 'open' (started, not yet superseded by the next one)."""
    now = now_ist().time()
    shifts_sorted = sorted(config.SHIFTS, key=lambda s: s["start"])
    times = [(s, dtime.fromisoformat(s["start"] + ":00")) for s in shifts_sorted]
    current = times[-1][0]
    for s, t in times:
        if now >= t:
            current = s
    return current


def is_shift_overdue(shift, check_date, completed):
    """A shift is overdue if we're past start+grace on/after check_date and not completed."""
    start_t = dtime.fromisoformat(shift["start"] + ":00")
    shift_dt = datetime.combine(check_date, start_t)
    if IST:
        shift_dt = shift_dt.replace(tzinfo=IST)
    grace = shift["grace_minutes"]
    deadline = shift_dt.timestamp() + grace * 60
    return (not completed) and (now_ist().timestamp() > deadline) and (check_date <= today_ist())
