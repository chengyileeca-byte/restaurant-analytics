"""
schemas/analytics.py — Pydantic v2 response models for analytics endpoints.
"""
from __future__ import annotations

from datetime import date
from typing import List, Literal, Optional

from pydantic import BaseModel

# ── Sales Summary (KPI Cards) ────────────────────────────────

class SalesSummaryResponse(BaseModel):
    total_revenue:  float
    total_orders:   int
    aov:            float
    revenue_delta:  Optional[float] = None   # current month - previous month
    orders_delta:   Optional[float] = None
    aov_delta:      Optional[float] = None
    date_from:      Optional[date] = None
    date_to:        Optional[date] = None


# ── Menu Engineering ─────────────────────────────────────────

class MenuEngineeringItem(BaseModel):
    item_name: str
    volume:    float
    revenue:   float
    quadrant:  Literal["Star", "Plowhorse", "Puzzle", "Dog"]


class MenuEngineeringResponse(BaseModel):
    items:      List[MenuEngineeringItem]
    vol_median: float
    rev_median: float


# ── Ops Heatmap ──────────────────────────────────────────────

class HeatmapResponse(BaseModel):
    matrix:    List[List[int]]   # shape: [24 hours][7 days], index 0=Mon…6=Sun
    hours:     List[int]         # [0..23]
    days:      List[str]         # ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    max_value: int               # for frontend color-scale normalization


# ── Customer Analytics ───────────────────────────────────────

class CustomerSummaryResponse(BaseModel):
    total_members:     int
    repeat_customers:  int
    repeat_rate:       float
    new_revenue:       float
    returning_revenue: float


class ChurnedCustomer(BaseModel):
    user_id:               str
    visit_count:           int
    last_visit:            date
    days_since_last_visit: int


class ChurnListResponse(BaseModel):
    threshold_days: int
    reference_date: date
    customers:      List[ChurnedCustomer]


class RfmCustomer(BaseModel):
    user_id:      str
    recency_days: int
    frequency:    int
    monetary:     float
    tenure_days:  int
    segment:      Literal["VIP", "Potential", "New", "At-Risk", "Lost"]


class RfmSegmentCount(BaseModel):
    segment: Literal["VIP", "Potential", "New", "At-Risk", "Lost"]
    count:   int


class VipFavoriteItem(BaseModel):
    item_name: str
    total_qty: float


class RfmResponse(BaseModel):
    segment_counts: List[RfmSegmentCount]
    vip_customers:  List[RfmCustomer]
    vip_favorites:  List[VipFavoriteItem]
