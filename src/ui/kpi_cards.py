"""
KPI Cards — top-level metrics displayed at the top of the dashboard.
"""

import streamlit as st
import pandas as pd


def render_kpi_cards(df: pd.DataFrame | None = None) -> None:
    """Render three KPI metric cards: Total Revenue, Total Orders, AOV.

    Includes month-over-month delta comparing the last two months in the data.

    Parameters
    ----------
    df : pd.DataFrame or None
        Preprocessed dataframe. Shows placeholder values when None.
    """
    col1, col2, col3 = st.columns(3)

    if df is None or df.empty:
        col1.metric("Total Revenue", "$—")
        col2.metric("Total Orders", "—")
        col3.metric("Avg Order Value (AOV)", "$—")
        st.caption("Upload CSV sales data to update KPIs automatically.")
        return

    total_revenue = df["Price"].sum()
    total_orders = df["Transaction_ID"].nunique()
    aov = total_revenue / total_orders if total_orders else 0

    # Month-over-month deltas
    rev_delta = None
    orders_delta = None
    aov_delta = None

    if "Timestamp" in df.columns:
        monthly = df.copy()
        monthly["_month"] = monthly["Timestamp"].dt.to_period("M")
        months_sorted = sorted(monthly["_month"].dropna().unique())

        if len(months_sorted) >= 2:
            curr_month = months_sorted[-1]
            prev_month = months_sorted[-2]
            curr = monthly[monthly["_month"] == curr_month]
            prev = monthly[monthly["_month"] == prev_month]

            curr_rev = curr["Price"].sum()
            prev_rev = prev["Price"].sum()
            rev_delta = f"{curr_rev - prev_rev:+,.0f}"

            curr_orders = curr["Transaction_ID"].nunique()
            prev_orders = prev["Transaction_ID"].nunique()
            orders_delta = f"{curr_orders - prev_orders:+,}"

            curr_aov = curr_rev / curr_orders if curr_orders else 0
            prev_aov = prev_rev / prev_orders if prev_orders else 0
            aov_delta = f"{curr_aov - prev_aov:+,.1f}"

    col1.metric("Total Revenue", f"${total_revenue:,.0f}", delta=rev_delta)
    col2.metric("Total Orders", f"{total_orders:,}", delta=orders_delta)
    col3.metric("Avg Order Value (AOV)", f"${aov:,.1f}", delta=aov_delta)
