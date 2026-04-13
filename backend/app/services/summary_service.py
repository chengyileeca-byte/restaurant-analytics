"""
services/summary_service.py — KPI summary logic.

When date_from / date_to are None, returns all available data (no date filter).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date
from typing import Optional

from supabase import AsyncClient

from app.schemas.analytics import SalesSummaryResponse

logger = logging.getLogger(__name__)


async def get_sales_summary(
    client: AsyncClient,
    date_from: Optional[date],
    date_to: Optional[date],
) -> SalesSummaryResponse:
    """Return KPI totals and MoM deltas.

    If date_from / date_to are None, queries the entire sales table.
    """
    # ── Query 1: overall KPIs (paginated — Supabase caps at 1,000 by default) ──
    _PAGE = 1_000  # Supabase PostgREST enforces max 1,000 rows per request
    rows: list = []
    start = 0
    while True:
        q = client.table("sales").select("revenue, transaction_id, timestamp")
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
        return SalesSummaryResponse(
            total_revenue=0.0,
            total_orders=0,
            aov=0.0,
            date_from=date_from,
            date_to=date_to,
        )

    total_revenue = sum(float(r["revenue"]) for r in rows)
    unique_txns   = len({r["transaction_id"] for r in rows})
    aov           = total_revenue / unique_txns if unique_txns else 0.0

    # ── Query 2: all rows for MoM delta (always full dataset) ─
    mom_rows = rows  # reuse Query 1 result — same scope

    revenue_delta: Optional[float] = None
    orders_delta:  Optional[float] = None
    aov_delta:     Optional[float] = None

    monthly: dict[str, dict] = defaultdict(lambda: {"revenue": 0.0, "txns": set()})
    for r in mom_rows:
        month_key = r["timestamp"][:7]   # "YYYY-MM"
        monthly[month_key]["revenue"] += float(r["revenue"])
        monthly[month_key]["txns"].add(r["transaction_id"])

    sorted_months = sorted(monthly.keys(), reverse=True)

    if len(sorted_months) >= 2:
        curr_key, prev_key = sorted_months[0], sorted_months[1]

        curr_rev    = monthly[curr_key]["revenue"]
        curr_orders = len(monthly[curr_key]["txns"])
        curr_aov    = curr_rev / curr_orders if curr_orders else 0.0

        prev_rev    = monthly[prev_key]["revenue"]
        prev_orders = len(monthly[prev_key]["txns"])
        prev_aov    = prev_rev / prev_orders if prev_orders else 0.0

        revenue_delta = round(curr_rev    - prev_rev,    2)
        orders_delta  = float(curr_orders - prev_orders)
        aov_delta     = round(curr_aov    - prev_aov,    2)

    return SalesSummaryResponse(
        total_revenue=round(total_revenue, 2),
        total_orders=unique_txns,
        aov=round(aov, 2),
        revenue_delta=revenue_delta,
        orders_delta=orders_delta,
        aov_delta=aov_delta,
        date_from=date_from,
        date_to=date_to,
    )
