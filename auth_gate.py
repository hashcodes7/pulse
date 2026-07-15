"""
Page gating for Submit check and Admin: * pages. Shift roster, Dashboard,
Escalations, and Weekly export deliberately don't import this — they stay
open and read-only for anyone, per how this was scoped.
"""

import streamlit as st

import auth


def _login_signup_form():
    st.title("Log in")
    st.caption("Submitting checks and admin pages need an account. Everything else in this app is open.")

    tab_login, tab_signup = st.tabs(["Log in", "Sign up"])

    with tab_login:
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Log in", type="primary"):
            user = auth.verify_login(username, password)
            if user:
                st.session_state["auth_user"] = user
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    with tab_signup:
        st.write("Creates a submitter account, you'll be able to log checks right away. "
                 "Admin access is granted separately on the Admin: users page.")
        new_username = st.text_input("Choose a username", key="signup_username")
        display_name = st.text_input("Display name", key="signup_display_name")
        new_password = st.text_input("Choose a password", type="password", key="signup_password")
        confirm_password = st.text_input("Confirm password", type="password", key="signup_confirm")
        if st.button("Create account"):
            if new_password != confirm_password:
                st.error("Passwords don't match.")
            else:
                try:
                    auth.create_account(new_username, new_password, display_name=display_name)
                    st.success("Account created, switch to the Log in tab to sign in.")
                except ValueError as e:
                    st.error(str(e))


def require_login(min_role=None):
    """Call at the top of a page that needs an account. Returns the logged-in
    user dict on success; otherwise renders the login form and stops the page.
    min_role='admin' additionally blocks submitter accounts."""
    user = st.session_state.get("auth_user")
    if not user:
        _login_signup_form()
        st.stop()

    if min_role == "admin" and user["role"] != "admin":
        st.error("This page needs an admin account. You're logged in as a submitter.")
        st.stop()

    with st.sidebar:
        st.caption(f"Logged in as {user['display_name']} ({user['role']})")
        if st.button("Log out"):
            del st.session_state["auth_user"]
            st.rerun()

    return user
