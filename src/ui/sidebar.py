"""
Sidebar — date range picker, filters, and module selector.
"""

import datetime
import streamlit as st


def render_sidebar() -> dict:
    """Render the sidebar controls and return selected filter values.

    Returns
    -------
    dict
        Keys: date_range (tuple[date, date]), exclude_anonymous (bool),
        selected_module (str).
    """
    st.sidebar.header("Filters")

    today = datetime.date.today()
    default_start = today - datetime.timedelta(days=90)
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(default_start, today),
        max_value=today,
    )

    exclude_anonymous = st.sidebar.checkbox("Exclude anonymous transactions", value=False)

    analysis_days = st.sidebar.slider("Analysis Days", 30, 180, 90)

    churn_days = st.sidebar.slider(
        "Churn Threshold", min_value=14, max_value=90, value=30
    )

    module_options = [
        "Overview",
        "Entry Retention",
        "Vanishing Regulars",
        "Combo Mining",
        "Customer LTV",
        "Churn Warning",
        "New vs Returning",
        "Menu Engineering",
        "Modifier Analysis",
        "Day-Part Migration",
    ]
    selected_module = st.sidebar.selectbox("Analysis Module", module_options)

    return {
        "date_range": date_range,
        "exclude_anonymous": exclude_anonymous,
        "analysis_days": analysis_days,
        "churn_days": churn_days,
        "selected_module": selected_module,
    }
