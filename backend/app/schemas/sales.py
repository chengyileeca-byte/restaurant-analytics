"""
schemas/sales.py — Pydantic v2 request/response models for the sales pipeline.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

# dish_type is stored as plain text in DB (no CHECK constraint), so we accept any string
DishType = str


# ────────────────────────────────────────────────────────────
# Internal row model — output of csv_cleaner pipeline
# ────────────────────────────────────────────────────────────

class SalesRow(BaseModel):
    """One cleaned line-item row, validated and ready for DB insertion.

    Frozen so instances can be used safely in sets/dicts.
    """
    model_config = {"frozen": True}

    # POS identifiers
    transaction_id: str
    payment_id: Optional[str] = None

    # Item
    item_name: str
    category_name: str
    dish_type: DishType
    price_point: Optional[str] = None

    # Financials
    price: float = Field(..., ge=0)   # allow $0 (complimentary items)
    qty: float = Field(..., ge=0)
    cost: float

    # Customer identity
    user_id: str = "Unknown_Guest"
    card_brand: Optional[str] = None
    pan_suffix: Optional[str] = None

    # Time
    timestamp: datetime
    tax: Optional[str] = None

    @model_validator(mode="after")
    def coerce_optional_strings(self) -> "SalesRow":
        """Convert empty strings to None for optional text fields."""
        # Pydantic v2 frozen models require object.__setattr__ for post-init mutation
        for field in ("payment_id", "price_point", "card_brand", "pan_suffix", "tax"):
            val = getattr(self, field)
            if val == "":
                object.__setattr__(self, field, None)
        return self


# ────────────────────────────────────────────────────────────
# API response schemas
# ────────────────────────────────────────────────────────────

class UploadError(BaseModel):
    """Describes a single row-level validation or parsing failure."""
    row_index: Optional[int] = None
    field: Optional[str] = None
    message: str


class UploadResponse(BaseModel):
    """Returned by POST /api/v1/upload-sales."""
    success: bool
    batch_id: UUID
    rows_in_file: int
    rows_uploaded: int
    rows_skipped: int
    errors: List[UploadError] = []
    duration_ms: float


# ────────────────────────────────────────────────────────────
# DB insertion helper
# ────────────────────────────────────────────────────────────

def sales_row_to_db_dict(row: SalesRow, batch_id: str) -> dict:
    """Map a validated SalesRow to a flat dict matching the `sales` table schema.

    Excludes computed/generated columns (revenue, txn_date, txn_hour, txn_dow)
    because PostgreSQL generates those automatically.
    """
    return {
        "transaction_id":  row.transaction_id,
        "payment_id":      row.payment_id,
        "item_name":       row.item_name,
        "category_name":   row.category_name,
        "dish_type":       row.dish_type,
        "price_point":     row.price_point,
        "price":           row.price,
        "qty":             row.qty,
        "cost":            row.cost,
        "tax":             row.tax,
        "user_id":         row.user_id,
        "card_brand":      row.card_brand,
        "pan_suffix":      row.pan_suffix,
        # ISO 8601 string — Supabase/PostgREST handles the TIMESTAMPTZ cast
        "timestamp":       row.timestamp.isoformat(),
        "upload_batch_id": batch_id,
    }
