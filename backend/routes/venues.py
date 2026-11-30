"""Venue routes: presets, custom venue creation, 2-D SeatMatrix grid, and viva demo actions."""

from fastapi import APIRouter, Depends

from models.schemas import VenueCreateRequest
from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/venues", tags=["Venues"])


@router.get("")
async def list_venues(engine: VenueDSAEngine = Depends(get_engine)):
    return {"venues": await engine.list_venues(), "storage_mode": engine.repo.storage_mode}


@router.post("", status_code=201)
async def create_venue(body: VenueCreateRequest, engine: VenueDSAEngine = Depends(get_engine)):
    venue = await engine.create_venue(
        name=body.name,
        venue_type=body.venue_type,
        total_rows=body.total_rows,
        total_cols=body.total_cols,
        description=body.description,
    )
    return {"venue": venue}


@router.get("/{venue_id}")
async def get_venue_bundle(venue_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.get_venue_bundle(venue_id)


@router.get("/{venue_id}/grid")
async def get_venue_grid(venue_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    state = await engine.ensure_loaded(venue_id)
    return {
        "venue": state.venue,
        "matrix": state.matrix.get_snapshot(),
        "busiest_row": state.matrix.find_busiest_row(),
    }


@router.get("/{venue_id}/available-seat")
async def find_next_available_seat(venue_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    state = await engine.ensure_loaded(venue_id)
    return state.matrix.find_first_available_seat()


@router.post("/{venue_id}/demo/seed")
async def demo_seed_bookings(venue_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.seed_sample_bookings(venue_id)


@router.post("/{venue_id}/demo/fill")
async def demo_fill_venue(venue_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.fill_remaining_seats(venue_id)


@router.post("/{venue_id}/reset")
async def reset_venue(venue_id: int, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.reset_venue(venue_id)
