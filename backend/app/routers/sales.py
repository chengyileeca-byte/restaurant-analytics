"""
routers/sales.py — Data ingestion endpoint.

POST /api/v1/upload-sales
  Accept: multipart/form-data  (field name: "file")
  Return: UploadResponse JSON
"""
from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from supabase import AsyncClient

from app.core.config import get_settings
from app.core.database import get_supabase
from app.schemas.sales import UploadResponse
from app.services.sales_service import process_sales_upload

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/v1", tags=["Sales"])

_ACCEPTED_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/octet-stream",  # some browsers send this for .csv files
}


@router.post(
    "/upload-sales",
    response_model=UploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload POS sales CSV",
    description=(
        "Accept a Square POS Item Sales Report CSV, run the full "
        "9-step cleaning pipeline, and upsert records into Supabase. "
        "Re-uploading the same CSV is idempotent — duplicate rows are "
        "silently skipped (ON CONFLICT DO NOTHING)."
    ),
)
async def upload_sales(
    file: Annotated[UploadFile, File(description="POS Item Sales Report (.csv)")],
    client: AsyncClient = Depends(get_supabase),
) -> UploadResponse:
    """Upload and ingest a POS sales CSV file."""

    # ── Validate file type ────────────────────────────────────
    filename = file.filename or ""
    if (
        file.content_type not in _ACCEPTED_CONTENT_TYPES
        and not filename.lower().endswith(".csv")
    ):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only CSV files are accepted.",
        )

    # ── Read file bytes (enforce size limit) ─────────────────
    # Read one byte beyond the limit to detect over-sized files cleanly.
    file_bytes = await file.read(settings.max_upload_bytes + 1)
    if len(file_bytes) > settings.max_upload_bytes:
        limit_mb = settings.max_upload_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {limit_mb} MB size limit.",
        )

    logger.info("Received upload: %s (%d bytes)", filename, len(file_bytes))

    try:
        result = await process_sales_upload(
            file_bytes=file_bytes,
            filename=filename or "unknown.csv",
            client=client,
        )
    except Exception as exc:
        logger.exception("Upload processing failed for %s", filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {exc}",
        ) from exc

    return result
