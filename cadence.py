"""
Per-app cadence — each app now defines its own check schedule, stored in the
database and editable from Admin: apps, instead of one global shift list in
config.py. Two cadence types:

- 'fixed_times': explicit list of times per day (e.g. Windchill's 3 shifts,
  or a single daily time for a once-a-day app).
- 'interval': checks are due every N minutes around the clock (e.g. hourly
  for Seeburger) — slots are generated on the fly rather than stored one by
  one, since 24 rows for every app would get unwieldy to hand-edit.
"""

from datetime import time as dtime

import db
import shift_utils as su


def get_slots_for_app(app_id):
    """Returns today's list of {code, label, start, grace_minutes} slots for
    an app, regardless of cadence type — this is what Submit check and
    Dashboard should iterate over instead of touching config.SHIFTS."""
    app = db.get_app(app_id)
    if not app:
        return []

    if app["cadence_type"] == "interval":
        interval = app["interval_minutes"] or 60
        grace = app["default_grace_minutes"] or 90
        slots = []
        minutes = 0
        while minutes < 24 * 60:
            h, m = divmod(minutes, 60)
            start = f"{h:02d}:{m:02d}"
            slots.append({
                "code": start,
                "label": f"{start} slot",
                "start": start,
                "grace_minutes": grace,
            })
            minutes += interval
        return slots

    rows = db.get_cadence_slots(app_id)
    return [
        {"code": r["code"], "label": r["label"], "start": r["start_time"], "grace_minutes": r["grace_minutes"]}
        for r in rows
    ]


def current_slot(app_id):
    """The slot that's currently 'open' — started, not yet superseded by the next one."""
    slots = get_slots_for_app(app_id)
    if not slots:
        return None
    now = su.now_ist().time()
    slots_sorted = sorted(slots, key=lambda s: su.parse_time_string(s["start"]))
    times = [(s, su.parse_time_string(s["start"])) for s in slots_sorted]
    current = times[-1][0]
    for s, t in times:
        if now >= t:
            current = s
    return current


def slot_by_code(app_id, code):
    for s in get_slots_for_app(app_id):
        if s["code"] == code:
            return s
    return None
