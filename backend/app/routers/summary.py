"""
routers/summary.py — KPI summary endpoint.

GET /api/v1/sales-summary
  date_from / date_to are optional — omit both to query all available data.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from supabase import AsyncClient

from app.core.database import get_supabase
from app.schemas.analytics import SalesSummaryResponse
from app.services.summary_service import get_sales_summary

router = APIRouter(prefix="/api/v1", tags=["Summary"])


@router.get(
    "/sales-summary",
    response_model=SalesSummaryResponse,
    summary="KPI summary (revenue, orders, AOV + MoM deltas)",
)
async def sales_summary(
    date_from: Optional[date] = None,
    date_to:   Optional[date] = None,
    client: AsyncClient = Depends(get_supabase),
) -> SalesSummaryResponse:
    return await get_sales_summary(client, date_from, date_to)
