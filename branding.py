"""
Shared branding — app name, tagline, and the sidebar logo. Call apply_logo()
right after st.set_page_config() on every page so the Cognizant / Fresenius
Medical Care lockup shows in the sidebar consistently, the same way it does
on CognIQ.
"""

import os
import base64
import streamlit as st

APP_NAME = "Pulse"
TAGLINE = "One heartbeat for every app"

_LOGO_PATH = os.path.join(os.path.dirname(__file__), "assets", "logo_lockup.png")
ICON_PATH = os.path.join(os.path.dirname(__file__), "assets", "pulse_icon.png")


def apply_logo():
    try:
        st.logo(_LOGO_PATH, icon_image=ICON_PATH)
    except Exception:
        # st.logo needs Streamlit 1.37+; older versions just skip the sidebar logo
        # rather than breaking the page.
        pass


@st.cache_data
def icon_base64():
    """Base64 of the Pulse icon, for inline <img> embedding in st.markdown
    (Streamlit markdown can't reference local file paths directly)."""
    with open(ICON_PATH, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")
