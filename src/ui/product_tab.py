"""
Tab 1: Product Battlefield
Menu 4-quadrant chart + entry-product retention ranking.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.modules.combo_mining import get_top_combos
from src.modules.menu_engineering import compute_menu_metrics, classify_quadrant


def render_product_tab(df: pd.DataFrame | None = None) -> None:
    """Render the Product analysis tab.

    Sections:
    - Menu Engineering 4-quadrant scatter chart
    - Entry-product retention ranking

    Parameters
    ----------
    df : pd.DataFrame or None
        Preprocessed dataframe.
    """
    # --- Section 1a: Main dish analysis ---
    st.subheader("🍜 Noodles & Mains")
    if df is not None and not df.empty:
        df_main = df[df["Dish_Type"] == "Main"]
        if not df_main.empty:
            metrics_main = compute_menu_metrics(df_main, dish_type="Main")
            quad_main = classify_quadrant(metrics_main)
            fig_main = px.scatter(
                quad_main, x="volume", y="revenue", color="quadrant",
                hover_name="item",
                labels={"volume": "Volume", "revenue": "Revenue", "quadrant": "Quadrant"},
            )
            st.plotly_chart(fig_main, use_container_width=True)
            st.dataframe(quad_main.sort_values("revenue", ascending=False), use_container_width=True)
        else:
            st.info("No main dish data.")
    else:
        st.info("Please upload CSV data first.")

    # --- Section 1b: Side dish analysis ---
    st.subheader("🥟 Appetizers & Sides")
    if df is not None and not df.empty:
        df_side = df[df["Dish_Type"] == "Side"]
        if not df_side.empty:
            metrics_side = compute_menu_metrics(df_side, dish_type="Side")
            quad_side = classify_quadrant(metrics_side)
            fig_side = px.scatter(
                quad_side, x="volume", y="revenue", color="quadrant",
                hover_name="item",
                labels={"volume": "Volume", "revenue": "Revenue", "quadrant": "Quadrant"},
            )
            st.plotly_chart(fig_side, use_container_width=True)
            st.dataframe(quad_side.sort_values("revenue", ascending=False), use_container_width=True)
        else:
            st.info("No side dish data.")
    else:
        st.info("Please upload CSV data first.")

    st.subheader("Entry Product Retention")
    if df is not None and not df.empty:
        st.info("Retention ranking will be shown once the analysis module is implemented.")
    else:
        st.info("Please upload CSV data first.")

    # --- Section 3: Top Combos ---
    st.subheader("Top Sales Combos")
    if df is not None and not df.empty:
        combos = get_top_combos(df)
        if combos.empty:
            st.info("Not enough combos found in the transaction data.")
        else:
            st.dataframe(combos, use_container_width=True)
            combos["combo"] = combos["item_1"] + " + " + combos["item_2"]
            fig = px.bar(
                combos,
                x="count",
                y="combo",
                orientation="h",
                labels={"count": "Count", "combo": "Combo"},
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Consider bundling high-frequency combos into set menus to increase average order value.")
    else:
        st.info("Please upload CSV data first.")
