"""Booking and cancellation routes."""

from fastapi import APIRouter, Depends

from models.schemas import BookingCreateRequest
from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


@router.post("", status_code=201)
async def create_booking(body: BookingCreateRequest, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.book_seat(
        venue_id=body.venue_id,
        customer_id=body.customer_id,
        customer_name=body.customer_name,
        row=body.row,
        col=body.col,
        seat_code=body.seat_code,
        priority=body.priority,
    )


@router.delete("/{booking_id}")
async def cancel_booking(booking_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.cancel_booking(booking_id)
