"""
tests/conftest.py — Shared fixtures and helpers for the backend test suite.
"""
from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# Fake Supabase client
# ---------------------------------------------------------------------------

class FakeQueryBuilder:
    """Minimal chainable query builder that filters rows in-memory."""

    def __init__(self, rows: list[dict]) -> None:
        self._rows = list(rows)
        self._filters: list[tuple] = []

    # --- chaining methods ---------------------------------------------------

    def select(self, *args, **kwargs) -> "FakeQueryBuilder":
        return self

    def in_(self, field: str, values) -> "FakeQueryBuilder":
        self._filters.append(("in", field, list(values)))
        return self

    def gte(self, field: str, value) -> "FakeQueryBuilder":
        self._filters.append(("gte", field, value))
        return self

    def lte(self, field: str, value) -> "FakeQueryBuilder":
        self._filters.append(("lte", field, value))
        return self

    # --- terminal method ----------------------------------------------------

    async def execute(self):
        rows = self._rows
        for op, field, value in self._filters:
            if op == "in":
                rows = [r for r in rows if r.get(field) in value]
            elif op == "gte":
                rows = [r for r in rows if r.get(field) >= value]
            elif op == "lte":
                rows = [r for r in rows if r.get(field) <= value]
        return _FakeResult(rows)


class _FakeResult:
    def __init__(self, data: list[dict]) -> None:
        self.data = data


class FakeSupabaseClient:
    """Drop-in stand-in for supabase.AsyncClient for unit tests."""

    def __init__(self, rows: list[dict]) -> None:
        self._rows = rows

    def table(self, name: str) -> FakeQueryBuilder:
        return FakeQueryBuilder(self._rows)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def fake_supabase():
    """Return a factory: call it with a list of row dicts to get a client."""

    def _factory(rows: list[dict] | None = None) -> FakeSupabaseClient:
        return FakeSupabaseClient(rows or [])

    return _factory


# ---------------------------------------------------------------------------
# Row builder
# ---------------------------------------------------------------------------

def make_sales_row(**overrides) -> dict:
    """Return a dict with sensible defaults for all fields used by services."""
    defaults: dict = {
        "item_name": "Burger",
        "qty": 1.0,
        "revenue": 10.0,
        "price": 10.0,
        "dish_type": "Main",
        "txn_hour": 12,
        "txn_dow": 1,          # 1 = Mon
        "transaction_id": "txn-001",
        "txn_date": "2024-01-15",
        "timestamp": "2024-01-15T12:00:00",
    }
    defaults.update(overrides)
    return defaults
