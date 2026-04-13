"""
tests/test_product_service.py — Unit tests for product_service.
Covers _classify_quadrant (pure function) and get_menu_engineering.
"""
from __future__ import annotations

import pytest

from app.services.product_service import _classify_quadrant, get_menu_engineering
from tests.conftest import make_sales_row


# ---------------------------------------------------------------------------
# _classify_quadrant — pure function, no I/O
# ---------------------------------------------------------------------------

def test_classify_star():
    """High volume AND high revenue → Star."""
    assert _classify_quadrant(volume=10, revenue=10, vol_median=5, rev_median=5) == "Star"


def test_classify_plowhorse():
    """High volume, low revenue → Plowhorse."""
    assert _classify_quadrant(volume=10, revenue=4, vol_median=5, rev_median=5) == "Plowhorse"


def test_classify_puzzle():
    """Low volume, high revenue → Puzzle."""
    assert _classify_quadrant(volume=4, revenue=10, vol_median=5, rev_median=5) == "Puzzle"


def test_classify_dog():
    """Low volume AND low revenue → Dog."""
    assert _classify_quadrant(volume=4, revenue=4, vol_median=5, rev_median=5) == "Dog"


def test_classify_at_median_boundary_is_star():
    """Values exactly equal to the median meet the >= condition → Star."""
    assert _classify_quadrant(volume=5, revenue=5, vol_median=5, rev_median=5) == "Star"


# ---------------------------------------------------------------------------
# get_menu_engineering — async service
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_empty_data_returns_empty_response(fake_supabase):
    client = fake_supabase([])
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])
    assert result.items == []
    assert result.vol_median == 0.0
    assert result.rev_median == 0.0


@pytest.mark.asyncio
async def test_four_items_one_per_quadrant(fake_supabase):
    """
    4 items with volumes [1,1,3,3] and revenues [1,3,1,3].
    median(volumes)=2, median(revenues)=2 → each item falls in a different quadrant.
    """
    rows = [
        make_sales_row(item_name="Star",      qty=3, revenue=3, dish_type="Main"),
        make_sales_row(item_name="Plowhorse", qty=3, revenue=1, dish_type="Main"),
        make_sales_row(item_name="Puzzle",    qty=1, revenue=3, dish_type="Main"),
        make_sales_row(item_name="Dog",       qty=1, revenue=1, dish_type="Main"),
    ]
    client = fake_supabase(rows)
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])

    by_name = {i.item_name: i.quadrant for i in result.items}
    assert by_name["Star"]      == "Star"
    assert by_name["Plowhorse"] == "Plowhorse"
    assert by_name["Puzzle"]    == "Puzzle"
    assert by_name["Dog"]       == "Dog"


@pytest.mark.asyncio
async def test_aggregates_multiple_rows_for_same_item(fake_supabase):
    """Multiple rows with the same item_name are summed into one entry."""
    rows = [
        make_sales_row(item_name="Burger", qty=2, revenue=20, dish_type="Main"),
        make_sales_row(item_name="Burger", qty=3, revenue=30, dish_type="Main"),
    ]
    client = fake_supabase(rows)
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])

    assert len(result.items) == 1
    assert result.items[0].volume  == 5.0
    assert result.items[0].revenue == 50.0


@pytest.mark.asyncio
async def test_filters_by_dish_types(fake_supabase):
    """Rows whose dish_type is not in the filter list must be excluded."""
    rows = [
        make_sales_row(item_name="Burger", qty=5, revenue=50, dish_type="Main"),
        make_sales_row(item_name="Cola",   qty=5, revenue=10, dish_type="Drink"),
    ]
    client = fake_supabase(rows)
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])

    names = [i.item_name for i in result.items]
    assert "Burger" in names
    assert "Cola" not in names


@pytest.mark.asyncio
async def test_zero_volume_items_are_filtered_out(fake_supabase):
    rows = [
        make_sales_row(item_name="GhostItem", qty=0,  revenue=0,  dish_type="Main"),
        make_sales_row(item_name="RealItem",  qty=5,  revenue=50, dish_type="Main"),
    ]
    client = fake_supabase(rows)
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])

    names = [i.item_name for i in result.items]
    assert "GhostItem" not in names
    assert "RealItem"  in names


@pytest.mark.asyncio
async def test_medians_computed_after_aggregation(fake_supabase):
    """
    Burger: 2 rows → aggregated vol=10, rev=100.
    Salad:  1 row  → vol=20, rev=200.
    After aggregation: vols=[10,20] → median=15; revs=[100,200] → median=150.
    """
    rows = [
        make_sales_row(item_name="Burger", qty=4,  revenue=40,  dish_type="Main"),
        make_sales_row(item_name="Burger", qty=6,  revenue=60,  dish_type="Main"),
        make_sales_row(item_name="Salad",  qty=20, revenue=200, dish_type="Main"),
    ]
    client = fake_supabase(rows)
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])

    assert result.vol_median == 15.0
    assert result.rev_median == 150.0


@pytest.mark.asyncio
async def test_all_zero_volume_returns_empty(fake_supabase):
    """If all items have zero volume after aggregation, return empty response."""
    rows = [
        make_sales_row(item_name="Ghost1", qty=0, revenue=0, dish_type="Main"),
        make_sales_row(item_name="Ghost2", qty=0, revenue=0, dish_type="Main"),
    ]
    client = fake_supabase(rows)
    result = await get_menu_engineering(client, None, None, dish_types=["Main"])
    assert result.items == []
    assert result.vol_median == 0.0
