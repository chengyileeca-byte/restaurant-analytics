"""
Module 7: Menu Engineering — Revenue vs Volume
Classify menu items into Stars, Plowhorses, Puzzles, and Dogs.
"""

import pandas as pd


def compute_menu_metrics(df: pd.DataFrame, dish_type: str | None = None) -> pd.DataFrame:
    """Compute sales volume and total revenue per menu item.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with Item_Name, Qty, Revenue, Dish_Type.
    dish_type : str or None
        If provided, filter to this Dish_Type only.
        If None, defaults to Main + Side (excludes Drink/Other).

    Returns
    -------
    pd.DataFrame
        Columns: item, volume, revenue.
    """
    if dish_type is not None:
        df = df[df["Dish_Type"] == dish_type]
    else:
        df = df[df["Dish_Type"].isin(["Main", "Side"])]

    grouped = df.groupby("Item_Name", as_index=False).agg(
        volume=("Qty", "sum"),
        revenue=("Revenue", "sum"),
    )
    grouped = grouped.rename(columns={"Item_Name": "item"})
    return grouped


def classify_quadrant(metrics: pd.DataFrame) -> pd.DataFrame:
    """Assign each item to a quadrant based on median splits.

    - Star: volume >= median AND revenue >= median
    - Plowhorse: volume >= median AND revenue < median
    - Puzzle: volume < median AND revenue >= median
    - Dog: volume < median AND revenue < median

    Parameters
    ----------
    metrics : pd.DataFrame
        Output of ``compute_menu_metrics``.

    Returns
    -------
    pd.DataFrame
        Same as input with added ``quadrant`` column.
    """
    vol_med = metrics["volume"].median()
    rev_med = metrics["revenue"].median()

    high_vol = metrics["volume"] >= vol_med
    high_rev = metrics["revenue"] >= rev_med

    conditions = [
        high_vol & high_rev,
        high_vol & ~high_rev,
        ~high_vol & high_rev,
    ]
    choices = ["Star", "Plowhorse", "Puzzle"]

    import numpy as np
    metrics = metrics.copy()
    metrics["quadrant"] = np.select(conditions, choices, default="Dog")
    return metrics
