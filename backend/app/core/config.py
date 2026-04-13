"""
core/config.py — Application settings via pydantic-settings.
Reads from environment variables or .env file.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Supabase ─────────────────────────────────────────────
    supabase_url: AnyHttpUrl = Field(..., description="Supabase project URL")
    supabase_anon_key: str = Field(..., description="Supabase anon/service role key")

    # ── App ──────────────────────────────────────────────────
    app_name: str = "Restaurant Analytics API"
    app_version: str = "1.0.0"
    debug: bool = False

    # ── CORS ─────────────────────────────────────────────────
    allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8501"],
        description="Comma-separated list of allowed CORS origins",
    )

    # ── Upload limits ────────────────────────────────────────
    max_upload_bytes: int = 50 * 1024 * 1024  # 50 MB
    csv_chunk_size: int = 5_000               # rows per processing chunk
    upsert_batch_size: int = 500              # rows per Supabase upsert call

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, v: str | List[str]) -> List[str]:
        """Accept either a JSON list or a comma-separated string from .env."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()
