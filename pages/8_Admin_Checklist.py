from io import BytesIO

import streamlit as st

import db
import checklist_io
import auth_gate
import branding

st.set_page_config(page_title=f"{branding.APP_NAME} — Admin: checklist", page_icon="\U0001F4CB", layout="wide")
branding.apply_logo()

user = auth_gate.require_login(min_role="admin")

st.title("Admin: monitoring checklist")
st.caption(
    "This drives what appears on the Submit check page. Add, remove, reorder, or "
    "reword checks here — no code change needed. Past submissions aren't affected."
)

apps = db.get_apps()
app_lookup = {a["name"]: a["app_id"] for a in apps}
app_name = st.selectbox("Application", list(app_lookup.keys()))
app_id = app_lookup[app_name]

st.subheader("Current checklist")
current_df = checklist_io.checklist_to_df(app_id)
st.dataframe(current_df, use_container_width=True, hide_index=True)

st.divider()
st.subheader("Replace checklist")
st.write(
    "Excel file (.xlsx) with columns **Task** and **Activity** (required), plus optional "
    "**Sl No** and **Navigation**. Row order in the file becomes the order checks are asked "
    "in on the Submit check page. This replaces the entire current checklist for this app — "
    "older submissions keep pointing at the check they were logged against, so history isn't lost."
)

template_buffer = BytesIO()
current_df.to_excel(template_buffer, index=False)
template_buffer.seek(0)
st.download_button(
    "Download current checklist as template",
    data=template_buffer,
    file_name=f"{app_name}_checklist_template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

uploaded = st.file_uploader("Upload new checklist", type=["xlsx"], key="checklist_upload")
if uploaded is not None:
    try:
        count = checklist_io.replace_checklist_from_file(app_id, uploaded)
        st.success(f"Checklist updated — {count} check(s) loaded. Refresh Submit check to see it.")
    except ValueError as e:
        st.error(str(e))
