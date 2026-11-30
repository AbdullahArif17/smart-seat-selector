"""FastAPI dependency helpers for accessing VenueDSAEngine."""

from fastapi import Request

from services.venue_engine import VenueDSAEngine


def get_engine(request: Request) -> VenueDSAEngine:
    return request.app.state.engine
