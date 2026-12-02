"""End-to-end integration tests for FastAPI routes + DSA engine + persistence reload."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db.repository import MemoryRepository
from main import create_app
from services.venue_engine import VenueDSAEngine


@pytest.fixture
def client():
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def test_full_booking_waitlist_cancel_undo_and_restart_reload(client: TestClient):
    # 1. Health & Presets
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    venues = client.get("/api/venues").json()["venues"]
    assert len(venues) == 3

    # 2. Create small custom 2x2 venue for clean full-hall waitlist test
    cv = client.post(
        "/api/venues",
        json={
            "name": "Lab Mini Hall",
            "venue_type": "custom",
            "total_rows": 2,
            "total_cols": 2,
            "description": "2x2 test venue",
        },
    )
    assert cv.status_code == 201
    vid = cv.json()["venue"]["id"]

    # 3. Book seat A1
    b1 = client.post(
        "/api/bookings",
        json={
            "venue_id": vid,
            "customer_id": "CSC-045",
            "customer_name": "Abdullah",
            "row": 0,
            "col": 0,
            "priority": 3,
        },
    )
    assert b1.status_code == 201
    b1_id = b1.json()["booking"]["booking_id"]
    assert len(b1.json()["traces"]) == 7

    # Duplicate seat rejected
    dup_seat = client.post(
        "/api/bookings",
        json={
            "venue_id": vid,
            "customer_id": "CSC-099",
            "customer_name": "Sara",
            "row": 0,
            "col": 0,
        },
    )
    assert dup_seat.status_code == 409

    # Duplicate active customer rejected
    dup_cust = client.post(
        "/api/bookings",
        json={
            "venue_id": vid,
            "customer_id": "CSC-045",
            "customer_name": "Abdullah",
            "row": 0,
            "col": 1,
        },
    )
    assert dup_cust.status_code == 409

    # Waitlist rejected while seats are still available
    early_wait = client.post(
        "/api/waitlist/join",
        json={"venue_id": vid, "customer_id": "W-1", "customer_name": "Wait One"},
    )
    assert early_wait.status_code == 400

    # Fill remaining 3 seats (A2, B1, B2)
    for cid, name, r, c in [
        ("CSC-012", "Ayesha", 0, 1),
        ("CSC-088", "Hamza", 1, 0),
        ("CSC-031", "Zainab", 1, 1),
    ]:
        res = client.post(
            "/api/bookings",
            json={"venue_id": vid, "customer_id": cid, "customer_name": name, "row": r, "col": c},
        )
        assert res.status_code == 201

    # Now venue is 100% full -> join FIFO waitlist with two customers
    w1 = client.post(
        "/api/waitlist/join",
        json={"venue_id": vid, "customer_id": "W-1", "customer_name": "Omar", "priority": 2},
    )
    assert w1.status_code == 201
    assert w1.json()["waitlist_entry"]["position"] == 1

    w2 = client.post(
        "/api/waitlist/join",
        json={"venue_id": vid, "customer_id": "W-2", "customer_name": "Bilal", "priority": 1},
    )
    assert w2.status_code == 201
    assert w2.json()["waitlist_entry"]["position"] == 2

    # 4. Cancel A1 -> FIFO auto-assigns A1 to W-1 (Omar)!
    cancel_res = client.delete(f"/api/bookings/{b1_id}")
    assert cancel_res.status_code == 200
    body = cancel_res.json()
    assert body["auto_assigned_booking"]["customer_id"] == "W-1"
    assert body["auto_assigned_booking"]["seat_code"] == "A1"
    assert body["bundle"]["waitlist"]["size"] == 1  # W-2 now at front

    # 5. Search & Sort routes
    search_lin = client.get(f"/api/search?venue_id={vid}&query=Omar&type=customer_name&algorithm=linear")
    assert search_lin.status_code == 200
    assert search_lin.json()["found"] is True

    search_bin = client.get(f"/api/search?venue_id={vid}&query=B2&type=seat_code&algorithm=binary")
    assert search_bin.status_code == 200
    assert search_bin.json()["found"] is True

    search_srchsl = client.get(
        f"/api/search?venue_id={vid}&query=A1&type=seat_code&algorithm=srchsl_descending"
    )
    assert search_srchsl.status_code == 200
    assert search_srchsl.json()["found"] is True

    sort_sel = client.get(f"/api/sort?venue_id={vid}&by=seat_code&order=asc&algorithm=selection")
    assert sort_sel.status_code == 200
    assert [r["seat_code"] for r in sort_sel.json()["sorted"]] == ["A1", "A2", "B1", "B2"]

    for algo in ("insertion", "bubble", "merge", "quick"):
        sort_res = client.get(f"/api/sort?venue_id={vid}&by=seat_code&order=asc&algorithm={algo}")
        assert sort_res.status_code == 200
        assert [r["seat_code"] for r in sort_res.json()["sorted"]] == ["A1", "A2", "B1", "B2"]

    sort_bub = client.get(f"/api/sort?venue_id={vid}&by=customer_name&order=desc&algorithm=bubble")
    assert sort_bub.status_code == 200
    assert len(sort_bub.json()["sorted"]) == 4

    # BST, Max-Heap, and Hash Table inspector endpoints (Lectures 5-11)
    bst_view = client.get(f"/api/dsa/bst?venue_id={vid}")
    assert bst_view.status_code == 200
    assert bst_view.json()["size"] == 4
    assert len(bst_view.json()["inorder"]) == 4

    bst_hit = client.get(f"/api/dsa/bst/search?venue_id={vid}&key=CSC-012")
    assert bst_hit.status_code == 200
    assert bst_hit.json()["found"] is True

    heap_view = client.get(f"/api/dsa/heap?venue_id={vid}")
    assert heap_view.status_code == 200
    assert heap_view.json()["size"] == 4

    hash_view = client.get(
        f"/api/dsa/hash?venue_id={vid}&strategy=linear_probing&key=CSC-012"
    )
    assert hash_view.status_code == 200
    assert hash_view.json()["hash_table"]["count"] == 4
    assert hash_view.json()["lookup"]["found"] is True

    # 6. DLL Cursor & Circular Rotation & Josephus
    dll_move = client.post("/api/dsa/dll/cursor", json={"venue_id": vid, "direction": "head"})
    assert dll_move.status_code == 200
    assert dll_move.json()["moved"] is True

    rot1 = client.post("/api/dsa/circular/rotate", json={"venue_id": vid, "action": "rotate"})
    assert rot1.status_code == 200
    rot2 = client.post("/api/dsa/circular/rotate", json={"venue_id": vid, "action": "rotate"})
    assert rot2.json()["wrapped_around"] is True

    jos = client.post("/api/dsa/josephus", json={"n": 10, "m": 3})
    assert jos.status_code == 200
    assert jos.json()["survivor"] == 5

    # 7. Undo last action (reverses cancel_and_assign -> Abdullah back in A1, Omar back at FRONT!)
    undo_res = client.post("/api/undo", json={"venue_id": vid})
    assert undo_res.status_code == 200
    ub = undo_res.json()["bundle"]
    assert ub["waitlist"]["size"] == 2
    assert ub["waitlist"]["items"][0]["customer_id"] == "W-1"
    a1_cell = ub["matrix"]["grid"][0][0]
    assert a1_cell["customer_id"] == "CSC-045"

    # Undo until stack empty, then verify Stack Underflow 400
    while undo_res.json()["bundle"]["undo_stack"]["size"] > 0:
        undo_res = client.post("/api/undo", json={"venue_id": vid})
        assert undo_res.status_code == 200

    underflow = client.post("/api/undo", json={"venue_id": vid})
    assert underflow.status_code == 400
    assert "Underflow" in underflow.json()["detail"]


@pytest.mark.asyncio
async def test_engine_rebuilds_from_persisted_repository_after_restart():
    repo = MemoryRepository()
    engine1 = VenueDSAEngine(repo)
    await engine1.initialize_all()

    await engine1.book_seat(
        venue_id=1,
        customer_id="CSC-045",
        customer_name="Abdullah",
        row=0,
        col=0,
        seat_code=None,
        priority=3,
    )
    await engine1.book_seat(
        venue_id=1,
        customer_id="CSC-012",
        customer_name="Ayesha",
        row=1,
        col=2,
        seat_code=None,
        priority=2,
    )

    # Simulate fresh process / server restart with same repo
    engine2 = VenueDSAEngine(repo)
    await engine2.initialize_all()
    bundle = await engine2.get_venue_bundle(1)
    assert bundle["matrix"]["booked_seats"] == 2
    assert bundle["sll"]["size"] == 2
    assert bundle["sorted_sll"]["size"] == 2
    assert bundle["dll"]["size"] == 2
    assert bundle["undo_stack"]["size"] == 2
    assert bundle["bst"]["size"] == 2
    assert bundle["priority_heap"]["size"] == 2
    assert bundle["hash_table"]["count"] == 2


def test_health_reports_storage_and_sync_modes(client: TestClient):
    h = client.get("/api/health")
    assert h.status_code == 200
    data = h.json()
    assert data["status"] == "ok"
    assert "storage_mode" in data
    assert "sync_mode" in data


@pytest.mark.asyncio
async def test_require_database_guard_raises_when_url_missing(monkeypatch):
    from db.connection import create_db_pool, get_database_url

    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("POSTGRES_URL", "")
    monkeypatch.setenv("REQUIRE_DATABASE", "true")
    assert get_database_url() is None
    with pytest.raises(RuntimeError, match="REQUIRE_DATABASE"):
        await create_db_pool()


def test_neon_database_url_normalization(monkeypatch):
    from db.connection import get_database_url

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgres://neondb_owner:secret@ep-demo-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
    )
    normalized = get_database_url()
    assert normalized is not None
    assert normalized.startswith("postgresql://neondb_owner:secret@")
    assert "sslmode=require" in normalized
    assert "channel_binding" not in normalized

    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("POSTGRES_URL", "postgresql+asyncpg://u:p@ep-demo.aws.neon.tech/neondb?sslmode=require")
    fallback = get_database_url()
    assert fallback == "postgresql://u:p@ep-demo.aws.neon.tech/neondb?sslmode=require"


@pytest.mark.asyncio
async def test_waitlist_priority_preempts_lower_priority_and_persists_across_reload():
    repo = MemoryRepository()
    engine = VenueDSAEngine(repo)
    await engine.initialize_all()

    venue = await engine.create_venue("Priority Lab", "custom", 1, 2, "1x2 waitlist priority test")
    vid = venue["id"]

    b1 = await engine.book_seat(
        venue_id=vid,
        customer_id="B-1",
        customer_name="Holder One",
        row=0,
        col=0,
        seat_code=None,
        priority=1,
    )
    b2 = await engine.book_seat(
        venue_id=vid,
        customer_id="B-2",
        customer_name="Holder Two",
        row=0,
        col=1,
        seat_code=None,
        priority=1,
    )

    # Standard joins first, then higher-priority customers join afterward
    j_low = await engine.join_waitlist(venue_id=vid, customer_id="W-LOW", customer_name="Standard", priority=1)
    assert j_low["waitlist_entry"]["position"] == 1

    j_vip1 = await engine.join_waitlist(venue_id=vid, customer_id="W-VIP1", customer_name="VIP One", priority=3)
    assert j_vip1["waitlist_entry"]["position"] == 1

    j_vip2 = await engine.join_waitlist(venue_id=vid, customer_id="W-VIP2", customer_name="VIP Two", priority=3)
    assert j_vip2["waitlist_entry"]["position"] == 2

    j_mid = await engine.join_waitlist(venue_id=vid, customer_id="W-MID", customer_name="Senior", priority=2)
    assert j_mid["waitlist_entry"]["position"] == 3

    bundle = await engine.get_venue_bundle(vid)
    assert [w["customer_id"] for w in bundle["waitlist"]["items"]] == [
        "W-VIP1",
        "W-VIP2",
        "W-MID",
        "W-LOW",
    ]

    # Cancel A1 -> highest-priority FRONT customer (W-VIP1) receives the seat
    c1 = await engine.cancel_booking(b1["booking"]["booking_id"])
    assert c1["auto_assigned_booking"]["customer_id"] == "W-VIP1"
    assert [w["customer_id"] for w in c1["bundle"]["waitlist"]["items"]] == [
        "W-VIP2",
        "W-MID",
        "W-LOW",
    ]

    # Reload in a fresh engine instance -> persisted priority ordering stays identical
    reloaded = VenueDSAEngine(repo)
    await reloaded.initialize_all()
    reloaded_bundle = await reloaded.get_venue_bundle(vid)
    assert [w["customer_id"] for w in reloaded_bundle["waitlist"]["items"]] == [
        "W-VIP2",
        "W-MID",
        "W-LOW",
    ]

    # Cancel A2 -> W-VIP2 assigned, then Undo restores W-VIP2 back to FRONT
    c2 = await reloaded.cancel_booking(b2["booking"]["booking_id"])
    assert c2["auto_assigned_booking"]["customer_id"] == "W-VIP2"
    undone = await reloaded.undo_last_action(vid)
    assert [w["customer_id"] for w in undone["bundle"]["waitlist"]["items"]] == [
        "W-VIP2",
        "W-MID",
        "W-LOW",
    ]


