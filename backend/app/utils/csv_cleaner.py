"""
utils/csv_cleaner.py — Pure CSV cleaning functions.

Each function is one self-contained step in the preprocessing pipeline,
mirroring the logic in the original src/data_loader.py exactly.

All step functions are PURE: they accept a DataFrame and return a new one.
No side effects. Safe to use in chunked or parallel contexts.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

import pandas as pd

# ────────────────────────────────────────────────────────────
# Constants  (mirrors src/data_loader.py)
# ────────────────────────────────────────────────────────────

COLUMN_RENAME_MAP: dict[str, str] = {
    "Item": "Item_Name",
    "Transaction ID": "Transaction_ID",
    "Gross Sales": "Price",
}

BLACKLIST_KEYWORDS: List[str] = [
    "Container", "To-Go", "Takeout", "Thin", "Thick", "Flat",
    "Angel Hair", "Noodle Type", "Refill",
    "加麵",  # POS label for "add noodles" modifier
    "替玉",  # POS label for "noodle refill" (Japanese ramen term)
]

DISH_TYPE_MAP: dict[str, str] = {
    "Soup noodles": "Main",  "Dry noodles": "Main",  "Stir-fry":   "Main",
    "Appetizer":    "Side",  "Skewer":      "Side",   "Side Items": "Side",
    "Dessert":      "Side",
    "Beverage":     "Drink", "Beer":        "Drink",  "Cocktails":  "Drink",
    "Liquor":       "Drink", "Wine":        "Drink",
    "Take Out":     "Other", "Add Noodle":  "Other",
}


# ────────────────────────────────────────────────────────────
# Step 0 — Load CSV (full or chunked)
# ────────────────────────────────────────────────────────────

def load_csv(source: bytes | str) -> pd.DataFrame:
    """Load CSV from raw bytes or a filepath, with UTF-8 → CP950 fallback.

    Parameters
    ----------
    source:
        Raw file bytes (from an HTTP upload) or an absolute filepath string.

    Raises
    ------
    ValueError
        If the file cannot be decoded by either codec.
    """
    if isinstance(source, bytes):
        try:
            return pd.read_csv(io.BytesIO(source), encoding="utf-8")
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(source), encoding="cp950")
    else:
        try:
            return pd.read_csv(source, encoding="utf-8")
        except UnicodeDecodeError:
            return pd.read_csv(source, encoding="cp950")


def load_csv_chunked(
    source: bytes,
    chunk_size: int = 5_000,
) -> Iterator[pd.DataFrame]:
    """Yield DataFrames in fixed-size chunks to keep peak memory low.

    Each yielded chunk still needs to be passed through run_pipeline()
    before use. Useful for large files; the 19k-row CSV uses ~2 chunks.
    """
    try:
        reader = pd.read_csv(
            io.BytesIO(source), encoding="utf-8", chunksize=chunk_size
        )
    except UnicodeDecodeError:
        reader = pd.read_csv(
            io.BytesIO(source), encoding="cp950", chunksize=chunk_size
        )
    yield from reader


# ────────────────────────────────────────────────────────────
# Step 1 — Column rename
# ────────────────────────────────────────────────────────────

def rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Step 1: Rename POS export columns to internal names.

    Item          → Item_Name
    Transaction ID → Transaction_ID
    Gross Sales   → Price
    """
    present = {k: v for k, v in COLUMN_RENAME_MAP.items() if k in df.columns}
    return df.rename(columns=present)


# ────────────────────────────────────────────────────────────
# Step 2 — Price cleaning
# ────────────────────────────────────────────────────────────

def clean_price(df: pd.DataFrame) -> pd.DataFrame:
    """Step 2: Strip '$' and surrounding whitespace from Price, convert to float.

    Input example:  "$20.95 "
    Output example: 20.95 (float)

    Unparseable values become 0.0 (they are removed in Step 8).
    """
    if "Price" not in df.columns:
        return df
    df = df.copy()
    df["Price"] = (
        df["Price"]
        .astype(str)
        .str.replace("$", "", regex=False)
        .str.strip()
    )
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce").fillna(0.0)
    return df


# ────────────────────────────────────────────────────────────
# Step 3 — User ID generation
# ────────────────────────────────────────────────────────────

def generate_user_id(df: pd.DataFrame) -> pd.DataFrame:
    """Step 3: Derive a virtual User_ID from Card Brand + PAN Suffix.

    For split payments (comma-separated values), only the first card is used.

    Examples
    --------
    MasterCard + 2782         → "MasterCard-2782"
    "Visa,MasterCard" + "1234,5678" → "Visa-1234"
    (empty) + (empty)         → "Unknown_Guest"
    """
    df = df.copy()
    brand = (
        df.get("Card Brand", pd.Series("", index=df.index))
        .fillna("").astype(str)
        .str.split(",").str[0].str.strip()
    )
    suffix = (
        df.get("PAN Suffix", pd.Series("", index=df.index))
        .fillna("").astype(str)
        .str.split(",").str[0].str.strip()
    )
    df["User_ID"] = [
        f"{b}-{s}" if b and s else "Unknown_Guest"
        for b, s in zip(brand, suffix)
    ]
    return df


# ────────────────────────────────────────────────────────────
# Step 4 — Timestamp parsing
# ────────────────────────────────────────────────────────────

def parse_timestamp(df: pd.DataFrame) -> pd.DataFrame:
    """Step 4: Combine Date + Time columns into a single Timestamp (datetime).

    Expected format: "YYYY/MM/DD HH:MM:SS"
    Rows that fail to parse become NaT and are dropped in run_pipeline().
    """
    if "Date" not in df.columns or "Time" not in df.columns:
        return df
    df = df.copy()
    df["Timestamp"] = pd.to_datetime(
        df["Date"].astype(str) + " " + df["Time"].astype(str),
        format="%Y/%m/%d %H:%M:%S",
        errors="coerce",
    )
    return df


# ────────────────────────────────────────────────────────────
# Step 5 — Qty coercion + Revenue calculation
# ────────────────────────────────────────────────────────────

def compute_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Step 5: Coerce Qty to numeric; convert Price from line-total to unit price.

    The POS exports Gross Sales as a line total (unit_price × qty), not unit price.
    We divide Price by Qty so the DB stores the unit price, and the generated
    column `revenue = price * qty` equals the original Gross Sales.
    Rows with Qty ≤ 0 keep Price as-is (they are removed in Step 8).
    """
    df = df.copy()
    if "Qty" in df.columns:
        df["Qty"] = pd.to_numeric(df["Qty"], errors="coerce").fillna(0.0)
    if "Price" in df.columns and "Qty" in df.columns:
        # Convert line-total → unit price where Qty > 0
        valid_qty = df["Qty"] > 0
        df.loc[valid_qty, "Price"] = df.loc[valid_qty, "Price"] / df.loc[valid_qty, "Qty"]
        df["Revenue"] = df["Price"] * df["Qty"]
    return df


# ────────────────────────────────────────────────────────────
# Step 6 — Cost estimation
# ────────────────────────────────────────────────────────────

def estimate_cost(df: pd.DataFrame, cost_rate: float = 0.4) -> pd.DataFrame:
    """Step 6: Estimate food cost as a fixed percentage of price.

    Default 40% is a placeholder until actual COGS data is available.
    Skipped if a 'Cost' column already exists in the DataFrame.
    """
    if "Cost" not in df.columns and "Price" in df.columns:
        df = df.copy()
        df["Cost"] = df["Price"] * cost_rate
    return df


# ────────────────────────────────────────────────────────────
# Step 7 — Blacklist filter
# ────────────────────────────────────────────────────────────

def filter_blacklist(
    df: pd.DataFrame,
    keywords: Optional[List[str]] = None,
) -> Tuple[pd.DataFrame, int]:
    """Step 7: Remove rows whose Item_Name contains any blacklist keyword.

    Matches are case-insensitive. Covers noodle-type modifiers and
    packaging items that should not appear in dish-level analytics.

    Returns
    -------
    (filtered_df, rows_removed)
    """
    if keywords is None:
        keywords = BLACKLIST_KEYWORDS
    if "Item_Name" not in df.columns:
        return df, 0
    pattern = "|".join(re.escape(k) for k in keywords)
    mask = df["Item_Name"].str.contains(pattern, case=False, na=False)
    removed = int(mask.sum())
    return df[~mask].copy(), removed


# ────────────────────────────────────────────────────────────
# Step 8 — Zero-price filter
# ────────────────────────────────────────────────────────────

def filter_zero_price(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Step 8: Remove rows where Price ≤ 0 (voided transactions, free items).

    Returns
    -------
    (filtered_df, rows_removed)
    """
    if "Price" not in df.columns:
        return df, 0
    mask = df["Price"] <= 0
    removed = int(mask.sum())
    return df[~mask].copy(), removed


# ────────────────────────────────────────────────────────────
# Step 9 — Dish_Type mapping
# ────────────────────────────────────────────────────────────

def map_dish_type(df: pd.DataFrame) -> pd.DataFrame:
    """Step 9: Map the raw Category column to a normalized Dish_Type.

    Values: Main | Side | Drink | Other (default for unmapped categories).
    """
    df = df.copy()
    if "Category" in df.columns:
        df["Dish_Type"] = df["Category"].map(DISH_TYPE_MAP).fillna("Other")
    else:
        df["Dish_Type"] = "Other"
    return df


# ────────────────────────────────────────────────────────────
# Full pipeline
# ────────────────────────────────────────────────────────────

@dataclass
class CleaningResult:
    """Value object returned by run_pipeline().

    Attributes
    ----------
    df:               Cleaned DataFrame ready for Pydantic validation.
    rows_in:          Row count before any filtering.
    rows_out:         Row count after all filters.
    rows_blacklisted: Rows removed by the blacklist keyword filter (Step 7).
    rows_zero_price:  Rows removed because Price ≤ 0 (Step 8).
    """
    df: pd.DataFrame
    rows_in: int
    rows_out: int
    rows_blacklisted: int
    rows_zero_price: int

    @property
    def rows_skipped(self) -> int:
        return self.rows_in - self.rows_out


def run_pipeline(df: pd.DataFrame) -> CleaningResult:
    """Apply all 9 cleaning steps to a raw POS DataFrame.

    Safe to call once per chunk in a chunked-upload loop.
    Rows with unparseable Timestamps are silently dropped after Step 4.
    """
    rows_in = len(df)

    df = rename_columns(df)       # Step 1
    df = clean_price(df)          # Step 2
    df = generate_user_id(df)     # Step 3
    df = parse_timestamp(df)      # Step 4
    df = compute_revenue(df)      # Step 5
    df = estimate_cost(df)        # Step 6

    df, n_blacklist = filter_blacklist(df)   # Step 7
    df, n_zero      = filter_zero_price(df)  # Step 8

    df = map_dish_type(df)        # Step 9

    # Drop rows where timestamp could not be parsed (data quality guard)
    df = df.dropna(subset=["Timestamp"]).reset_index(drop=True)

    return CleaningResult(
        df=df,
        rows_in=rows_in,
        rows_out=len(df),
        rows_blacklisted=n_blacklist,
        rows_zero_price=n_zero,
    )
