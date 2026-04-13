"""
tests/test_schemas.py — Pydantic v2 smoke tests for analytics response models.
"""
from __future__ import annotations

from datetime import date

from app.schemas.analytics import (
    ChurnListResponse,
    ChurnedCustomer,
    CustomerSummaryResponse,
    HeatmapResponse,
    MenuEngineeringItem,
    MenuEngineeringResponse,
    RfmCustomer,
    RfmResponse,
    RfmSegmentCount,
    SalesSummaryResponse,
    VipFavoriteItem,
)


# ---------------------------------------------------------------------------
# SalesSummaryResponse
# ---------------------------------------------------------------------------

def test_sales_summary_minimal():
    obj = SalesSummaryResponse(total_revenue=100.0, total_orders=5, aov=20.0)
    assert obj.total_revenue  == 100.0
    assert obj.total_orders   == 5
    assert obj.aov            == 20.0
    assert obj.revenue_delta  is None
    assert obj.orders_delta   is None
    assert obj.aov_delta      is None
    assert obj.date_from      is None
    assert obj.date_to        is None


def test_sales_summary_full():
    obj = SalesSummaryResponse(
        total_revenue=99.99,
        total_orders=7,
        aov=14.28,
        revenue_delta=5.0,
        orders_delta=1.0,
        aov_delta=2.0,
        date_from=date(2024, 1, 1),
        date_to=date(2024, 1, 31),
    )
    assert obj.revenue_delta == 5.0
    assert obj.date_from     == date(2024, 1, 1)


def test_sales_summary_json_round_trip():
    obj = SalesSummaryResponse(
        total_revenue=99.99,
        total_orders=7,
        aov=14.28,
        revenue_delta=5.0,
        orders_delta=1.0,
        aov_delta=2.0,
        date_from=date(2024, 1, 1),
        date_to=date(2024, 1, 31),
    )
    json_str = obj.model_dump_json()
    parsed   = SalesSummaryResponse.model_validate_json(json_str)
    assert parsed.total_revenue == 99.99
    assert parsed.date_from     == date(2024, 1, 1)
    assert parsed.date_to       == date(2024, 1, 31)
    assert parsed.revenue_delta == 5.0


# ---------------------------------------------------------------------------
# MenuEngineeringItem / MenuEngineeringResponse
# ---------------------------------------------------------------------------

def test_menu_engineering_item_each_quadrant():
    for q in ("Star", "Plowhorse", "Puzzle", "Dog"):
        item = MenuEngineeringItem(item_name="X", volume=1.0, revenue=1.0, quadrant=q)
        assert item.quadrant == q


def test_menu_engineering_response_minimal():
    resp = MenuEngineeringResponse(items=[], vol_median=0.0, rev_median=0.0)
    assert resp.items      == []
    assert resp.vol_median == 0.0


def test_menu_engineering_response_with_items():
    items = [
        MenuEngineeringItem(item_name="Burger", volume=10.0, revenue=100.0, quadrant="Star"),
        MenuEngineeringItem(item_name="Salad",  volume=2.0,  revenue=30.0,  quadrant="Puzzle"),
    ]
    resp = MenuEngineeringResponse(items=items, vol_median=6.0, rev_median=65.0)
    assert len(resp.items)     == 2
    assert resp.items[0].item_name == "Burger"


# ---------------------------------------------------------------------------
# HeatmapResponse
# ---------------------------------------------------------------------------

def test_heatmap_response():
    matrix = [[0] * 7 for _ in range(24)]
    resp   = HeatmapResponse(
        matrix=matrix,
        hours=list(range(24)),
        days=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        max_value=0,
    )
    assert resp.max_value    == 0
    assert len(resp.matrix)  == 24
    assert len(resp.days)    == 7
    assert len(resp.hours)   == 24


# ---------------------------------------------------------------------------
# CustomerSummaryResponse
# ---------------------------------------------------------------------------

def test_customer_summary_response():
    obj = CustomerSummaryResponse(
        total_members=100,
        repeat_customers=30,
        repeat_rate=0.3,
        new_revenue=500.0,
        returning_revenue=1000.0,
    )
    assert obj.repeat_rate        == 0.3
    assert obj.returning_revenue  == 1000.0


# ---------------------------------------------------------------------------
# ChurnListResponse
# ---------------------------------------------------------------------------

def test_churn_list_response():
    customer = ChurnedCustomer(
        user_id="u1",
        visit_count=2,
        last_visit=date(2024, 1, 1),
        days_since_last_visit=90,
    )
    resp = ChurnListResponse(
        threshold_days=60,
        reference_date=date(2024, 4, 1),
        customers=[customer],
    )
    assert resp.threshold_days         == 60
    assert len(resp.customers)         == 1
    assert resp.customers[0].user_id   == "u1"


# ---------------------------------------------------------------------------
# RfmResponse
# ---------------------------------------------------------------------------

def test_rfm_response():
    seg  = RfmSegmentCount(segment="VIP",      count=5)
    cust = RfmCustomer(
        user_id="u1",
        recency_days=5,
        frequency=10,
        monetary=500.0,
        tenure_days=365,
        segment="VIP",
    )
    fav  = VipFavoriteItem(item_name="Burger", total_qty=50.0)
    resp = RfmResponse(
        segment_counts=[seg],
        vip_customers=[cust],
        vip_favorites=[fav],
    )
    assert resp.segment_counts[0].count    == 5
    assert resp.vip_customers[0].user_id   == "u1"
    assert resp.vip_favorites[0].item_name == "Burger"


def test_rfm_response_json_round_trip():
    seg  = RfmSegmentCount(segment="At-Risk", count=3)
    resp = RfmResponse(segment_counts=[seg], vip_customers=[], vip_favorites=[])
    parsed = RfmResponse.model_validate_json(resp.model_dump_json())
    assert parsed.segment_counts[0].segment == "At-Risk"
    assert parsed.segment_counts[0].count   == 3
