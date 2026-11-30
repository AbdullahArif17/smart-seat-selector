"""Sorting routes (Selection, Insertion, Bubble, Merge, Quick Sort with pass-by-pass dry runs)."""

from typing import Literal

from fastapi import APIRouter, Depends, Query

from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/sort", tags=["Sorting"])


@router.get("")
async def sort_records(
    venue_id: int = Query(default=1, gt=0),
    by: Literal["seat_code", "customer_name", "customer_id", "row_col", "priority", "booked_at"] = Query(
        default="seat_code"
    ),
    order: Literal["asc", "desc"] = Query(default="asc"),
    algorithm: Literal["selection", "insertion", "bubble", "merge", "quick"] = Query(
        default="selection"
    ),
    engine: VenueDSAEngine = Depends(get_engine),
):
    return await engine.sort_bookings(
        venue_id=venue_id,
        by=by,
        order=order,
        algorithm=algorithm,
    )
