"""Searching routes (Linear Search, Binary Search, Unsorted SLL, SRCHSL Descending)."""

from typing import Literal

from fastapi import APIRouter, Depends, Query

from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/search", tags=["Searching"])


@router.get("")
async def search_records(
    venue_id: int = Query(default=1, gt=0),
    query: str = Query(min_length=1),
    type: Literal["seat_code", "customer_name", "customer_id"] = Query(default="seat_code"),
    algorithm: Literal["linear", "binary", "sll_unsorted", "srchsl_descending"] = Query(
        default="linear"
    ),
    partial: bool = Query(default=True),
    engine: VenueDSAEngine = Depends(get_engine),
):
    return await engine.search_bookings(
        venue_id=venue_id,
        query=query,
        field=type,
        algorithm=algorithm,
        partial=partial,
    )
