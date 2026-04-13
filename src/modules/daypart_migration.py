"""
Module 9: Day-Part Migration
Do lunch customers ever come back for dinner?
"""

import pandas as pd
import numpy as np


def assign_daypart(df: pd.DataFrame) -> pd.DataFrame:
    """Tag each transaction with a day-part label.

    Day-parts:
    - Lunch: 11:00–14:00
    - Dinner: 17:00–21:00
    - Other: everything else

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with Timestamp.

    Returns
    -------
    pd.DataFrame
        Same dataframe with added ``daypart`` column.
    """
    hour = df["Timestamp"].dt.hour
    conditions = [
        (hour >= 11) & (hour < 14),
        (hour >= 17) & (hour < 21),
    ]
    choices = ["Lunch", "Dinner"]
    daypart = np.select(conditions, choices, default="Other")
    return df.assign(daypart=daypart)


def analyze_busy_times(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot table: rows=Hour(0-23), cols=Weekday(Mon-Sun), values=transaction count.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with Timestamp and Transaction_ID.

    Returns
    -------
    pd.DataFrame
        Pivot with hour index, weekday columns, transaction counts as values.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    temp = df.copy()
    temp["hour"] = temp["Timestamp"].dt.hour
    temp["weekday"] = temp["Timestamp"].dt.day_name()

    counts = temp.groupby(["hour", "weekday"])["Transaction_ID"].nunique().reset_index()
    counts.columns = ["hour", "weekday", "count"]

    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    pivot = counts.pivot(index="hour", columns="weekday", values="count")
    pivot = pivot.reindex(columns=day_order).fillna(0).astype(int)
    pivot = pivot.reindex(range(24)).fillna(0).astype(int)

    return pivot
