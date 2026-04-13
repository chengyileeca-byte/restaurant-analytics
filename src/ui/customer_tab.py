"""
Tab 2: Customer Radar
New vs Returning revenue pie chart + Churn list.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.modules.retention_analysis import get_retention_metrics, get_churn_list
from src.modules.ltv_analysis import compute_rfm, segment_customers, get_vip_preferences
from src.modules.churn_prediction import analyze_menu_impact


def _render_impact_section(df_subset: pd.DataFrame, churn_days: int) -> None:
    """Render Top 5 churn / retain charts for a filtered subset."""
    if df_subset.empty:
        st.info("No data for this category.")
        return

    impact = analyze_menu_impact(df_subset, churn_days=churn_days)
    if not impact.empty:
        popular = impact[impact["total_sold"] > 10]

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Top 5 Churn-Linked Items** (last order of churned customers)")
            top_churn = popular.sort_values("churn_rate", ascending=False).head(5)
            if not top_churn.empty:
                fig_churn = px.bar(
                    top_churn, x="churn_rate", y="Item_Name",
                    orientation="h",
                )
                fig_churn.update_layout(yaxis={"categoryorder": "total ascending"})
                st.plotly_chart(fig_churn, use_container_width=True)
            else:
                st.info("Not enough items with sales > 10 to analyze.")

        with col2:
            st.markdown("**Top 5 Retention-Linked Items** (first order of returning customers)")
            top_retain = popular.sort_values("retention_rate", ascending=False).head(5)
            if not top_retain.empty:
                fig_retain = px.bar(
                    top_retain, x="retention_rate", y="Item_Name",
                    orientation="h",
                )
                fig_retain.update_layout(yaxis={"categoryorder": "total ascending"})
                st.plotly_chart(fig_retain, use_container_width=True)
            else:
                st.info("Not enough items with sales > 10 to analyze.")

        st.caption("Churn-linked: items most often found in churned customers' last visit. Retention-linked: items most often in returning customers' first visit.")
    else:
        st.info("Not enough data for impact analysis in this category.")


def render_customer_tab(df: pd.DataFrame | None = None, churn_days: int = 30) -> None:
    """Render the Customer analysis tab.

    Sections:
    - New vs Returning customer revenue pie chart
    - Churned regulars list

    Parameters
    ----------
    df : pd.DataFrame or None
        Preprocessed dataframe.
    """
    if df is None or df.empty:
        st.info("Please upload CSV data first.")
        return

    # --- Section 1: New vs Returning Revenue Pie Chart ---
    st.subheader("New vs Returning Revenue")

    known = df[df["User_ID"] != "Unknown_Guest"]
    user_txn_counts = known.groupby("User_ID")["Transaction_ID"].nunique()
    returning_users = set(user_txn_counts[user_txn_counts > 1].index)

    known = known.copy()
    known["customer_type"] = known["User_ID"].apply(
        lambda uid: "Returning" if uid in returning_users else "New"
    )
    revenue_by_type = known.groupby("customer_type")["Price"].sum().reset_index()
    revenue_by_type.columns = ["Customer Type", "Revenue"]

    fig = px.pie(
        revenue_by_type,
        names="Customer Type",
        values="Revenue",
        hole=0.4,
    )
    st.plotly_chart(fig, use_container_width=True)

    metrics = get_retention_metrics(df)
    st.caption(
        f"Tracked members: {metrics['total_members']:,} | "
        f"Returning: {metrics['repeat_customers']:,} | "
        f"Repeat rate: {metrics['repeat_rate']:.1%}"
    )

    # --- Section 2: Churn List ---
    st.subheader("Churned Regulars")

    churned = get_churn_list(df, threshold_days=churn_days)
    if churned.empty:
        st.success("No churned regulars at this time!")
    else:
        st.warning(f"{len(churned)} regulars have not returned in over {churn_days} days.")
        st.dataframe(churned, use_container_width=True)

    # --- Section 3: RFM Segments ---
    st.subheader("RFM Segments")

    rfm = compute_rfm(df)
    if not rfm.empty:
        segmented = segment_customers(rfm)
        seg_counts = segmented["RFM_Segment"].value_counts().reset_index()
        seg_counts.columns = ["Segment", "Count"]

        fig_seg = px.bar(seg_counts, x="Segment", y="Count")
        st.plotly_chart(fig_seg, use_container_width=True)

        vip = segmented[segmented["RFM_Segment"] == "VIP"].sort_values(
            ["frequency", "monetary"], ascending=[False, False]
        )
        if not vip.empty:
            st.markdown("**VIP Customers**")
            st.dataframe(vip, use_container_width=True)

            prefs = get_vip_preferences(df, segmented)
            if not prefs.empty:
                st.markdown("**VIP Favorite Items**")
                fig_prefs = px.bar(
                    prefs, x="total_qty", y="Item_Name",
                    orientation="h",
                )
                fig_prefs.update_layout(yaxis={"categoryorder": "total ascending"})
                st.plotly_chart(fig_prefs, use_container_width=True)
                st.caption("These are your most loyal customers' preferences — maintain consistent quality for these items.")
        else:
            st.info("No VIP customers at this time.")
    else:
        st.info("Cannot compute RFM — ensure the data contains trackable members.")

    # --- Section 4: Menu Impact (Main / Side tabs) ---
    st.subheader("Menu Impact")
    tab_main, tab_side = st.tabs(["Main Impact", "Side Impact"])

    with tab_main:
        _render_impact_section(df[df["Dish_Type"] == "Main"], churn_days)

    with tab_side:
        _render_impact_section(df[df["Dish_Type"] == "Side"], churn_days)
