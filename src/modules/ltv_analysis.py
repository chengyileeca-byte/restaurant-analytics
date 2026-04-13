"""
Module 4: Customer Lifetime Value (RFM)
Identify whales, loyalists, and drifters.
"""

import numpy as np
import pandas as pd


def compute_rfm(df: pd.DataFrame, reference_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Compute RFM + Tenure metrics per user.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe.
    reference_date : pd.Timestamp or None
        Anchor date for recency calculation (defaults to max date in data).

    Returns
    -------
    pd.DataFrame
        Columns: User_ID, recency_days, frequency, monetary, tenure_days.
    """
    known = df[df["User_ID"] != "Unknown_Guest"].copy()
    if reference_date is None:
        reference_date = df["Timestamp"].max()

    grouped = known.groupby("User_ID").agg(
        last_visit=("Timestamp", "max"),
        first_visit=("Timestamp", "min"),
        frequency=("Transaction_ID", "nunique"),
        monetary=("Price", "sum"),
    )
    grouped["recency_days"] = (reference_date - grouped["last_visit"]).dt.days
    grouped["tenure_days"] = (grouped["last_visit"] - grouped["first_visit"]).dt.days
    return grouped[["recency_days", "frequency", "monetary", "tenure_days"]].reset_index()


def segment_customers(rfm: pd.DataFrame) -> pd.DataFrame:
    """Assign RFM segments: VIP, Potential, New, At-Risk, Lost.

    Parameters
    ----------
    rfm : pd.DataFrame
        Output of ``compute_rfm``.

    Returns
    -------
    pd.DataFrame
        Same as input with added ``RFM_Segment`` column.
    """
    conditions = [
        (rfm["frequency"] >= 4) & (rfm["recency_days"] <= 60),
        (rfm["frequency"].isin([2, 3])) & (rfm["recency_days"] <= 60),
        (rfm["frequency"] == 1) & (rfm["recency_days"] <= 30),
        (rfm["frequency"] >= 2) & (rfm["recency_days"] > 60),
    ]
    choices = ["VIP", "Potential", "New", "At-Risk"]
    rfm = rfm.copy()
    rfm["RFM_Segment"] = np.select(conditions, choices, default="Lost")
    return rfm


def get_vip_preferences(df: pd.DataFrame, rfm_df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Return top purchased items by VIP customers.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed transaction dataframe.
    rfm_df : pd.DataFrame
        Output of ``segment_customers`` with ``RFM_Segment`` column.
    top_n : int
        Number of top items to return.

    Returns
    -------
    pd.DataFrame
        Columns: Item_Name, total_qty.
    """
    vip_ids = rfm_df.loc[rfm_df["RFM_Segment"] == "VIP", "User_ID"]
    vip_txns = df[df["User_ID"].isin(vip_ids)]
    item_qty = (
        vip_txns.groupby("Item_Name")["Qty"]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .reset_index()
    )
    item_qty.columns = ["Item_Name", "total_qty"]
    return item_qty
