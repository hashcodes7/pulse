import pandas as pd
import streamlit as st

import config
import roster
import branding

st.set_page_config(page_title=f"{branding.APP_NAME} — Shift roster", page_icon="\U0001F4C5", layout="wide")
branding.apply_logo()

st.title("Shift roster")
st.caption("Who's covering each shift — pulled from the same roster file used on the Submit check page.")

rows = roster.load_roster_with_shifts()

if not rows:
    st.warning("No roster file found yet. Ask the admin to upload one on the Admin: roster page.")
    st.stop()

cols = st.columns(len(config.SHIFTS))
for col, shift in zip(cols, config.SHIFTS):
    people = [r["name"] for r in rows if r["shift"].strip().lower() == shift["code"]]
    with col:
        st.subheader(shift["label"])
        if people:
            for p in people:
                st.markdown(f"- {p}")
        else:
            st.caption("Unassigned")

st.divider()
st.subheader("Full roster")
df = pd.DataFrame(rows).rename(columns={"name": "Name", "shift": "Shift"})
df["Shift"] = df["Shift"].replace("", "Unassigned")
st.dataframe(df, use_container_width=True, hide_index=True)

st.caption("To change an assignment, update roster.xlsx on the Admin: roster page — this view refreshes immediately.")
