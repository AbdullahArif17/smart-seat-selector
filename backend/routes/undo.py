"""Undo Stack (LIFO) routes."""

from fastapi import APIRouter, Depends, Query

from models.schemas import UndoRequest
from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/undo", tags=["Undo Stack (LIFO)"])


@router.post("")
async def undo_last_action(body: UndoRequest, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.undo_last_action(body.venue_id)


@router.get("/stack")
async def get_undo_stack(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.undo_stack.to_visual()
