"""
tests/test_ops_service.py — Unit tests for ops_service.get_heatmap().
"""
from __future__ import annotations

import pytest

from app.services.ops_service import get_heatmap
from tests.conftest import make_sales_row


# ---------------------------------------------------------------------------
# Structure tests (no data needed)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_empty_data_returns_zero_matrix(fake_supabase):
    client = fake_supabase([])
    result = await get_heatmap(client, None, None)

    assert result.max_value == 0
    assert len(result.matrix) == 24
    assert all(len(row) == 7 for row in result.matrix)
    assert all(v == 0 for row in result.matrix for v in row)


@pytest.mark.asyncio
async def test_days_label_order(fake_supabase):
    client = fake_supabase([])
    result = await get_heatmap(client, None, None)
    assert result.days == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@pytest.mark.asyncio
async def test_hours_range(fake_supabase):
    client = fake_supabase([])
    result = await get_heatmap(client, None, None)
    assert result.hours == list(range(24))


# ---------------------------------------------------------------------------
# Counting / deduplication
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_two_distinct_transactions_in_same_cell_count_as_2(fake_supabase):
    rows = [
        make_sales_row(txn_hour=10, txn_dow=3, transaction_id="t1"),
        make_sales_row(txn_hour=10, txn_dow=3, transaction_id="t2"),
    ]
    client = fake_supabase(rows)
    result = await get_heatmap(client, None, None)
    # dow=3 (Wed) → index 2
    assert result.matrix[10][2] == 2
    assert result.max_value == 2


@pytest.mark.asyncio
async def test_duplicate_transaction_id_in_same_cell_counts_as_1(fake_supabase):
    """Multiple line items sharing the same transaction_id in one cell → 1 unique txn."""
    rows = [
        make_sales_row(txn_hour=10, txn_dow=3, transaction_id="t1"),
        make_sales_row(txn_hour=10, txn_dow=3, transaction_id="t1"),
    ]
    client = fake_supabase(rows)
    result = await get_heatmap(client, None, None)
    assert result.matrix[10][2] == 1


# ---------------------------------------------------------------------------
# Cell placement
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_cell_placement_sunday(fake_supabase):
    """dow=7 (Sun) must land at column index 6 (0-indexed)."""
    rows = [make_sales_row(txn_hour=5, txn_dow=7, transaction_id="t1")]
    client = fake_supabase(rows)
    result = await get_heatmap(client, None, None)
    assert result.matrix[5][6] == 1
    # All other cells remain zero
    flat = [result.matrix[h][d] for h in range(24) for d in range(7) if not (h == 5 and d == 6)]
    assert all(v == 0 for v in flat)


@pytest.mark.asyncio
async def test_cell_placement_monday(fake_supabase):
    """dow=1 (Mon) must land at column index 0."""
    rows = [make_sales_row(txn_hour=0, txn_dow=1, transaction_id="t1")]
    client = fake_supabase(rows)
    result = await get_heatmap(client, None, None)
    assert result.matrix[0][0] == 1


@pytest.mark.asyncio
async def test_transactions_in_different_cells_are_independent(fake_supabase):
    rows = [
        make_sales_row(txn_hour=8, txn_dow=1, transaction_id="t1"),
        make_sales_row(txn_hour=8, txn_dow=2, transaction_id="t2"),
        make_sales_row(txn_hour=9, txn_dow=1, transaction_id="t3"),
    ]
    client = fake_supabase(rows)
    result = await get_heatmap(client, None, None)
    assert result.matrix[8][0] == 1  # (hour=8, Mon)
    assert result.matrix[8][1] == 1  # (hour=8, Tue)
    assert result.matrix[9][0] == 1  # (hour=9, Mon)
    assert result.max_value == 1
