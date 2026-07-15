from datetime import timedelta

import pandas as pd
import streamlit as st

import db
import cadence
import shift_utils as su
import branding

st.set_page_config(page_title=f"{branding.APP_NAME} — Dashboard", page_icon="\U0001F4CA", layout="wide")
branding.apply_logo()

st.title("Monitoring dashboard")

apps = db.get_apps()
if not apps:
    st.info("No apps onboarded yet.")
    st.stop()
app_lookup = {a["name"]: a["app_id"] for a in apps}
app_name = st.selectbox("Application", list(app_lookup.keys()))
app_id = app_lookup[app_name]

checklist = db.get_checklist(app_id)
today = su.today_ist()
slots = cadence.get_slots_for_app(app_id)

# --- Today's slot completion + overdue flags -------------------------------
st.subheader("Today's status")

slot_rows = []
for slot in slots:
    completed = db.get_submissions_for_shift(app_id, str(today), slot["code"])
    done = len(completed)
    total = len(checklist)
    overdue = su.is_shift_overdue(slot, today, done >= total and total > 0)
    slot_rows.append({"label": slot["label"], "done": done, "total": total, "overdue": overdue})

overdue_labels = [r["label"] for r in slot_rows if r["overdue"]]

if len(slots) <= 6:
    cols = st.columns(len(slots)) if slots else []
    for col, row in zip(cols, slot_rows):
        with col:
            st.metric(row["label"], f"{row['done']}/{row['total']}",
                      delta="Overdue" if row["overdue"] else None,
                      delta_color="inverse" if row["overdue"] else "normal")
else:
    done_today = sum(r["done"] for r in slot_rows)
    total_today = sum(r["total"] for r in slot_rows)
    c1, c2 = st.columns(2)
    c1.metric("Slots logged today", f"{done_today}/{total_today}")
    c2.metric("Overdue slots", len(overdue_labels))
    with st.expander("Slot-by-slot detail"):
        st.dataframe(pd.DataFrame(slot_rows), use_container_width=True, hide_index=True)

if overdue_labels:
    shown = ", ".join(overdue_labels[:5]) + (f" (+{len(overdue_labels) - 5} more)" if len(overdue_labels) > 5 else "")
    st.error(f"Overdue: {shown} — checklist not fully logged past grace period.")

st.divider()

# --- Recent submissions + pass/warn/fail breakdown -------------------------
recent = db.get_recent_submissions(app_id, days=14)
df = pd.DataFrame(recent)

st.subheader("Last 14 days")
if df.empty:
    st.info("No submissions logged yet.")
else:
    c1, c2, c3 = st.columns(3)
    c1.metric("Pass", int((df["status"] == "Pass").sum()))
    c2.metric("Warning", int((df["status"] == "Warning").sum()))
    c3.metric("Fail", int((df["status"] == "Fail").sum()))

    df["check_date"] = pd.to_datetime(df["check_date"])
    daily = df.groupby([df["check_date"].dt.date, "status"]).size().unstack(fill_value=0)
    status_order = ["Pass", "Warning", "Fail"]
    status_colors = ["#22C55E", "#F59E0B", "#EF4444"]  # green, amber, red
    for s in status_order:
        if s not in daily.columns:
            daily[s] = 0
    daily = daily[status_order]
    st.bar_chart(daily, color=status_colors)

    st.subheader("Recent entries")
    display_cols = ["check_date", "shift_code", "task", "status", "performed_by", "comment"]
    st.dataframe(df[display_cols].head(50), use_container_width=True, hide_index=True)
