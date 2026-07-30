import streamlit as st

import config
import db
import shift_utils as su
import cadence
import alerts
import roster
import auth_gate
import branding
import validators

st.set_page_config(page_title=f"{branding.APP_NAME} — Submit check", page_icon="\U0001F4DD", layout="wide")
branding.apply_logo()

user = auth_gate.require_login()

st.title("Submit monitoring check")
st.caption(f"Logged in as {user['display_name']}")

apps = db.get_apps()
if not apps:
    st.warning("No apps onboarded yet. Ask an admin to add one on the Admin: apps page.")
    st.stop()
app_lookup = {a["name"]: a["app_id"] for a in apps}
app_name = st.selectbox("Application", list(app_lookup.keys()))
app_id = app_lookup[app_name]

check_date = st.date_input("Check date", value=su.today_ist())

slots = cadence.get_slots_for_app(app_id)
if not slots:
    st.warning("This app has no cadence slots configured yet. Ask an admin to set one up on Admin: apps.")
    st.stop()
slot_options = {s["label"]: s["code"] for s in slots}
default_slot = cadence.current_slot(app_id)
default_label = default_slot["label"] if default_slot else list(slot_options.keys())[0]
shift_label = st.selectbox(
    "Shift / slot",
    list(slot_options.keys()),
    index=list(slot_options.keys()).index(default_label) if default_label in slot_options else 0,
)
shift_code = slot_options[shift_label]

roster_names = roster.load_roster()
if not roster_names:
    st.error(
        "No names found in the roster file. Ask the admin to upload one on the "
        "Admin: roster page before checks can be logged."
    )
    st.stop()
performed_by = st.selectbox("Performed by", roster_names)

st.divider()

checklist = db.get_checklist(app_id)
already_done = db.get_submissions_for_shift(app_id, str(check_date), shift_code)

remaining = [c for c in checklist if c["item_id"] not in already_done]
done_count = len(checklist) - len(remaining)
st.progress(done_count / len(checklist) if checklist else 0,
            text=f"{done_count}/{len(checklist)} checks logged for this shift")

if not remaining:
    st.success("All checklist items for this shift have been logged.")
else:
    item = remaining[0]
    st.subheader(f"Check {item['sl_no']}: {item['task']}")
    st.write(item["activity"])
    if item["navigation"]:
        st.caption(f"Navigation: {item['navigation']}")

    status = st.radio("Status", config.STATUS_OPTIONS, horizontal=True)
    comment = st.text_area("Comments / observations")
    verified = st.checkbox("Verified", value=True)

    actions_taken = []
    ticket_ref = ""
    if status in ("Warning", "Fail"):
        st.markdown("**This needs follow-up — what's being done about it?**")
        actions_taken = st.multiselect("Actions taken", config.ACTION_OPTIONS)
        ticket_ref = st.text_input("Ticket reference (if logged)", placeholder="e.g. INC0012345")

    if st.button("Save and continue", type="primary"):
        try:
            clean_by = validators.validate_person_name(performed_by)
            clean_comment = validators.validate_comment(comment)
            clean_ticket = validators.validate_ticket_ref(ticket_ref) if ticket_ref else ""
            if status in ("Warning", "Fail") and not actions_taken:
                st.error("Please select at least one action taken when status is Warning or Fail.")
                st.stop()

            submission_id = db.insert_submission(
                app_id=app_id,
                item_id=item["item_id"],
                check_date=str(check_date),
                shift_code=shift_code,
                performed_by=clean_by,
                status=status,
                comment=clean_comment,
                verified=verified,
                actions_taken=actions_taken,
                ticket_ref=clean_ticket or None,
            )
        except ValueError as ve:
            st.error(str(ve))
            st.stop()
        if status in ("Fail", "Warning"):
            open_escs = db.get_open_escalations(app_id)
            esc = next((e for e in open_escs if e["submission_id"] == submission_id), None)
            if esc:
                result = alerts.fire_alerts(
                    escalation_id=esc["escalation_id"],
                    app_name=app_name,
                    task=item["task"],
                    status=status,
                    performed_by=performed_by,
                    comment=comment,
                    shift_label=shift_label,
                    actions_taken=actions_taken,
                    ticket_ref=ticket_ref or None,
                )
                if result["teams"][0] or result["email"][0]:
                    st.warning(f"{status} logged — alert sent (Teams: {result['teams'][0]}, "
                               f"Email: {result['email'][0]})")
                else:
                    st.warning(f"{status} logged — alert channels not configured yet "
                               f"({result['teams'][1]} / {result['email'][1]})")
        st.rerun()
