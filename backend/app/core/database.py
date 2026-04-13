"""
core/database.py — Supabase client singleton.

Uses the official supabase-py library (v2+).
The client is created once in the FastAPI lifespan and reused across
requests via dependency injection (Depends(get_supabase)).
"""
from __future__ import annotations

from supabase import AsyncClient, acreate_client

from app.core.config import get_settings

_client: AsyncClient | None = None


async def init_supabase() -> AsyncClient:
    """Create and cache the Supabase async client.

    Must be called once during FastAPI lifespan startup.
    """
    global _client
    settings = get_settings()
    _client = await acreate_client(
        str(settings.supabase_url),
        settings.supabase_anon_key,
    )
    return _client


async def close_supabase() -> None:
    """Close the Supabase client on application shutdown."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


def get_supabase() -> AsyncClient:
    """FastAPI dependency: return the active Supabase client.

    Raises
    ------
    RuntimeError
        If called before lifespan startup has run init_supabase().
    """
    if _client is None:
        raise RuntimeError(
            "Supabase client not initialized. "
            "Ensure init_supabase() is called in the app lifespan."
        )
    return _client
