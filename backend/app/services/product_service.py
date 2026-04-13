"""
services/product_service.py — Menu Engineering 4-quadrant logic.

Fetches item-level volume + revenue from Supabase, then classifies
each item into Star / Plowhorse / Puzzle / Dog using median thresholds.
Mirrors the logic in src/modules/menu_engineering.py exactly.
"""
from __future__ import annotations

import logging
import statistics
from datetime import date
from typing import List, Optional

from supabase import AsyncClient

from app.schemas.analytics import MenuEngineeringItem, MenuEngineeringResponse

logger = logging.getLogger(__name__)

_DEFAULT_DISH_TYPES = ["Main", "Side"]


def _classify_quadrant(
    volume: float,
    revenue: float,
    vol_median: float,
    rev_median: float,
) -> str:
    if volume >= vol_median and revenue >= rev_median:
        return "Star"
    if volume >= vol_median:
        return "Plowhorse"
    if revenue >= rev_median:
        return "Puzzle"
    return "Dog"


async def get_menu_engineering(
    client: AsyncClient,
    date_from: Optional[date],
    date_to: Optional[date],
    dish_types: Optional[List[str]] = None,
) -> MenuEngineeringResponse:
    """Return 4-quadrant menu engineering data for the given filters."""

    if dish_types is None:
        dish_types = _DEFAULT_DISH_TYPES

    # Fetch all matching line items (paginated — Supabase caps at 1,000 by default)
    _PAGE = 1_000  # Supabase PostgREST enforces max 1,000 rows per request
    rows: list = []
    start = 0
    while True:
        q = client.table("sales").select("item_name, qty, revenue, dish_type").in_("dish_type", dish_types)
        if date_from:
            q = q.gte("txn_date", str(date_from))
        if date_to:
            q = q.lte("txn_date", str(date_to))
        q = q.range(start, start + _PAGE - 1)
        batch = (await q.execute()).data or []
        rows.extend(batch)
        if len(batch) < _PAGE:
            break
        start += _PAGE

    if not rows:
        return MenuEngineeringResponse(items=[], vol_median=0.0, rev_median=0.0)

    # Aggregate by item_name
    from collections import defaultdict
    agg: dict[str, dict[str, float]] = defaultdict(lambda: {"volume": 0.0, "revenue": 0.0})
    for r in rows:
        name = r["item_name"]
        agg[name]["volume"]  += float(r["qty"]     or 0)
        agg[name]["revenue"] += float(r["revenue"] or 0)

    # Filter items with zero volume
    items_raw = [
        {"item_name": name, "volume": v["volume"], "revenue": v["revenue"]}
        for name, v in agg.items()
        if v["volume"] > 0
    ]

    if not items_raw:
        return MenuEngineeringResponse(items=[], vol_median=0.0, rev_median=0.0)

    volumes  = [i["volume"]  for i in items_raw]
    revenues = [i["revenue"] for i in items_raw]

    vol_median = statistics.median(volumes)
    rev_median = statistics.median(revenues)

    classified = [
        MenuEngineeringItem(
            item_name=i["item_name"],
            volume=round(i["volume"],  2),
            revenue=round(i["revenue"], 2),
            quadrant=_classify_quadrant(
                i["volume"], i["revenue"], vol_median, rev_median
            ),
        )
        for i in items_raw
    ]

    return MenuEngineeringResponse(
        items=classified,
        vol_median=round(vol_median, 2),
        rev_median=round(rev_median, 2),
    )
