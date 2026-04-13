"""
routers/customer.py — Customer analytics endpoints.

GET /api/v1/customer/summary  — retention metrics + new vs returning revenue
GET /api/v1/customer/churn    — churned regulars list
GET /api/v1/customer/rfm      — RFM segmentation + VIP data
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from supabase import AsyncClient

from app.core.database import get_supabase
from app.schemas.analytics import ChurnListResponse, CustomerSummaryResponse, RfmResponse
from app.services.customer_service import get_churn_list, get_customer_summary, get_rfm

router = APIRouter(prefix="/api/v1/customer", tags=["Customer"])


@router.get(
    "/summary",
    response_model=CustomerSummaryResponse,
    summary="Retention metrics: total members, repeat rate, new vs returning revenue",
)
async def customer_summary(
    date_from: Optional[date] = None,
    date_to:   Optional[date] = None,
    client: AsyncClient = Depends(get_supabase),
) -> CustomerSummaryResponse:
    return await get_customer_summary(client, date_from, date_to)


@router.get(
    "/churn",
    response_model=ChurnListResponse,
    summary="Former regulars who haven't visited within threshold_days",
)
async def churn_list(
    date_from:      Optional[date] = None,
    date_to:        Optional[date] = None,
    threshold_days: int = 90,
    client: AsyncClient = Depends(get_supabase),
) -> ChurnListResponse:
    return await get_churn_list(client, threshold_days, date_from, date_to)


@router.get(
    "/rfm",
    response_model=RfmResponse,
    summary="RFM segmentation, VIP customer list, and VIP favorite items",
)
async def rfm(
    date_from: Optional[date] = None,
    date_to:   Optional[date] = None,
    client: AsyncClient = Depends(get_supabase),
) -> RfmResponse:
    return await get_rfm(client, date_from, date_to)
