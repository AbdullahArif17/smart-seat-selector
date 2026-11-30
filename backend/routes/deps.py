"""FastAPI dependency helpers for accessing VenueDSAEngine."""

from fastapi import Request

from services.venue_engine import VenueDSAEngine


async def get_engine(request: Request) -> VenueDSAEngine:
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        from main import ensure_app_initialized

        await ensure_app_initialized(request.app)
        engine = request.app.state.engine
    return engine
