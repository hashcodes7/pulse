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


def parse_time_string(val):
    """Parses a time string into a datetime.time object robustly.
    Handles standard ISO formats as well as custom strings like '11.30 AM IST', '11:30 AM', etc.
    """
    if isinstance(val, dtime):
        return val
    if not val:
        return dtime(0, 0)

    s = str(val).strip()

    # Remove trailing :00 if it was mistakenly appended to AM/PM/timezone text
    if s.endswith(":00") and ("AM" in s.upper() or "PM" in s.upper() or "IST" in s.upper()):
        s = s[:-3].strip()

    # Remove trailing timezone words (e.g. 'IST', 'UTC', etc.)
    for tz in ["IST", "UTC", "PST", "EST", "CST", "MST", "GMT"]:
        if s.upper().endswith(tz):
            s = s[:-len(tz)].strip()

    # Try ISO format directly first (e.g., '07:30', '15:30:00')
    try:
        return dtime.fromisoformat(s)
    except Exception:
        pass

    # Try standard strptime formats
    formats = [
        "%H:%M",
        "%H:%M:%S",
        "%I:%M %p",
        "%I.%M %p",
        "%I:%M:%S %p",
        "%I %p",
        "%H.%M",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(s, fmt).time()
        except ValueError:
            pass

    # If '.' was used instead of ':' (e.g., '11.30' or '11.30 AM')
    if "." in s and ":" not in s:
        s_colon = s.replace(".", ":")
        try:
            return dtime.fromisoformat(s_colon)
        except Exception:
            pass
        for fmt in formats:
            try:
                return datetime.strptime(s_colon, fmt).time()
            except ValueError:
                pass

    return dtime(0, 0)


def shift_by_code(code):
    for s in config.SHIFTS:
        if s["code"] == code:
            return s
    return None


def current_shift():
    """Returns the shift that is currently 'open' (started, not yet superseded by the next one)."""
    now = now_ist().time()
    shifts_sorted = sorted(config.SHIFTS, key=lambda s: parse_time_string(s["start"]))
    times = [(s, parse_time_string(s["start"])) for s in shifts_sorted]
    current = times[-1][0]
    for s, t in times:
        if now >= t:
            current = s
    return current


def is_shift_overdue(shift, check_date, completed):
    """A shift is overdue if we're past start+grace on/after check_date and not completed."""
    start_t = parse_time_string(shift["start"])
    shift_dt = datetime.combine(check_date, start_t)
    if IST:
        shift_dt = shift_dt.replace(tzinfo=IST)
    grace = shift["grace_minutes"]
    deadline = shift_dt.timestamp() + grace * 60
    return (not completed) and (now_ist().timestamp() > deadline) and (check_date <= today_ist())

