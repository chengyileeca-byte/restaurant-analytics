"""
Module 3: Golden Combo / Basket Analysis
Association-rule mining to boost average order value without discounting.
"""

from itertools import combinations

import pandas as pd


def get_top_combos(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Find the most frequent 2-item combinations across transactions.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with Transaction_ID and Item_Name.
    top_n : int
        Number of top combos to return.

    Returns
    -------
    pd.DataFrame
        Columns: item_1, item_2, count — sorted descending by count.
    """
    items_per_txn = df.groupby("Transaction_ID")["Item_Name"].apply(
        lambda x: sorted(set(x))
    )

    pair_counts: dict[tuple[str, str], int] = {}
    for items in items_per_txn:
        if len(items) < 2:
            continue
        for a, b in combinations(items, 2):
            if a == b:
                continue
            pair_counts[(a, b)] = pair_counts.get((a, b), 0) + 1

    if not pair_counts:
        return pd.DataFrame(columns=["item_1", "item_2", "count"])

    result = (
        pd.DataFrame(
            [(a, b, c) for (a, b), c in pair_counts.items()],
            columns=["item_1", "item_2", "count"],
        )
        .sort_values("count", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    return result


def build_basket_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Create a transaction-item boolean matrix.

    Excludes modifier items (add-noodle, scallion, etc.) and focuses on
    main dish + side + drink combinations.

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed dataframe with Transaction_ID and Item_Name.

    Returns
    -------
    pd.DataFrame
        Rows = Transaction_ID, Columns = Item_Name, Values = bool.
    """
    # TODO: implement
    return pd.DataFrame()


def compute_association_rules(
    basket: pd.DataFrame, min_support: float = 0.01, min_confidence: float = 0.3
) -> pd.DataFrame:
    """Compute support & confidence for item pairs.

    Parameters
    ----------
    basket : pd.DataFrame
        Output of ``build_basket_matrix``.
    min_support : float
        Minimum support threshold.
    min_confidence : float
        Minimum confidence threshold.

    Returns
    -------
    pd.DataFrame
        Columns: antecedent, consequent, support, confidence.
        Sorted descending by confidence.
    """
    # TODO: implement
    return pd.DataFrame(
        columns=["antecedent", "consequent", "support", "confidence"]
    )
