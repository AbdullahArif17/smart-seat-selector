"""Waiting queue (Priority + FIFO tie-breaker) routes."""

from fastapi import APIRouter, Depends, Query

from models.schemas import WaitlistJoinRequest
from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/waitlist", tags=["Waitlist Queue (Priority)"])


@router.get("")
async def get_waitlist(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.waitlist_queue.to_visual()


@router.post("/join", status_code=201)
async def join_waitlist(body: WaitlistJoinRequest, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.join_waitlist(
        venue_id=body.venue_id,
        customer_id=body.customer_id,
        customer_name=body.customer_name,
        priority=body.priority,
    )
