"""
Neon PostgreSQL connection management using asyncpg.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import asyncpg
from dotenv import load_dotenv

logger = logging.getLogger("smart_seat_selector.db")

BASE_DIR = Path(__file__).resolve().parent.parent
# Load backend/.env first, then project-root .env if present
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
_PLACEHOLDER_MARKERS = ("username:password@ep-xxxxx", "ep-xxxxx.region.aws.neon.tech")


def _is_truthy(val: str | None) -> bool:
    return (val or "").strip().lower() in ("1", "true", "yes", "on")


def get_database_url() -> str | None:
    """Return configured DATABASE_URL (or POSTGRES_URL) normalized for asyncpg, else None."""
    raw = (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "").strip()
    if not raw:
        return None
    if any(marker in raw for marker in _PLACEHOLDER_MARKERS):
        return None
    if raw.startswith("postgresql+asyncpg://"):
        raw = "postgresql://" + raw[len("postgresql+asyncpg://") :]
    elif raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://") :]

    # Strip libpq-only query params like channel_binding that asyncpg forwards as startup GUCs
    parts = urlsplit(raw)
    if parts.query:
        filtered = [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k.lower() != "channel_binding"
        ]
        raw = urlunsplit(parts._replace(query=urlencode(filtered)))
    return raw


def _ssl_setting(url: str) -> str | bool:
    if "localhost" in url or "127.0.0.1" in url or "sslmode=disable" in url:
        return "prefer"
    return "require"


async def create_db_pool() -> asyncpg.Pool | None:
    """Create and return an asyncpg connection pool for Neon, or None if unconfigured."""
    url = get_database_url()
    if not url:
        if _is_truthy(os.getenv("REQUIRE_DATABASE")):
            raise RuntimeError(
                "REQUIRE_DATABASE is enabled, but DATABASE_URL is missing or uses placeholder values."
            )
        logger.warning(
            "DATABASE_URL is not configured (or still uses placeholder values). "
            "Running in IN-MEMORY DEMO mode; data will not persist across restarts."
        )
        return None

    pool = await asyncpg.create_pool(
        dsn=url,
        min_size=1,
        max_size=10,
        ssl=_ssl_setting(url),
        timeout=15.0,
        command_timeout=30.0,
        # Recycle idle connections before Neon's 5-minute auto-suspend closes them
        max_inactive_connection_lifetime=240.0,
    )
    logger.info("Connected to Neon PostgreSQL connection pool.")
    return pool


async def run_schema_migration(pool: asyncpg.Pool) -> None:
    """Execute schema.sql idempotently against the connected Neon PostgreSQL database."""
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    async with pool.acquire() as conn:
        await conn.execute(sql)
    logger.info("Schema initialization & venue preset seeding complete.")


async def ensure_schema_initialized(pool: asyncpg.Pool) -> None:
    """
    Fast startup schema check: skips full schema.sql execution on warm/repeated
    cold starts once tables exist, unless AUTO_MIGRATE=true is set.
    """
    force_migrate = _is_truthy(os.getenv("AUTO_MIGRATE"))
    if not force_migrate:
        async with pool.acquire() as conn:
            venues_table = await conn.fetchval("SELECT to_regclass('public.venues')")
            if venues_table is not None:
                venue_count = await conn.fetchval("SELECT COUNT(*) FROM venues")
                if venue_count and int(venue_count) > 0:
                    logger.info("Existing Neon PostgreSQL schema verified (%s venue(s)).", venue_count)
                    return

    await run_schema_migration(pool)


async def init_db() -> None:
    """Standalone helper to initialize the Neon schema from CLI or startup."""
    pool = await create_db_pool()
    if pool is None:
        raise RuntimeError(
            "Cannot run init_db(): DATABASE_URL is missing or placeholder in .env."
        )
    try:
        await run_schema_migration(pool)
    finally:
        await pool.close()
