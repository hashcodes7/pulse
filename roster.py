"""
L1.5 roster — loaded from an Excel file the admin maintains, instead of
free-text entry on the submission form. Expected format: a column named
'Name' (case-insensitive), one name per row. An optional 'Shift' column
(Morning/Afternoon/Night) drives the Shift roster page — if it's absent,
that page just shows names as unassigned. Extra columns are ignored so
the admin can keep notes alongside it.
"""

import os
import pandas as pd

import config
import validators


def _find_col(df, target):

    for col in df.columns:
        if str(col).strip().lower() == target.lower():
            return col
    return None


def _ensure_default_roster():
    """Seeds a starter roster.xlsx if none exists yet, so the app never breaks
    on a missing file — the admin can overwrite it any time."""
    if os.path.exists(config.ROSTER_XLSX_PATH):
        return
    default_rows = [
        {"Name": "Padma", "Shift": "Morning"},
        {"Name": "Sneha", "Shift": "Afternoon"},
        {"Name": "Sivakumar", "Shift": "Night"},
    ]
    df = pd.DataFrame(default_rows)
    df.to_excel(config.ROSTER_XLSX_PATH, index=False)


def load_roster():
    """Returns a sorted list of names from the roster Excel file."""
    _ensure_default_roster()
    try:
        df = pd.read_excel(config.ROSTER_XLSX_PATH)
    except Exception:
        return []

    name_col = _find_col(df, "name")
    if name_col is None:
        return []

    names = df[name_col].dropna().astype(str).str.strip()
    names = [n for n in names if n]
    return sorted(set(names), key=str.lower)


def load_roster_with_shifts():
    """Returns a list of {name, shift} dicts. 'shift' is '' if the roster
    file has no Shift column or the cell is blank for that row."""
    _ensure_default_roster()
    try:
        df = pd.read_excel(config.ROSTER_XLSX_PATH)
    except Exception:
        return []

    name_col = _find_col(df, "name")
    if name_col is None:
        return []
    shift_col = _find_col(df, "shift")

    rows = []
    for _, r in df.iterrows():
        name = str(r[name_col]).strip() if pd.notna(r[name_col]) else ""
        if not name:
            continue
        shift = ""
        if shift_col is not None and pd.notna(r[shift_col]):
            shift = str(r[shift_col]).strip()
        rows.append({"name": name, "shift": shift})
    return rows


def save_roster_file(uploaded_file):
    """Validates and writes an admin-uploaded Excel file to the roster path.
    Raises ValueError with a readable message if the file doesn't have a
    'Name' column or contains invalid name entries.
    """
    df = pd.read_excel(uploaded_file)
    name_col = _find_col(df, "name")
    if name_col is None:
        raise ValueError("The uploaded file needs a column named 'Name'.")

    valid_count = 0
    for idx, r in df.iterrows():
        raw_name = str(r[name_col]).strip() if pd.notna(r[name_col]) else ""
        if not raw_name:
            continue
        try:
            validators.validate_person_name(raw_name)
            valid_count += 1
        except ValueError as ve:
            raise ValueError(f"Row {idx+2}: {ve}")

    if valid_count == 0:
        raise ValueError("No valid names found in the 'Name' column.")

    df.to_excel(config.ROSTER_XLSX_PATH, index=False)
    return valid_count

