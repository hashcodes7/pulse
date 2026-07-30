import pandas as pd
import streamlit as st

import db
import auth
import auth_gate
import branding
import validators

st.set_page_config(page_title=f"{branding.APP_NAME} — Admin: users", page_icon="🔑", layout="wide")
branding.apply_logo()

user = auth_gate.require_login(min_role="admin")

st.title("Admin: users")
st.caption("Grant or revoke admin access. New sign-ups start as submitters until promoted here.")

users = db.list_users()
if not users:
    st.info("No users yet.")
else:
    for u in users:
        with st.container(border=True):
            cols = st.columns([3, 2, 2, 2])
            cols[0].markdown(f"**{u['display_name']}**  \n`{u['username']}`")
            cols[1].markdown(f"Role: **{u['role']}**")
            cols[2].markdown("Active" if u["active"] else "Deactivated")

            is_self = u["username"] == user["username"]
            new_role = "submitter" if u["role"] == "admin" else "admin"
            role_btn_label = f"Make {new_role}"
            if cols[3].button(role_btn_label, key=f"role_{u['username']}", disabled=is_self):
                db.set_user_role(u["username"], new_role)
                st.rerun()
            if cols[3].button(
                ("Deactivate" if u["active"] else "Reactivate"),
                key=f"active_{u['username']}", disabled=is_self,
            ):
                db.set_user_active(u["username"], not u["active"])
                st.rerun()
            if is_self:
                cols[3].caption("(this is you)")

st.divider()
st.subheader("Create an account directly")
st.caption("Same effect as someone signing up themselves — use this if you'd rather set up an "
           "account for someone than have them self-register.")
with st.form("admin_create_user"):
    new_username = st.text_input("Username", help="3-30 chars, letters/numbers/underscores only.")
    new_display = st.text_input("Display name", help="Full name, 2-50 chars.")
    new_password = st.text_input("Password", type="password", help="At least 8 characters.")
    new_role = st.selectbox("Role", ["submitter", "admin"])
    if st.form_submit_button("Create account"):
        try:
            clean_u = validators.validate_username(new_username)
            clean_d = validators.validate_display_name(new_display)
            clean_p = validators.validate_password(new_password)
            auth.create_account(clean_u, clean_p, display_name=clean_d, role=new_role)
            st.success(f"Account '{clean_u}' created.")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

