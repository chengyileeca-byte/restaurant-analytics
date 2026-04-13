"""
tests/test_summary_service.py — Unit tests for summary_service.get_sales_summary().
"""
from __future__ import annotations

import pytest

from app.services.summary_service import get_sales_summary
from tests.conftest import make_sales_row


# ---------------------------------------------------------------------------
# Empty data
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_empty_data_returns_zeros(fake_supabase):
    client = fake_supabase([])
    result = await get_sales_summary(client, None, None)

    assert result.total_revenue == 0.0
    assert result.total_orders  == 0
    assert result.aov           == 0.0


@pytest.mark.asyncio
async def test_empty_data_has_no_deltas(fake_supabase):
    client = fake_supabase([])
    result = await get_sales_summary(client, None, None)

    assert result.revenue_delta is None
    assert result.orders_delta  is None
    assert result.aov_delta     is None


# ---------------------------------------------------------------------------
# Basic KPI calculation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_basic_revenue_and_order_count(fake_supabase):
    rows = [
        make_sales_row(price=10, transaction_id="t1", timestamp="2024-01-15T12:00:00"),
        make_sales_row(price=20, transaction_id="t2", timestamp="2024-01-15T13:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    assert result.total_revenue == 30.0
    assert result.total_orders  == 2
    assert result.aov           == 15.0


@pytest.mark.asyncio
async def test_deduplicates_transaction_ids_for_order_count(fake_supabase):
    """Two line items sharing the same transaction_id → 1 unique order."""
    rows = [
        make_sales_row(price=10, transaction_id="t1", timestamp="2024-01-15T12:00:00"),
        make_sales_row(price=5,  transaction_id="t1", timestamp="2024-01-15T12:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    assert result.total_revenue == 15.0
    assert result.total_orders  == 1
    assert result.aov           == 15.0


@pytest.mark.asyncio
async def test_aov_is_revenue_divided_by_unique_orders(fake_supabase):
    rows = [
        make_sales_row(price=30,  transaction_id="t1", timestamp="2024-01-15T12:00:00"),
        make_sales_row(price=30,  transaction_id="t1", timestamp="2024-01-15T12:00:00"),  # same txn
        make_sales_row(price=20,  transaction_id="t2", timestamp="2024-01-15T13:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    # total_revenue=80, unique_txns=2, aov=40
    assert result.total_revenue == 80.0
    assert result.total_orders  == 2
    assert result.aov           == 40.0


# ---------------------------------------------------------------------------
# MoM delta — "no previous period" case
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_single_month_has_no_deltas(fake_supabase):
    """Only one distinct month of data → deltas remain None (no prior period)."""
    rows = [
        make_sales_row(price=100, transaction_id="t1", timestamp="2024-03-10T10:00:00"),
        make_sales_row(price=50,  transaction_id="t2", timestamp="2024-03-20T14:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    assert result.revenue_delta is None
    assert result.orders_delta  is None
    assert result.aov_delta     is None


# ---------------------------------------------------------------------------
# MoM delta — two months present
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_mom_delta_with_two_months(fake_supabase):
    """
    Feb: 1 order × $100  → rev=100, orders=1, aov=100
    Jan: 1 order × $80   → rev=80,  orders=1, aov=80
    delta_revenue=+20, delta_orders=0, delta_aov=+20
    """
    rows = [
        make_sales_row(price=100, transaction_id="t1", timestamp="2024-02-15T12:00:00"),
        make_sales_row(price=80,  transaction_id="t2", timestamp="2024-01-15T12:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    assert result.revenue_delta == 20.0
    assert result.orders_delta  == 0.0
    assert result.aov_delta     == 20.0


@pytest.mark.asyncio
async def test_mom_delta_negative_when_revenue_drops(fake_supabase):
    """
    Feb: $50 (curr), Jan: $100 (prev) → revenue_delta = -50
    """
    rows = [
        make_sales_row(price=50,  transaction_id="t1", timestamp="2024-02-10T08:00:00"),
        make_sales_row(price=100, transaction_id="t2", timestamp="2024-01-10T08:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    assert result.revenue_delta == -50.0


@pytest.mark.asyncio
async def test_mom_delta_order_count_change(fake_supabase):
    """
    Feb: 2 orders, Jan: 1 order → orders_delta = +1
    """
    rows = [
        make_sales_row(price=10, transaction_id="t1", timestamp="2024-02-01T08:00:00"),
        make_sales_row(price=10, transaction_id="t2", timestamp="2024-02-02T08:00:00"),
        make_sales_row(price=10, transaction_id="t3", timestamp="2024-01-01T08:00:00"),
    ]
    client = fake_supabase(rows)
    result = await get_sales_summary(client, None, None)

    assert result.orders_delta == 1.0
