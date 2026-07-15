from io import BytesIO

import pandas as pd
import streamlit as st

import roster
import auth_gate
import branding

st.set_page_config(page_title=f"{branding.APP_NAME} — Admin: roster", page_icon="\U0001F465", layout="wide")
branding.apply_logo()

user = auth_gate.require_login(min_role="admin")

st.title("Admin: L1.5 roster")
st.caption(
    "This file drives both the 'Performed by' dropdown on Submit check and the "
    "Shift roster page. Replace it here whenever staffing changes — no restart needed."
)

current_rows = roster.load_roster_with_shifts()
st.subheader("Current roster")
if current_rows:
    df_current = pd.DataFrame(current_rows).rename(columns={"name": "Name", "shift": "Shift"})
    df_current["Shift"] = df_current["Shift"].replace("", "Unassigned")
    st.dataframe(df_current, use_container_width=True, hide_index=True)
else:
    st.warning("No roster file found or it has no valid names yet.")

st.divider()
st.subheader("Upload a new roster")
st.write(
    "Excel file (.xlsx) with a column named **Name**, one person per row. "
    "An optional **Shift** column (Morning / Afternoon / Night) feeds the Shift roster page — "
    "leave it out or blank for anyone not on a fixed shift. This replaces the current list."
)

template_buffer = BytesIO()
pd.DataFrame({
    "Name": ["Padma", "Sneha", "Sivakumar"],
    "Shift": ["Morning", "Afternoon", "Night"],
}).to_excel(template_buffer, index=False)
template_buffer.seek(0)
st.download_button(
    "Download template",
    data=template_buffer,
    file_name="roster_template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

uploaded = st.file_uploader("Upload roster.xlsx", type=["xlsx"])
if uploaded is not None:
    try:
        count = roster.save_roster_file(uploaded)
        st.success(f"Roster updated — {count} name(s) loaded. Refresh Submit check or Shift roster to see it.")
    except ValueError as e:
        st.error(str(e))
