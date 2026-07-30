import streamlit as st

import db
import branding
import validators

st.set_page_config(page_title=f"{branding.APP_NAME} — Escalations", page_icon="⚠️", layout="wide")
branding.apply_logo()

st.title("Open escalations")
st.caption("Every Warning/Fail submission lands here until acknowledged, regardless of alert delivery.")

apps = db.get_apps()
app_lookup = {a["name"]: a["app_id"] for a in apps}
app_name = st.selectbox("Application", ["All"] + list(app_lookup.keys()))
app_id = None if app_name == "All" else app_lookup[app_name]

escalations = db.get_open_escalations(app_id)

if not escalations:
    st.success("No open escalations.")
else:
    for esc in escalations:
        with st.container(border=True):
            cols = st.columns([3, 2, 2, 2, 3])
            cols[0].markdown(f"**{esc['task']}**  \n{esc['check_date']} · {esc['shift_code'] or '-'}")
            cols[1].markdown(f"Status: **{esc['status']}**")
            cols[2].markdown(f"By: {esc['performed_by']}")
            cols[3].markdown(
                f"Teams: {'sent' if esc['teams_sent'] else 'not sent'}  \n"
                f"Email: {'sent' if esc['email_sent'] else 'not sent'}"
            )
            if esc["comment"]:
                st.caption(f"Comment: {esc['comment']}")
            if esc.get("actions_taken"):
                st.caption(f"Actions taken: {esc['actions_taken']}")
            if esc.get("ticket_ref"):
                st.caption(f"Ticket: {esc['ticket_ref']}")
            ack_by = cols[4].text_input("Acknowledged by", key=f"ack_{esc['escalation_id']}")
            if cols[4].button("Acknowledge", key=f"btn_{esc['escalation_id']}", disabled=not ack_by):
                try:
                    clean_ack = validators.validate_person_name(ack_by)
                    db.acknowledge_escalation(esc["escalation_id"], clean_ack)
                    st.rerun()
                except ValueError as ve:
                    cols[4].error(str(ve))

