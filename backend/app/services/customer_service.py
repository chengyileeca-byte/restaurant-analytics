"""
services/customer_service.py — Customer analytics: LTV, Retention, RFM.

Mirrors the logic from:
  src/modules/retention_analysis.py  (get_retention_metrics, get_churn_list)
  src/modules/ltv_analysis.py        (compute_rfm, segment_customers, get_vip_preferences)
  src/ui/customer_tab.py             (new vs returning revenue split, lines 76-93)
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime
from typing import Optional

from supabase import AsyncClient

from app.schemas.analytics import (
    ChurnedCustomer,
    ChurnListResponse,
    CustomerSummaryResponse,
    RfmCustomer,
    RfmResponse,
    RfmSegmentCount,
    VipFavoriteItem,
)

logger = logging.getLogger(__name__)

_PAGE_SIZE = 1_000  # Supabase PostgREST enforces max 1,000 rows per request
_ALL_SEGMENTS = ["VIP", "Potential", "New", "At-Risk", "Lost"]


def _parse_ts(ts_str: str) -> datetime:
    """Parse ISO timestamp string to naive datetime."""
    return datetime.fromisoformat(ts_str[:19])


async def _fetch_all(client: AsyncClient, select: str, date_from: Optional[date], date_to: Optional[date]) -> list:
    """Paginate through sales table and return all matching rows."""
    rows: list = []
    start = 0
    while True:
        end = start + _PAGE_SIZE - 1
        q = client.table("sales").select(select)
        if date_from:
            q = q.gte("txn_date", str(date_from))
        if date_to:
            q = q.lte("txn_date", str(date_to))
        q = q.range(start, end)
        resp = await q.execute()
        batch = resp.data or []
        rows.extend(batch)
        if len(batch) < _PAGE_SIZE:
            break
        start += _PAGE_SIZE
    return rows


def _segment(frequency: int, recency_days: int) -> str:
    if frequency >= 4 and recency_days <= 60:
        return "VIP"
    if frequency in (2, 3) and recency_days <= 60:
        return "Potential"
    if frequency == 1 and recency_days <= 30:
        return "New"
    if frequency >= 2 and recency_days > 60:
        return "At-Risk"
    return "Lost"


async def get_customer_summary(
    client: AsyncClient,
    date_from: Optional[date],
    date_to: Optional[date],
) -> CustomerSummaryResponse:
    """Retention metrics + new vs returning revenue split."""
    rows = await _fetch_all(client, "user_id, transaction_id, revenue", date_from, date_to)

    # Filter Unknown_Guest
    rows = [r for r in rows if r.get("user_id") and r["user_id"] != "Unknown_Guest"]

    if not rows:
        return CustomerSummaryResponse(
            total_members=0, repeat_customers=0, repeat_rate=0.0,
            new_revenue=0.0, returning_revenue=0.0,
        )

    # Count unique transactions per user
    user_txns: dict[str, set[str]] = defaultdict(set)
    user_revenue: dict[str, float] = defaultdict(float)
    for r in rows:
        uid = r["user_id"]
        user_txns[uid].add(r["transaction_id"])
        user_revenue[uid] += float(r["revenue"] or 0)

    total_members = len(user_txns)
    repeat_set = {uid for uid, txns in user_txns.items() if len(txns) >= 2}
    repeat_customers = len(repeat_set)
    repeat_rate = repeat_customers / total_members if total_members else 0.0

    new_revenue = sum(rev for uid, rev in user_revenue.items() if uid not in repeat_set)
    returning_revenue = sum(rev for uid, rev in user_revenue.items() if uid in repeat_set)

    return CustomerSummaryResponse(
        total_members=total_members,
        repeat_customers=repeat_customers,
        repeat_rate=repeat_rate,
        new_revenue=round(new_revenue, 2),
        returning_revenue=round(returning_revenue, 2),
    )


async def get_churn_list(
    client: AsyncClient,
    threshold_days: int,
    date_from: Optional[date],
    date_to: Optional[date],
) -> ChurnListResponse:
    """Former regulars (>= 2 visits) who haven't returned within threshold_days."""
    rows = await _fetch_all(client, "user_id, transaction_id, timestamp", date_from, date_to)
    rows = [r for r in rows if r.get("user_id") and r["user_id"] != "Unknown_Guest"]

    if not rows:
        return ChurnListResponse(
            threshold_days=threshold_days,
            reference_date=date.today(),
            customers=[],
        )

    # Aggregate per user
    user_txns: dict[str, set[str]] = defaultdict(set)
    user_last_ts: dict[str, datetime] = {}
    max_ts: datetime | None = None

    for r in rows:
        uid = r["user_id"]
        ts = _parse_ts(r["timestamp"])
        user_txns[uid].add(r["transaction_id"])
        if uid not in user_last_ts or ts > user_last_ts[uid]:
            user_last_ts[uid] = ts
        if max_ts is None or ts > max_ts:
            max_ts = ts

    reference_dt = max_ts  # dataset max, not today
    reference_date_val = reference_dt.date() if reference_dt else date.today()

    customers: list[ChurnedCustomer] = []
    for uid, txns in user_txns.items():
        if len(txns) < 2:
            continue
        last_dt = user_last_ts[uid]
        days_since = (reference_dt - last_dt).days  # type: ignore[operator]
        if days_since > threshold_days:
            customers.append(ChurnedCustomer(
                user_id=uid,
                visit_count=len(txns),
                last_visit=last_dt.date(),
                days_since_last_visit=days_since,
            ))

    customers.sort(key=lambda c: c.days_since_last_visit, reverse=True)

    return ChurnListResponse(
        threshold_days=threshold_days,
        reference_date=reference_date_val,
        customers=customers,
    )


async def get_rfm(
    client: AsyncClient,
    date_from: Optional[date],
    date_to: Optional[date],
    top_n_vip_items: int = 10,
) -> RfmResponse:
    """RFM segmentation + VIP customers + VIP favorite items."""
    rows = await _fetch_all(
        client,
        "user_id, transaction_id, revenue, qty, item_name, timestamp",
        date_from,
        date_to,
    )
    rows = [r for r in rows if r.get("user_id") and r["user_id"] != "Unknown_Guest"]

    if not rows:
        return RfmResponse(
            segment_counts=[RfmSegmentCount(segment=s, count=0) for s in _ALL_SEGMENTS],  # type: ignore[arg-type]
            vip_customers=[],
            vip_favorites=[],
        )

    # Aggregate RFM per user
    user_txns: dict[str, set[str]] = defaultdict(set)
    user_revenue: dict[str, float] = defaultdict(float)
    user_first_ts: dict[str, datetime] = {}
    user_last_ts: dict[str, datetime] = {}
    max_ts: datetime | None = None

    for r in rows:
        uid = r["user_id"]
        ts = _parse_ts(r["timestamp"])
        user_txns[uid].add(r["transaction_id"])
        user_revenue[uid] += float(r["revenue"] or 0)
        if uid not in user_first_ts or ts < user_first_ts[uid]:
            user_first_ts[uid] = ts
        if uid not in user_last_ts or ts > user_last_ts[uid]:
            user_last_ts[uid] = ts
        if max_ts is None or ts > max_ts:
            max_ts = ts

    if max_ts is None:
        return RfmResponse(
            segment_counts=[RfmSegmentCount(segment=s, count=0) for s in _ALL_SEGMENTS],  # type: ignore[arg-type]
            vip_customers=[],
            vip_favorites=[],
        )

    # Build RFM records and segment
    segment_counts: dict[str, int] = {s: 0 for s in _ALL_SEGMENTS}
    vip_customers: list[RfmCustomer] = []
    vip_user_ids: set[str] = set()

    for uid, txns in user_txns.items():
        freq = len(txns)
        monetary = round(user_revenue[uid], 2)
        recency_days = (max_ts - user_last_ts[uid]).days
        tenure_days = (user_last_ts[uid] - user_first_ts[uid]).days
        seg = _segment(freq, recency_days)
        segment_counts[seg] += 1

        if seg == "VIP":
            vip_user_ids.add(uid)
            vip_customers.append(RfmCustomer(
                user_id=uid,
                recency_days=recency_days,
                frequency=freq,
                monetary=monetary,
                tenure_days=tenure_days,
                segment="VIP",
            ))

    vip_customers.sort(key=lambda c: (-c.frequency, -c.monetary))

    # VIP favorite items
    vip_item_qty: dict[str, float] = defaultdict(float)
    for r in rows:
        if r["user_id"] in vip_user_ids:
            vip_item_qty[r["item_name"]] += float(r["qty"] or 0)

    vip_favorites = sorted(vip_item_qty.items(), key=lambda x: -x[1])[:top_n_vip_items]

    return RfmResponse(
        segment_counts=[
            RfmSegmentCount(segment=s, count=segment_counts[s])  # type: ignore[arg-type]
            for s in _ALL_SEGMENTS
        ],
        vip_customers=vip_customers,
        vip_favorites=[VipFavoriteItem(item_name=n, total_qty=round(q, 2)) for n, q in vip_favorites],
    )
