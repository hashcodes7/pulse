import streamlit as st

import config
import db
import auth
import branding

st.set_page_config(page_title=branding.APP_NAME, page_icon=branding.ICON_PATH, layout="wide")
branding.apply_logo()

db.init_db()
db.seed_reference_data()
auth.ensure_bootstrap_admin()

st.markdown("<div style='padding-top:1rem'></div>", unsafe_allow_html=True)

_, mid, _ = st.columns([1, 2, 1])
with mid:
    st.image(str(branding._LOGO_PATH), use_container_width=True)
    st.markdown(
        f"<div style='display:flex; align-items:center; justify-content:center; gap:0.6rem; margin-top:1.25rem;'>"
        f"<img src='data:image/png;base64,{branding.icon_base64()}' style='height:48px;'>"
        f"<h1 style='margin:0;'>{branding.APP_NAME}</h1>"
        f"</div>"
        f"<p style='text-align:center; font-size:1.1rem; color:gray; margin-top:0.25rem;'>{branding.TAGLINE}</p>"
        f"<p style='text-align:center; color:gray;'>Care Enablement application monitoring — one shared, "
        f"cadence-aware log across every app and shift</p>",
        unsafe_allow_html=True,
    )

st.divider()

user = st.session_state.get("auth_user")
if user:
    st.info(f"Logged in as **{user['display_name']}** ({user['role']}). "
            f"Log out from the sidebar on any page that needs an account.")
else:
    st.info("Not logged in. Shift roster, Dashboard, Escalations, and Weekly export don't need an "
             "account. Submit check and any Admin page will ask you to log in or sign up.")

st.markdown(
    """
Use the pages in the left sidebar:

- **Submit check** *(account required)* — log each monitoring item for the current cadence slot
- **Shift roster** *(open)* — quick view of who's covering each shift right now
- **Dashboard** *(open)* — health overview, completion status, and trends
- **Escalations** *(open)* — open Warning/Fail items and their alert status
- **Weekly export** *(open)* — generate a WSR-ready summary for a date range
- **Admin: roster** *(admin account)* — upload/replace the L1.5 roster Excel
- **Admin: checklist** *(admin account)* — add, remove, or reorder monitoring checks
- **Admin: apps** *(admin account)* — onboard a new app and its cadence, right from the UI
- **Admin: users** *(admin account)* — grant or revoke admin access
"""
)

apps = db.get_apps()
open_escalations = db.get_open_escalations()

col1, col2, col3 = st.columns(3)
col1.metric("Apps onboarded", len(apps))
col2.metric("Open escalations", len(open_escalations))
col3.metric("Registered users", db.count_users())
