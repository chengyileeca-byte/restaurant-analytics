"""
routers/product.py — Product analytics endpoints.

GET /api/v1/product/menu-engineering
  date_from / date_to are optional — omit both to query all available data.
"""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from supabase import AsyncClient

from app.core.database import get_supabase
from app.schemas.analytics import MenuEngineeringResponse
from app.services.product_service import get_menu_engineering

router = APIRouter(prefix="/api/v1/product", tags=["Product"])

_VALID_DISH_TYPES = {"Main", "Side", "Drink", "Other"}


@router.get(
    "/menu-engineering",
    response_model=MenuEngineeringResponse,
    summary="Menu Engineering 4-quadrant (Star / Plowhorse / Puzzle / Dog)",
)
async def menu_engineering(
    dish_type: Optional[List[str]] = Query(
        default=None,
        description="Filter by dish type(s). Defaults to Main + Side.",
    ),
    date_from: Optional[date] = None,
    date_to:   Optional[date] = None,
    client: AsyncClient = Depends(get_supabase),
) -> MenuEngineeringResponse:
    # Sanitise dish_type values
    if dish_type:
        dish_type = [d for d in dish_type if d in _VALID_DISH_TYPES] or None

    return await get_menu_engineering(client, date_from, date_to, dish_type)
