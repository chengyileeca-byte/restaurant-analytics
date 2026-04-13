"""
Module 5: Churn Early Warning
Alert before regulars vanish, using personal visit cycle statistics.
"""

import pandas as pd


def compute_personal_cycle(df: pd.DataFrame, min_visits: int = 3) -> pd.DataFrame:
    """Calculate each regular's average revisit interval and std deviation.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe.
    min_visits : int
        Minimum visits to compute a meaningful cycle.

    Returns
    -------
    pd.DataFrame
        Columns: User_ID, avg_cycle_days, std_cycle_days, last_visit.
    """
    # TODO: implement
    return pd.DataFrame(
        columns=["User_ID", "avg_cycle_days", "std_cycle_days", "last_visit"]
    )


def flag_at_risk(
    cycles: pd.DataFrame, reference_date: pd.Timestamp | None = None, sigma: float = 2.0
) -> pd.DataFrame:
    """Flag users whose inactivity exceeds avg_cycle + sigma * std_cycle.

    Parameters
    ----------
    cycles : pd.DataFrame
        Output of ``compute_personal_cycle``.
    reference_date : pd.Timestamp or None
        Anchor date (defaults to today).
    sigma : float
        Number of standard deviations for the threshold (default 2.0).

    Returns
    -------
    pd.DataFrame
        At-risk users with columns: User_ID, days_since_last,
        threshold_days, overdue_days.
    """
    # TODO: implement
    return pd.DataFrame(
        columns=["User_ID", "days_since_last", "threshold_days", "overdue_days"]
    )


def analyze_menu_impact(df: pd.DataFrame, churn_days: int = 30) -> pd.DataFrame:
    """Identify items correlated with churn (churn drivers) and retention (retention anchors).

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe.
    churn_days : int
        Days threshold for churn classification.

    Returns
    -------
    pd.DataFrame
        Columns: Item_Name, total_sold, churn_last_count, churn_rate,
        retain_first_count, retention_rate.
    """
    known = df[(df["User_ID"] != "Unknown_Guest") & (df["Dish_Type"].isin(["Main", "Side"]))].copy()
    max_date = df["Timestamp"].max()

    user_stats = known.groupby("User_ID").agg(
        visit_count=("Transaction_ID", "nunique"),
        last_visit=("Timestamp", "max"),
    )
    user_stats["days_since"] = (max_date - user_stats["last_visit"]).dt.days
    repeat = user_stats[user_stats["visit_count"] >= 2]
    churned_users = set(repeat[repeat["days_since"] > churn_days].index)
    retained_users = set(repeat[repeat["days_since"] <= churn_days].index)

    # Churn rate: items in churned users' last transaction
    churned_rows = known[known["User_ID"].isin(churned_users)]
    last_txn_ts = churned_rows.groupby("User_ID")["Timestamp"].transform("max")
    churn_last_items = churned_rows[churned_rows["Timestamp"] == last_txn_ts]
    churn_counts = churn_last_items.groupby("Item_Name").size().reset_index(name="churn_last_count")

    # Retention rate: items in retained users' first transaction
    retained_rows = known[known["User_ID"].isin(retained_users)]
    first_txn_ts = retained_rows.groupby("User_ID")["Timestamp"].transform("min")
    retain_first_items = retained_rows[retained_rows["Timestamp"] == first_txn_ts]
    retain_counts = retain_first_items.groupby("Item_Name").size().reset_index(name="retain_first_count")

    # Total sales per item
    total_sold = known.groupby("Item_Name").size().reset_index(name="total_sold")

    result = total_sold.merge(churn_counts, on="Item_Name", how="left") \
                       .merge(retain_counts, on="Item_Name", how="left")
    result = result.fillna(0)
    result["churn_rate"] = (result["churn_last_count"] / result["total_sold"]).fillna(0)
    result["retention_rate"] = (result["retain_first_count"] / result["total_sold"]).fillna(0)
    return result
