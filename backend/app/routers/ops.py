"""
routers/ops.py — Operations analytics endpoints.

GET /api/v1/ops/heatmap
  date_from / date_to are optional — omit both to query all available data.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from supabase import AsyncClient

from app.core.database import get_supabase
from app.schemas.analytics import HeatmapResponse
from app.services.ops_service import get_heatmap

router = APIRouter(prefix="/api/v1/ops", tags=["Ops"])


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    summary="24×7 busy-times heatmap (unique orders per hour × weekday)",
)
async def heatmap(
    date_from: Optional[date] = None,
    date_to:   Optional[date] = None,
    client: AsyncClient = Depends(get_supabase),
) -> HeatmapResponse:
    return await get_heatmap(client, date_from, date_to)
