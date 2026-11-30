"""Live DSA inspection endpoints for checking linked lists, trees, heap, hash table, and stack/queue state."""

from fastapi import APIRouter, Depends, Query

from dsa.circular_linked_list import CircularLinkedList
from dsa.hashing import CollisionStrategy
from models.schemas import CircularRotateRequest, DLLCursorMoveRequest, JosephusRequest
from routes.deps import get_engine
from services.venue_engine import VenueDSAEngine

router = APIRouter(prefix="/api/dsa", tags=["DSA Inspector"])


@router.get("/linked-list")
async def inspect_sll(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return {
        "singly_linked_list": state.history_sll.to_visual(),
        "sorted_ascending_finda": state.sorted_sll.to_visual(),
        "last_traces": state.last_traces,
    }


@router.get("/sorted-list")
async def inspect_sorted_sll(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.sorted_sll.to_visual()


@router.get("/dll")
async def inspect_dll(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.inspection_dll.to_visual()


@router.post("/dll/cursor")
async def move_dll_cursor(body: DLLCursorMoveRequest, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.move_dll_cursor(body.venue_id, body.direction)


@router.get("/circular")
async def inspect_circular(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.sections_cll.to_visual()


@router.post("/circular/rotate")
async def rotate_circular(body: CircularRotateRequest, engine: VenueDSAEngine = Depends(get_engine)):
    return await engine.rotate_circular(body.venue_id, body.action)


@router.post("/josephus")
async def run_josephus_demo(body: JosephusRequest):
    return CircularLinkedList.josephus_simulation(n=body.n, m=body.m)


@router.get("/stack")
async def inspect_stack(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.undo_stack.to_visual()


@router.get("/queue")
async def inspect_queue(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.waitlist_queue.to_visual()


@router.get("/bst")
async def inspect_bst(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.bst.to_visual()


@router.get("/bst/search")
async def search_bst(
    venue_id: int = Query(default=1, gt=0),
    key: str = Query(min_length=1),
    engine: VenueDSAEngine = Depends(get_engine),
):
    return await engine.search_bst(venue_id, key)


@router.get("/heap")
async def inspect_heap(
    venue_id: int = Query(default=1, gt=0),
    engine: VenueDSAEngine = Depends(get_engine),
):
    state = await engine.ensure_loaded(venue_id)
    return state.priority_heap.to_visual()


@router.get("/hash")
async def inspect_hash(
    venue_id: int = Query(default=1, gt=0),
    strategy: CollisionStrategy = Query(default="separate_chaining"),
    table_size: int = Query(default=13, ge=5, le=53),
    key: str | None = Query(default=None),
    engine: VenueDSAEngine = Depends(get_engine),
):
    return await engine.inspect_hash_table(
        venue_id=venue_id,
        strategy=strategy,
        table_size=table_size,
        key=key,
    )
