"""
data_loader.py — CSV loading and preprocessing pipeline
Load raw POS Item Sales Report CSV, generate virtual keys, and preprocess.
"""

import re

import pandas as pd

_DISH_TYPE_MAP = {
    'Soup noodles': 'Main', 'Dry noodles': 'Main', 'Stir-fry': 'Main',
    'Appetizer': 'Side', 'Skewer': 'Side', 'Side Items': 'Side', 'Dessert': 'Side',
    'Beverage': 'Drink', 'Beer': 'Drink', 'Cocktails': 'Drink',
    'Liquor': 'Drink', 'Wine': 'Drink',
    'Take Out': 'Other', 'Add Noodle': 'Other',
}


def load_raw_csv(filepath: str) -> pd.DataFrame:
    """Load a raw POS Item Sales Report CSV file.

    Tries utf-8 first, falls back to cp950 on UnicodeDecodeError.

    Parameters
    ----------
    filepath : str
        Path to the CSV file exported from the POS system.

    Returns
    -------
    pd.DataFrame
        Raw dataframe with original columns preserved.
    """
    try:
        df = pd.read_csv(filepath, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(filepath, encoding="cp950")
    return df


def generate_user_id(df: pd.DataFrame) -> pd.DataFrame:
    """Create a User_ID from Card Brand + PAN Suffix.

    For split payments with comma-separated values, takes the first entry.
    Rows with missing card info receive User_ID = 'Unknown_Guest'.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain columns: Card Brand, PAN Suffix.

    Returns
    -------
    pd.DataFrame
        DataFrame with an added ``User_ID`` column.
    """
    brand = df.get("Card Brand", pd.Series("", index=df.index)).fillna("").astype(str)
    suffix = df.get("PAN Suffix", pd.Series("", index=df.index)).fillna("").astype(str)

    # Handle comma-separated values (split payments) — take first entry
    brand = brand.str.split(",").str[0].str.strip()
    suffix = suffix.str.split(",").str[0].str.strip()

    df = df.copy()
    df["User_ID"] = [
        f"{b}-{s}" if b and s else "Unknown_Guest"
        for b, s in zip(brand, suffix)
    ]
    return df


def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """Full preprocessing pipeline.

    Steps:
    1. Rename columns to internal names.
    2. Clean Price (strip $ and spaces).
    3. Generate User_ID.
    4. Parse Timestamp from Date + Time.
    5. Compute Revenue = Price * Qty.
    6. Estimate Cost if missing.

    Parameters
    ----------
    df : pd.DataFrame
        Raw dataframe from ``load_raw_csv``.

    Returns
    -------
    pd.DataFrame
        Cleaned dataframe ready for analysis modules.
    """
    df = df.copy()

    # Rename columns
    rename_map = {}
    if "Item" in df.columns:
        rename_map["Item"] = "Item_Name"
    if "Transaction ID" in df.columns:
        rename_map["Transaction ID"] = "Transaction_ID"
    if "Gross Sales" in df.columns:
        rename_map["Gross Sales"] = "Price"
    if rename_map:
        df = df.rename(columns=rename_map)

    # Clean Price: strip '$', spaces, convert to float
    if "Price" in df.columns:
        df["Price"] = (
            df["Price"]
            .astype(str)
            .str.replace("$", "", regex=False)
            .str.strip()
        )
        df["Price"] = pd.to_numeric(df["Price"], errors="coerce").fillna(0)

    # Generate User_ID
    df = generate_user_id(df)

    # Parse timestamp
    if "Date" in df.columns and "Time" in df.columns:
        df["Timestamp"] = pd.to_datetime(
            df["Date"].astype(str) + " " + df["Time"].astype(str),
            errors="coerce",
        )

    # Ensure Qty is numeric
    if "Qty" in df.columns:
        df["Qty"] = pd.to_numeric(df["Qty"], errors="coerce").fillna(0)

    # Revenue
    if "Price" in df.columns and "Qty" in df.columns:
        df["Revenue"] = df["Price"] * df["Qty"]

    # Temporary 40% cost-rate assumption (replace with actual cost data when available)
    if "Cost" not in df.columns and "Price" in df.columns:
        df["Cost"] = df["Price"] * 0.4

    # --- Data cleaning ---

    # Blacklist: non-dish items (containers, noodle-type modifiers, etc.)
    _blacklist_keywords = [
        'Container', 'To-Go', 'Takeout', 'Thin', 'Thick', 'Flat',
        'Angel Hair', 'Noodle Type', 'Refill',
        '加麵',  # POS label for "add noodles" modifier
        '替玉',  # POS label for "noodle refill" (Japanese ramen term)
    ]
    pattern = '|'.join(re.escape(k) for k in _blacklist_keywords)
    blacklist_mask = df["Item_Name"].str.contains(pattern, case=False, na=False)
    df = df[~blacklist_mask]

    # Remove zero-price rows (voided items, free add-ons)
    if "Price" in df.columns:
        df = df[df["Price"] > 0]

    # --- Dish_Type classification ---
    if "Category" in df.columns:
        df["Dish_Type"] = df["Category"].map(_DISH_TYPE_MAP).fillna("Other")
    else:
        df["Dish_Type"] = "Other"

    return df
