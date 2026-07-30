"""
Checklist editing — lets the admin change what's actually checked, via
Excel, the same pattern as the roster. Expected columns: 'Task' and
'Activity' are required; 'Sl No' and 'Navigation' are optional.
"""

import pandas as pd

import db


def _find_col(df, target):
    for col in df.columns:
        if str(col).strip().lower() == target.lower():
            return col
    return None


def checklist_to_df(app_id):
    """Current active checklist as a DataFrame, for display or as a download template."""
    items = db.get_checklist(app_id)
    if not items:
        return pd.DataFrame(columns=["Sl No", "Task", "Activity", "Navigation"])
    return pd.DataFrame([
        {
            "Sl No": it["sl_no"],
            "Task": it["task"],
            "Activity": it["activity"],
            "Navigation": it["navigation"] or "",
        }
        for it in items
    ])


def replace_checklist_from_file(app_id, uploaded_file):
    """Validates an admin-uploaded Excel file and swaps it in as the new
    active checklist for app_id. Raises ValueError with a readable message
    on bad input."""
    df = pd.read_excel(uploaded_file)

    task_col = _find_col(df, "task")
    activity_col = _find_col(df, "activity")
    if task_col is None or activity_col is None:
        raise ValueError("The uploaded file needs columns named 'Task' and 'Activity'.")

    sl_no_col = _find_col(df, "sl no") or _find_col(df, "sl_no")
    nav_col = _find_col(df, "navigation")

    items = []
    for idx, r in df.iterrows():
        task = str(r[task_col]).strip() if pd.notna(r[task_col]) else ""
        activity = str(r[activity_col]).strip() if pd.notna(r[activity_col]) else ""

        if not task and not activity:
            continue
        if not task or len(task) > 200:
            raise ValueError(f"Row {idx+2}: Task must be a non-empty string under 200 characters.")
        if not activity or len(activity) > 500:
            raise ValueError(f"Row {idx+2}: Activity must be a non-empty string under 500 characters.")

        sl_no = None
        if sl_no_col is not None and pd.notna(r[sl_no_col]):
            try:
                sl_no = int(r[sl_no_col])
            except (ValueError, TypeError):
                raise ValueError(f"Row {idx+2}: Sl No must be a valid integer.")

        navigation = ""
        if nav_col is not None and pd.notna(r[nav_col]):
            navigation = str(r[nav_col]).strip()
            if len(navigation) > 500:
                raise ValueError(f"Row {idx+2}: Navigation details must be under 500 characters.")

        items.append({"sl_no": sl_no, "task": task, "activity": activity, "navigation": navigation})

    if not items:
        raise ValueError("No valid rows found — each row needs at least a Task and an Activity.")

    db.replace_checklist(app_id, items)
    return len(items)

