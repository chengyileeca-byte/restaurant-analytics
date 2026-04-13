"""
services/sales_service.py — Upload orchestration service.

Single responsibility: coordinate the full upload pipeline.
  1. Create an audit record in upload_batches (status=processing)
  2. Stream-read the CSV in chunks
  3. Run the cleaning pipeline on each chunk
  4. Validate each cleaned row with Pydantic (SalesRow)
  5. Batch-upsert valid rows to Supabase with idempotency
  6. Update the audit record (status=done / failed)
  7. Return a structured UploadResponse

No business logic lives here — cleaning is in csv_cleaner.py,
schema validation is in schemas/sales.py.
"""
from __future__ import annotations

import logging
import time
import uuid
from typing import List, Tuple

import pandas as pd
from pydantic import ValidationError
from supabase import AsyncClient

from app.core.config import get_settings
from app.schemas.sales import (
    SalesRow,
    UploadError,
    UploadResponse,
    sales_row_to_db_dict,
)
from app.utils.csv_cleaner import CleaningResult, load_csv_chunked, run_pipeline

logger = logging.getLogger(__name__)
settings = get_settings()


# ────────────────────────────────────────────────────────────
# Row → Pydantic validation
# ────────────────────────────────────────────────────────────

def _row_to_sales_row(
    row: pd.Series,
    row_index: int,
) -> Tuple[SalesRow | None, UploadError | None]:
    """Attempt to construct a validated SalesRow from a DataFrame row.

    Returns
    -------
    (SalesRow, None)  on success
    (None, UploadError) on validation failure
    """
    try:
        record = SalesRow(
            transaction_id=str(row["Transaction_ID"]),
            payment_id=str(row.get("Payment ID", "") or ""),
            item_name=str(row["Item_Name"]),
            category_name=str(row.get("Category", "Unknown")),
            dish_type=str(row.get("Dish_Type", "Other")),
            price_point=str(row.get("Price Point Name", "") or ""),
            price=float(row["Price"]),
            qty=float(row.get("Qty", 1)),
            cost=float(row.get("Cost", float(row["Price"]) * 0.4)),
            tax=str(row.get("Tax", "") or ""),
            user_id=str(row.get("User_ID", "Unknown_Guest")),
            card_brand=str(row.get("Card Brand", "") or ""),
            pan_suffix=str(row.get("PAN Suffix", "") or ""),
            timestamp=row["Timestamp"],
        )
        return record, None
    except (ValidationError, KeyError, ValueError, TypeError) as exc:
        return None, UploadError(
            row_index=row_index,
            message=str(exc),
        )


# ────────────────────────────────────────────────────────────
# Supabase batch upsert
# ────────────────────────────────────────────────────────────

async def _upsert_batch(
    client: AsyncClient,
    rows: List[dict],
) -> Tuple[int, int]:
    """Upsert a batch of row dicts into the `sales` table.

    Conflict target: (transaction_id, item_name)
    On conflict: DO NOTHING (idempotent re-uploads)

    Returns
    -------
    (inserted, skipped)
        `inserted` = rows returned by Supabase (new rows only).
        `skipped`  = rows in batch that already existed.
    """
    if not rows:
        return 0, 0

    response = (
        await client.table("sales")
        .upsert(rows, on_conflict="transaction_id,item_name", ignore_duplicates=True)
        .execute()
    )

    inserted = len(response.data) if response.data else 0
    skipped = len(rows) - inserted
    return inserted, skipped


# ────────────────────────────────────────────────────────────
# Main service entry point
# ────────────────────────────────────────────────────────────

async def process_sales_upload(
    file_bytes: bytes,
    filename: str,
    client: AsyncClient,
) -> UploadResponse:
    """Full upload pipeline: parse → clean → validate → upsert → respond.

    Parameters
    ----------
    file_bytes:
        Raw bytes of the uploaded CSV file.
    filename:
        Original filename, stored in the audit table.
    client:
        Supabase async client (injected via FastAPI Depends).

    Returns
    -------
    UploadResponse
        Structured result with row counts and any per-row errors.
    """
    start_time = time.monotonic()
    batch_id = str(uuid.uuid4())
    total_in_file = 0
    total_inserted = 0
    total_skipped = 0
    all_errors: List[UploadError] = []
    global_row_idx = 0

    # ── Chunk-iterate through CSV — collect all valid rows first ─
    all_valid_rows: List[dict] = []
    for chunk_df in load_csv_chunked(file_bytes, chunk_size=settings.csv_chunk_size):
        result: CleaningResult = run_pipeline(chunk_df)
        total_in_file += result.rows_in

        logger.debug(
            "Chunk processed: %d in / %d out (%d blacklisted, %d zero-price)",
            result.rows_in, result.rows_out,
            result.rows_blacklisted, result.rows_zero_price,
        )

        # Validate each cleaned row with Pydantic
        for _, row in result.df.iterrows():
            sales_row, err = _row_to_sales_row(row, row_index=global_row_idx)
            global_row_idx += 1
            if err:
                all_errors.append(err)
                total_skipped += 1
            else:
                all_valid_rows.append(sales_row_to_db_dict(sales_row, batch_id))

    # ── Aggregate duplicate (transaction_id, item_name) across all chunks ─
    # Same item ordered multiple times in one transaction appears as N rows
    # with qty=1 each. We sum qty/revenue/cost so no data is lost on upsert.
    agg: dict[tuple, dict] = {}
    for row in all_valid_rows:
        key = (row["transaction_id"], row["item_name"])
        if key not in agg:
            agg[key] = dict(row)
        else:
            agg[key]["qty"]  += row["qty"]
            agg[key]["cost"] += row["cost"]
    valid_rows: List[dict] = list(agg.values())

    logger.info(
        "Aggregated %d raw rows → %d unique (transaction, item) pairs",
        len(all_valid_rows), len(valid_rows),
    )

    # ── Sub-batch upsert (avoids hitting Supabase row limits) ────
    for batch_start in range(0, len(valid_rows), settings.upsert_batch_size):
        sub_batch = valid_rows[batch_start: batch_start + settings.upsert_batch_size]
        inserted, skipped = await _upsert_batch(client, sub_batch)
        total_inserted += inserted
        total_skipped += skipped

    # ── Write audit record once — after all data is inserted ─
    # Schema: id (uuid), uploaded_at (auto), records_inserted (int), file_name (text)
    await client.table("upload_batches").insert({
        "id":               batch_id,
        "records_inserted": total_inserted,
        "file_name":        filename,
    }).execute()

    duration_ms = (time.monotonic() - start_time) * 1000
    logger.info(
        "Batch %s done: %d/%d inserted, %d skipped, %d errors (%.1f ms)",
        batch_id, total_inserted, total_in_file,
        total_skipped, len(all_errors), duration_ms,
    )

    return UploadResponse(
        success=True,
        batch_id=batch_id,
        rows_in_file=total_in_file,
        rows_uploaded=total_inserted,
        rows_skipped=total_skipped,
        errors=all_errors,
        duration_ms=round(duration_ms, 1),
    )
