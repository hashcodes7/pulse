from datetime import timedelta
from io import BytesIO

import pandas as pd
import streamlit as st

import db
import shift_utils as su
import branding

st.set_page_config(page_title=f"{branding.APP_NAME} — Weekly export", page_icon="\U0001F4C4", layout="wide")
branding.apply_logo()

st.title("Weekly / date-range export")
st.caption("Generates a WSR-ready summary straight from logged checks — no manual compilation.")

apps = db.get_apps()
app_lookup = {a["name"]: a["app_id"] for a in apps}
app_name = st.selectbox("Application", list(app_lookup.keys()))
app_id = app_lookup[app_name]

today = su.today_ist()
default_start = today - timedelta(days=6)
date_range = st.date_input("Date range", value=(default_start, today))
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = default_start, today

rows = db.get_submissions_range(app_id, str(start_date), str(end_date))
df = pd.DataFrame(rows)

if df.empty:
    st.info("No submissions in this date range yet.")
else:
    summary = (
        df.groupby(["check_date", "shift_code"])["status"]
        .value_counts()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ["Pass", "Warning", "Fail"]:
        if col not in summary.columns:
            summary[col] = 0
    summary["Total checks"] = summary[["Pass", "Warning", "Fail"]].sum(axis=1)
    summary["Completion"] = (summary["Total checks"] / len(db.get_checklist(app_id))).round(2)

    st.subheader("Shift-level summary")
    st.dataframe(summary, use_container_width=True, hide_index=True)

    st.subheader("Full detail")
    detail_cols = ["check_date", "shift_code", "task", "status", "performed_by", "comment",
                   "actions_taken", "ticket_ref", "verified"]
    st.dataframe(df[detail_cols], use_container_width=True, hide_index=True)

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Shift summary", index=False)
        df[detail_cols].to_excel(writer, sheet_name="Detail", index=False)
    buffer.seek(0)

    st.download_button(
        "Download as Excel",
        data=buffer,
        file_name=f"{app_name}_monitoring_{start_date}_{end_date}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
