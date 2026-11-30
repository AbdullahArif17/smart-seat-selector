"""
Smart Seat Selector — FastAPI Application Entry Point.
CSC-102 Data Structures & Algorithms (Dr. Syeda Nazia Ashraf)
"""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from db.connection import create_db_pool, ensure_schema_initialized
from db.repository import MemoryRepository, PostgresRepository
from routes import bookings, dsa_inspect, search, sort, undo, venues, waitlist
from services.venue_engine import VenueDSAEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("smart_seat_selector")


async def ensure_app_initialized(app: FastAPI) -> None:
    """Idempotently initialize Neon PostgreSQL pool, schema, and DSA engine."""
    if getattr(app.state, "engine", None) is not None:
        return

    init_lock: asyncio.Lock | None = getattr(app.state, "init_lock", None)
    if init_lock is None:
        init_lock = asyncio.Lock()
        app.state.init_lock = init_lock

    async with init_lock:
        if getattr(app.state, "engine", None) is not None:
            return
        pool = await create_db_pool()
        if pool is not None:
            await ensure_schema_initialized(pool)
            repo = PostgresRepository(pool)
        else:
            repo = MemoryRepository()

        engine = VenueDSAEngine(repo)
        if engine.sync_mode == "cached":
            await engine.initialize_all()

        app.state.pool = pool
        app.state.repo = repo
        app.state.engine = engine
        logger.info(
            "Smart Seat Selector backend initialized (storage_mode=%s, sync_mode=%s)",
            repo.storage_mode,
            engine.sync_mode,
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize Neon PostgreSQL pool (or demo fallback) and warm DSA ADTs."""
    await ensure_app_initialized(app)
    try:
        yield
    finally:
        pool = getattr(app.state, "pool", None)
        if pool is not None:
            await pool.close()
            logger.info("Closed Neon PostgreSQL connection pool.")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Smart Seat Selector API",
        description=(
            "Full-stack seat booking & availability API powered by CSC-102 Data Structures "
            "(2D Matrix, Singly/Doubly/Circular Linked Lists, Stack, Queue, Linear/Binary Search, "
            "Selection/Bubble Sort) with Neon PostgreSQL persistence."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    origins_raw = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3010,http://127.0.0.1:3010",
    )
    allowed_origins = [o.strip().rstrip("/") for o in origins_raw.split(",") if o.strip()]

    origin_regex = (os.getenv("ALLOWED_ORIGIN_REGEX") or "").strip() or None
    if origin_regex is None and os.getenv("ALLOW_VERCEL_PREVIEWS", "").strip().lower() in (
        "1",
        "true",
        "yes",
    ):
        origin_regex = r"https://.*\.vercel\.app"

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_origin_regex=origin_regex,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(venues.router)
    app.include_router(bookings.router)
    app.include_router(waitlist.router)
    app.include_router(undo.router)
    app.include_router(search.router)
    app.include_router(sort.router)
    app.include_router(dsa_inspect.router)

    @app.get("/api/health", tags=["Health"])
    async def health():
        await ensure_app_initialized(app)
        db_ok = True
        if app.state.pool is not None:
            try:
                async with app.state.pool.acquire() as conn:
                    await conn.fetchval("SELECT 1")
            except Exception as exc:
                logger.error("Health check DB ping failed: %s", exc)
                db_ok = False

        payload = {
            "status": "ok" if db_ok else "degraded",
            "storage_mode": app.state.repo.storage_mode,
            "sync_mode": app.state.engine.sync_mode,
            "database_connected": app.state.pool is not None and db_ok,
        }
        return JSONResponse(status_code=200 if db_ok else 503, content=payload)

    return app


app = create_app()
