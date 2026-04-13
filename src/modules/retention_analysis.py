"""
Customer Retention Analysis
Repeat-rate metrics and churn detection.
"""

import pandas as pd


def get_retention_metrics(df: pd.DataFrame) -> dict:
    """Compute repeat-customer metrics.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with User_ID and Transaction_ID.

    Returns
    -------
    dict
        Keys: total_members, repeat_customers, repeat_rate.
    """
    known = df[df["User_ID"] != "Unknown_Guest"]
    user_txn_counts = known.groupby("User_ID")["Transaction_ID"].nunique()

    total_members = len(user_txn_counts)
    repeat_customers = int((user_txn_counts > 1).sum())
    repeat_rate = repeat_customers / total_members if total_members else 0.0

    return {
        "total_members": total_members,
        "repeat_customers": repeat_customers,
        "repeat_rate": repeat_rate,
    }


def get_churn_list(df: pd.DataFrame, threshold_days: int = 90) -> pd.DataFrame:
    """Identify former regulars who have not visited recently.

    A "former regular" is a user with >= 2 distinct transactions.
    Recency is measured from the dataset's maximum date, not today.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with User_ID, Transaction_ID, Timestamp.
    threshold_days : int
        Number of days since last visit to consider a user churned.

    Returns
    -------
    pd.DataFrame
        Columns: User_ID, visit_count, last_visit, days_since_last_visit.
        Sorted by days_since_last_visit descending.
    """
    known = df[df["User_ID"] != "Unknown_Guest"]
    max_date = known["Timestamp"].max()

    user_stats = known.groupby("User_ID").agg(
        visit_count=("Transaction_ID", "nunique"),
        last_visit=("Timestamp", "max"),
    ).reset_index()

    # Keep only former regulars (>= 2 visits)
    regulars = user_stats[user_stats["visit_count"] >= 2].copy()
    regulars["days_since_last_visit"] = (max_date - regulars["last_visit"]).dt.days

    churned = regulars[regulars["days_since_last_visit"] > threshold_days].copy()
    churned = churned.sort_values("days_since_last_visit", ascending=False).reset_index(drop=True)

    return churned[["User_ID", "visit_count", "last_visit", "days_since_last_visit"]]
