"""
Module 6: New vs Returning Ratio
Diagnose whether a revenue drop is a traffic problem or a product problem.
"""

import pandas as pd


def get_weekly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Weekly aggregation: total revenue, new user count, returning user count.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with User_ID, Timestamp, and Revenue columns.

    Returns
    -------
    pd.DataFrame
        Columns: week_start, total_revenue, new_users, returning_users.
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=["week_start", "total_revenue", "new_users", "returning_users"])

    # Filter out unknown guests
    known = df[df["User_ID"] != "Unknown_Guest"].copy()
    if known.empty:
        return pd.DataFrame(columns=["week_start", "total_revenue", "new_users", "returning_users"])

    known["week_start"] = known["Timestamp"].dt.to_period("W").apply(lambda p: p.start_time)

    # Weekly revenue from ALL rows (including guests)
    rev = df.copy()
    rev["week_start"] = rev["Timestamp"].dt.to_period("W").apply(lambda p: p.start_time)
    weekly_revenue = rev.groupby("week_start")["Revenue"].sum().reset_index()
    weekly_revenue.columns = ["week_start", "total_revenue"]

    # Classify new vs returning per week
    weeks = sorted(known["week_start"].unique())
    seen_users: set = set()
    records = []

    for week in weeks:
        week_data = known[known["week_start"] == week]
        week_users = set(week_data["User_ID"].unique())

        new_users = week_users - seen_users
        returning_users = week_users & seen_users

        records.append({
            "week_start": week,
            "new_users": len(new_users),
            "returning_users": len(returning_users),
        })

        seen_users |= week_users

    user_df = pd.DataFrame(records)

    # Merge revenue with user counts
    result = weekly_revenue.merge(user_df, on="week_start", how="outer").fillna(0)
    result = result.sort_values("week_start").reset_index(drop=True)
    result["new_users"] = result["new_users"].astype(int)
    result["returning_users"] = result["returning_users"].astype(int)

    return result
