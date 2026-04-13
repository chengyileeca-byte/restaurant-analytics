"""
Tab 3: Operations
Day-part heatmap and time-based analysis.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.modules.new_vs_returning import get_weekly_trends
from src.modules.daypart_migration import analyze_busy_times


def render_ops_tab(df: pd.DataFrame | None = None) -> None:
    """Render the Operations analysis tab.

    Sections:
    - Business Trends: stacked bar + line chart
    - Busy Times: hour×weekday heatmap

    Parameters
    ----------
    df : pd.DataFrame or None
        Preprocessed dataframe.
    """
    # --- Section 1: Business Trends ---
    st.subheader("Business Trends")
    if df is not None and not df.empty:
        trends = get_weekly_trends(df)
        if not trends.empty:
            fig_bar = px.bar(
                trends,
                x="week_start",
                y=["new_users", "returning_users"],
                barmode="stack",
                labels={"value": "Count", "week_start": "Week", "variable": "Category"},
            )
            st.plotly_chart(fig_bar, use_container_width=True)

            fig_line = px.line(
                trends,
                x="week_start",
                y="total_revenue",
                labels={"total_revenue": "Revenue", "week_start": "Week"},
            )
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.info("Cannot compute trends — ensure the data contains trackable members.")
    else:
        st.info("Please upload CSV data first.")

    # --- Section 2: Busy Times ---
    st.subheader("Busy Times")
    if df is not None and not df.empty:
        heatmap_df = analyze_busy_times(df)
        if not heatmap_df.empty:
            fig_heat = px.imshow(
                heatmap_df,
                labels=dict(x="Day", y="Hour", color="Orders"),
                aspect="auto",
                color_continuous_scale="YlOrRd",
            )
            st.plotly_chart(fig_heat, use_container_width=True)
        else:
            st.info("Not enough data to generate heatmap.")
    else:
        st.info("Please upload CSV data first.")
