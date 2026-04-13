"""
Ramen Shop Analytics Dashboard
Main Streamlit entry point.
"""

import streamlit as st

from src.ui.sidebar import render_sidebar
from src.ui.kpi_cards import render_kpi_cards
from src.ui.product_tab import render_product_tab
from src.ui.customer_tab import render_customer_tab
from src.ui.ops_tab import render_ops_tab
from src.data_loader import load_raw_csv, preprocess

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="Analytics",
    page_icon="🍜",
    layout="wide",
)

st.title("Analytics Dashboard (Project Phoenix)")

# ── Sidebar ──────────────────────────────────────────────────
filters = render_sidebar()

# ── Data loading ─────────────────────────────────────────────
uploaded_file = st.sidebar.file_uploader("Upload POS CSV", type=["csv"])

df = None
if uploaded_file is not None:
    raw = load_raw_csv(uploaded_file)
    df = preprocess(raw)
    st.sidebar.success(f"Loaded {len(df)} rows")

# ── KPI Cards ────────────────────────────────────────────────
render_kpi_cards(df)

st.divider()

# ── Tabbed layout ────────────────────────────────────────────
tab_product, tab_customer, tab_ops = st.tabs([
    "Product",
    "Customer",
    "Ops",
])

with tab_product:
    render_product_tab(df)

with tab_customer:
    render_customer_tab(df, churn_days=filters.get("churn_days", 30))

with tab_ops:
    render_ops_tab(df)
