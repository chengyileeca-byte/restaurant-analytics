"""
services/ops_service.py — Operations heatmap logic.

Aggregates transaction counts by hour (0-23) and day-of-week (1=Mon…7=Sun),
then pivots into a 24×7 matrix ready for frontend rendering.
Uses the generated columns txn_hour and txn_dow — zero extraction overhead.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from supabase import AsyncClient

from app.schemas.analytics import HeatmapResponse

logger = logging.getLogger(__name__)

_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


async def get_heatmap(
    client: AsyncClient,
    date_from: Optional[date],
    date_to: Optional[date],
) -> HeatmapResponse:
    """Return a 24×7 transaction-count matrix for the heatmap visualisation."""

    # Paginated fetch — Supabase caps at 1,000 by default
    _PAGE = 1_000  # Supabase PostgREST enforces max 1,000 rows per request
    rows: list = []
    start = 0
    while True:
        q = client.table("sales").select("txn_hour, txn_dow, transaction_id")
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

    # Build 24×7 matrix (hour × dow), initialised to 0
    # Pivot: aggregate unique transaction_ids per (hour, dow) cell
    from collections import defaultdict
    cell_txns: dict[tuple[int, int], set[str]] = defaultdict(set)

    for r in rows:
        hour = int(r["txn_hour"])
        dow  = int(r["txn_dow"])   # 1=Mon…7=Sun
        txn  = r["transaction_id"]
        cell_txns[(hour, dow)].add(txn)

    matrix = [[0] * 7 for _ in range(24)]
    for (hour, dow), txns in cell_txns.items():
        if 0 <= hour <= 23 and 1 <= dow <= 7:
            matrix[hour][dow - 1] = len(txns)   # dow-1 → 0-indexed (Mon=0)

    max_value = max(
        (matrix[h][d] for h in range(24) for d in range(7)),
        default=0,
    )

    return HeatmapResponse(
        matrix=matrix,
        hours=list(range(24)),
        days=_DAYS,
        max_value=max_value,
    )
