"""
main.py — FastAPI application factory.

Responsibilities:
  - Create the FastAPI instance with OpenAPI metadata
  - Configure CORS middleware
  - Register the lifespan context (Supabase init/teardown)
  - Mount all routers
  - Expose a /health liveness probe
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import close_supabase, init_supabase
from app.routers import customer, ops, product, sales, summary

settings = get_settings()

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan ─────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage startup and graceful shutdown."""
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    await init_supabase()
    logger.info("Supabase client ready")
    yield
    logger.info("Shutting down...")
    await close_supabase()
    logger.info("Supabase client closed")


# ── App factory ──────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # ── CORS ─────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────
    app.include_router(sales.router)
    app.include_router(summary.router)
    app.include_router(product.router)
    app.include_router(ops.router)
    app.include_router(customer.router)

    # ── Health probe ─────────────────────────────────────────
    @app.get("/health", tags=["Health"], include_in_schema=False)
    async def health() -> dict:
        return {"status": "ok", "version": settings.app_version}

    return app


app = create_app()
