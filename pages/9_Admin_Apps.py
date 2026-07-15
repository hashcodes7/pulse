import streamlit as st

import db
import auth_gate
import branding

st.set_page_config(page_title=f"{branding.APP_NAME} — Admin: apps", page_icon="\U0001F5C3", layout="wide")
branding.apply_logo()

user = auth_gate.require_login(min_role="admin")

st.title("Admin: apps")
st.caption("Onboard a new app and its check cadence here — no config file edits, no restart.")

apps = db.get_apps(include_inactive=True)

st.subheader("Existing apps")
if not apps:
    st.info("No apps yet — add the first one below.")
else:
    for app in apps:
        with st.container(border=True):
            cols = st.columns([3, 2, 2, 2])
            cols[0].markdown(f"**{app['name']}**  \n`{app['app_id']}`")
            if app["cadence_type"] == "interval":
                cols[1].markdown(f"Every {app['interval_minutes']} min")
            else:
                slot_count = len(db.get_cadence_slots(app["app_id"]))
                cols[1].markdown(f"{slot_count} fixed time(s)/day")
            cols[2].markdown(f"Grace: {app['default_grace_minutes']} min")
            status_label = "Active" if app["active"] else "Inactive"
            if cols[3].button(("Deactivate" if app["active"] else "Reactivate"), key=f"toggle_{app['app_id']}"):
                db.set_app_active(app["app_id"], not app["active"])
                st.rerun()
            cols[3].caption(status_label)

            if app["cadence_type"] == "fixed_times":
                with st.expander(f"Edit {app['name']} cadence"):
                    slots = db.get_cadence_slots(app["app_id"])
                    import pandas as pd
                    slots_df = pd.DataFrame([
                        {"Label": s["label"], "Start time (HH:MM)": s["start_time"], "Grace minutes": s["grace_minutes"]}
                        for s in slots
                    ]) if slots else pd.DataFrame(columns=["Label", "Start time (HH:MM)", "Grace minutes"])
                    edited = st.data_editor(
                        slots_df, num_rows="dynamic", use_container_width=True,
                        key=f"edit_slots_{app['app_id']}",
                    )
                    if st.button("Save cadence", key=f"save_slots_{app['app_id']}"):
                        new_slots = []
                        for i, r in edited.iterrows():
                            label = str(r.get("Label", "")).strip()
                            start = str(r.get("Start time (HH:MM)", "")).strip()
                            if not label or not start:
                                continue
                            grace = r.get("Grace minutes", 90)
                            try:
                                grace = int(grace)
                            except (ValueError, TypeError):
                                grace = 90
                            new_slots.append({
                                "code": start, "label": label, "start_time": start, "grace_minutes": grace,
                            })
                        if not new_slots:
                            st.error("Add at least one row with a label and a start time.")
                        else:
                            db.update_app_cadence(app["app_id"], "fixed_times", fixed_slots=new_slots)
                            st.success("Cadence updated.")
                            st.rerun()

st.divider()
st.subheader("Add a new app")

with st.form("new_app_form"):
    name = st.text_input("Application name", placeholder="e.g. Seeburger")
    app_id_input = st.text_input(
        "App ID (short code, no spaces)", placeholder="e.g. SEEBURGER",
        help="Used internally, not shown to L1.5. Letters, numbers, underscores.",
    )
    cadence_type = st.radio(
        "Check cadence",
        ["Fixed shift times", "Regular interval (e.g. hourly)"],
        horizontal=True,
    )

    fixed_slots_df = None
    interval_minutes = None
    default_grace = st.number_input("Grace period (minutes)", min_value=5, max_value=720, value=90, step=5,
                                     help="How long past a slot's start time before it's flagged overdue.")

    if cadence_type == "Fixed shift times":
        st.caption("Add one row per check time, e.g. Morning / 07:30, Afternoon / 15:30, Night / 22:30. "
                   "For a once-a-day app, just add one row.")
        import pandas as pd
        fixed_slots_df = st.data_editor(
            pd.DataFrame(columns=["Label", "Start time (HH:MM)", "Grace minutes"]),
            num_rows="dynamic", use_container_width=True, key="new_app_slots",
        )
    else:
        interval_minutes = st.number_input("Check every N minutes", min_value=5, max_value=1440, value=60, step=5)

    submitted = st.form_submit_button("Create app", type="primary")

if submitted:
    if not name.strip() or not app_id_input.strip():
        st.error("Both application name and app ID are required.")
    else:
        clean_id = app_id_input.strip().upper().replace(" ", "_")
        try:
            if cadence_type == "Fixed shift times":
                slots = []
                for _, r in fixed_slots_df.iterrows():
                    label = str(r.get("Label", "")).strip()
                    start = str(r.get("Start time (HH:MM)", "")).strip()
                    if not label or not start:
                        continue
                    grace = r.get("Grace minutes", default_grace)
                    try:
                        grace = int(grace)
                    except (ValueError, TypeError):
                        grace = int(default_grace)
                    slots.append({"code": start, "label": label, "start_time": start, "grace_minutes": grace})
                if not slots:
                    st.error("Add at least one row with a label and a start time before creating the app.")
                    st.stop()
                db.create_app(clean_id, name.strip(), cadence_type="fixed_times",
                               default_grace_minutes=int(default_grace), fixed_slots=slots)
            else:
                db.create_app(clean_id, name.strip(), cadence_type="interval",
                               interval_minutes=int(interval_minutes), default_grace_minutes=int(default_grace))
            st.success(f"{name} added. Set up its checklist next on the Admin: checklist page.")
            st.rerun()
        except ValueError as e:
            st.error(str(e))
