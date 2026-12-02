"""
VenueDSAEngine ties in-memory DSA structures together with Neon PostgreSQL storage.

Design Principle (Lecture 2 - ADT vs Implementation):
- The data structure modules live in `dsa/` without SQL or HTTP imports.
- `VenueDSAEngine` loads saved rows on startup or request, updates the in-memory
  structures under a per-venue async lock, saves changes in Postgres via
  `BaseRepository`, and returns before/after pointer traces.
"""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException, status

from db.repository import BaseRepository
from dsa import (
    BookingBST,
    BookingHashTable,
    CircularLinkedList,
    DoublyLinkedList,
    PriorityMaxHeap,
    SeatMatrix,
    SinglyLinkedList,
    SortedBookingSLL,
    UndoStack,
    WaitingQueue,
    binary_search,
    bubble_sort,
    insertion_sort,
    linear_search,
    make_seat_code,
    merge_sort,
    parse_seat_code,
    quick_sort,
    selection_sort,
)
from dsa.hashing import CollisionStrategy

SORT_ALGORITHMS = {
    "selection": selection_sort,
    "insertion": insertion_sort,
    "bubble": bubble_sort,
    "merge": merge_sort,
    "quick": quick_sort,
}


@dataclass
class VenueDSAState:
    venue: dict[str, Any]
    matrix: SeatMatrix
    history_sll: SinglyLinkedList
    sorted_sll: SortedBookingSLL
    inspection_dll: DoublyLinkedList
    sections_cll: CircularLinkedList
    undo_stack: UndoStack
    waitlist_queue: WaitingQueue
    bst: BookingBST
    priority_heap: PriorityMaxHeap
    last_traces: list[dict[str, Any]] = field(default_factory=list)


class VenueDSAEngine:
    """Thread/async-safe coordinator managing DSA states for all venues."""

    def __init__(self, repo: BaseRepository, sync_mode: str | None = None) -> None:
        self.repo = repo
        # In multi-worker or serverless (e.g., Vercel) deployments with Postgres,
        # reload ADTs from DB per request to prevent cross-instance drift.
        if sync_mode in ("fresh", "cached"):
            self.sync_mode = sync_mode
        else:
            env_mode = (os.getenv("SYNC_MODE") or "").strip().lower()
            if env_mode in ("fresh", "cached"):
                self.sync_mode = env_mode
            elif os.getenv("VERCEL") == "1" and repo.storage_mode == "neon_postgres":
                self.sync_mode = "fresh"
            else:
                self.sync_mode = "cached"
        self._states: dict[int, VenueDSAState] = {}
        self._locks: dict[int, asyncio.Lock] = {}

    def _get_lock(self, venue_id: int) -> asyncio.Lock:
        if venue_id not in self._locks:
            self._locks[venue_id] = asyncio.Lock()
        return self._locks[venue_id]

    async def initialize_all(self) -> None:
        """Warm all seeded venues into memory on server startup."""
        venues = await self.repo.list_venues()
        for v in venues:
            await self.ensure_loaded(v["id"])

    async def ensure_loaded(
        self, venue_id: int, force_reload: bool = False
    ) -> VenueDSAState:
        """Rebuild all in-memory ADTs from persistent storage for a given venue."""
        should_reload = force_reload or (
            self.sync_mode == "fresh" and self.repo.storage_mode == "neon_postgres"
        )
        if not should_reload and venue_id in self._states:
            return self._states[venue_id]

        venue = await self.repo.get_venue(venue_id)
        if not venue:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Venue {venue_id} not found.",
            )

        rows = venue["total_rows"]
        cols = venue["total_cols"]

        matrix = SeatMatrix(rows=rows, cols=cols, venue_id=venue_id)
        history_sll = SinglyLinkedList()
        sorted_sll = SortedBookingSLL(sort_field="seat_code")
        inspection_dll = DoublyLinkedList()
        sections_cll = CircularLinkedList()
        undo_stack = UndoStack(max_size=50)
        waitlist_queue = WaitingQueue(max_size=100)
        bst = BookingBST(key_field="customer_id")
        priority_heap = PriorityMaxHeap()

        # Build Circular Linked List of venue row sections (Row A -> Row B -> ... -> Row A)
        for r in range(rows):
            row_letter = make_seat_code(r, 0)[:-1]
            sections_cll.insert_last(
                {
                    "row_index": r,
                    "label": f"Row {row_letter}",
                    "row_letter": row_letter,
                    "capacity": cols,
                    "booked": 0,
                }
            )

        persisted = await self.repo.load_venue_records(venue_id)

        for booking in persisted["bookings"]:
            matrix.book_seat(booking["row"], booking["col"], booking)
            history_sll.insert_at_head(booking)
            sorted_sll.insert_sorted_ascending(booking)
            inspection_dll.append(booking)
            bst.insert(booking)

        priority_heap.build_heap(persisted["bookings"])
        self._refresh_cll_counts(sections_cll, matrix)

        for w in persisted["waitlist"]:
            waitlist_queue.enqueue(w)

        for act in persisted["actions"]:
            payload = dict(act.get("payload") or {})
            undo_stack.push(
                {
                    "action_id": act["action_id"],
                    "action_type": act["action_type"],
                    "booking_id": act["booking_id"],
                    "secondary_booking_id": act.get("secondary_booking_id"),
                    "waitlist_id": act.get("waitlist_id"),
                    "customer_id": act.get("customer_id"),
                    "customer_name": act.get("customer_name"),
                    "seat_code": act.get("seat_code"),
                    "row": act.get("row"),
                    "col": act.get("col"),
                    "performed_at": act.get("performed_at"),
                    **payload,
                }
            )

        state = VenueDSAState(
            venue=venue,
            matrix=matrix,
            history_sll=history_sll,
            sorted_sll=sorted_sll,
            inspection_dll=inspection_dll,
            sections_cll=sections_cll,
            undo_stack=undo_stack,
            waitlist_queue=waitlist_queue,
            bst=bst,
            priority_heap=priority_heap,
        )
        self._states[venue_id] = state
        return state

    async def _sync_waitlist_positions(self, venue_id: int, state: VenueDSAState) -> None:
        ordered_ids = [
            int(item["waitlist_id"])
            for item in state.waitlist_queue.display()
            if item.get("waitlist_id") is not None
        ]
        await self.repo.sync_waitlist_positions(venue_id, ordered_ids)

    @staticmethod
    def _refresh_cll_counts(cll: CircularLinkedList, matrix: SeatMatrix) -> None:
        if cll.head is None:
            return
        ptr = cll.head
        while True:
            r = int(ptr.data["row_index"])
            booked = sum(1 for c in matrix.grid[r] if c["status"] == "booked")
            ptr.data["booked"] = booked
            ptr.data["available"] = matrix.cols - booked
            assert ptr.next is not None
            ptr = ptr.next
            if ptr is cll.head:
                break

    def _resolve_coordinates(
        self, state: VenueDSAState, row: int | None, col: int | None, seat_code: str | None
    ) -> tuple[int, int, str]:
        if row is not None and col is not None:
            seat = state.matrix.get_seat(row, col)
            if seat is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Coordinates ({row}, {col}) are outside venue grid ({state.matrix.rows}x{state.matrix.cols}).",
                )
            return row, col, seat["seat_code"]

        if seat_code:
            seat = state.matrix.get_seat_by_code(seat_code)
            if seat is None:
                r, c_one = parse_seat_code(seat_code)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Seat code '{seat_code}' does not exist in venue '{state.venue['name']}'.",
                )
            return int(seat["row"]), int(seat["col"]), str(seat["seat_code"])

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either (row, col) or seat_code.",
        )

    async def list_venues(self) -> list[dict[str, Any]]:
        return await self.repo.list_venues()

    async def create_venue(
        self, name: str, venue_type: str, total_rows: int, total_cols: int, description: str
    ) -> dict[str, Any]:
        try:
            venue = await self.repo.create_venue(
                name=name,
                venue_type=venue_type,
                total_rows=total_rows,
                total_cols=total_cols,
                description=description or f"{total_rows}x{total_cols} custom venue ({total_rows * total_cols} seats)",
            )
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

        await self.ensure_loaded(venue["id"], force_reload=True)
        return {
            **venue,
            "total_seats": total_rows * total_cols,
            "booked_seats": 0,
        }

    def _serialize_bundle(self, state: VenueDSAState) -> dict[str, Any]:
        active = self._active_bookings(state)
        return {
            "venue": state.venue,
            "matrix": state.matrix.get_snapshot(),
            "busiest_row": state.matrix.find_busiest_row(),
            "bookings": active,
            "waitlist": state.waitlist_queue.to_visual(),
            "undo_stack": state.undo_stack.to_visual(),
            "sll": state.history_sll.to_visual(),
            "sorted_sll": state.sorted_sll.to_visual(),
            "dll": state.inspection_dll.to_visual(),
            "cll": state.sections_cll.to_visual(),
            "bst": state.bst.to_visual(),
            "priority_heap": state.priority_heap.to_visual(),
            "hash_table": BookingHashTable.from_records(
                active,
                key_field="customer_id",
                table_size=13,
                strategy="separate_chaining",
            ).to_visual(),
            "last_traces": state.last_traces,
            "storage_mode": self.repo.storage_mode,
        }

    async def get_venue_bundle(
        self, venue_id: int, state: VenueDSAState | None = None
    ) -> dict[str, Any]:
        resolved = state if state is not None else await self.ensure_loaded(venue_id)
        return self._serialize_bundle(resolved)

    @staticmethod
    def _active_bookings(state: VenueDSAState) -> list[dict[str, Any]]:
        # Traversal via Singly Linked List (HEAD -> NULL)
        return state.history_sll.traverse()

    def _index_booking(
        self,
        state: VenueDSAState,
        booking: dict[str, Any],
        *,
        include_heap: bool = True,
    ) -> list[dict[str, Any]]:
        r, c = int(booking["row"]), int(booking["col"])
        matrix_res = state.matrix.book_seat(r, c, booking)
        sll_trace = state.history_sll.insert_at_head(booking)
        sorted_trace = state.sorted_sll.insert_sorted_ascending(booking)
        dll_trace = state.inspection_dll.append(booking)

        before_root = state.bst.root.key if state.bst.root else "NULL"
        before_bst = f"size={state.bst.size}, root={before_root}, height={state.bst.height()}"
        bst_res = state.bst.insert(booking)
        after_root = state.bst.root.key if state.bst.root else "NULL"
        after_bst = (
            f"size={state.bst.size}, root={after_root}, height={state.bst.height()} "
            f"({bst_res['comparisons']} comparison(s))"
        )
        bst_trace = {
            "structure": f"BST ({state.bst.key_field})",
            "operation": bst_res["operation"],
            "before": before_bst,
            "pointer_changes": bst_res["path"],
            "after": after_bst,
        }

        traces = [
            matrix_res["trace"],
            sll_trace,
            sorted_trace,
            dll_trace,
            bst_trace,
        ]
        if include_heap:
            heap_before_root = state.priority_heap.to_visual()["root"]
            before_heap = (
                f"size={state.priority_heap.size}, root=P{heap_before_root['priority']}:{heap_before_root['seat_code']}"
                if heap_before_root
                else "Empty Max-Heap (size=0)"
            )
            heap_res = state.priority_heap.insert(booking)
            heap_after_root = state.priority_heap.to_visual()["root"]
            after_heap = (
                f"size={state.priority_heap.size}, root=P{heap_after_root['priority']}:{heap_after_root['seat_code']}"
                if heap_after_root
                else "Empty Max-Heap (size=0)"
            )
            traces.append(
                {
                    "structure": "Max-Heap (Priority Queue A[1..N])",
                    "operation": heap_res["operation"],
                    "before": before_heap,
                    "pointer_changes": heap_res["swaps"]
                    or [
                        f"Placed at leaf A[{heap_res['size']}] (P{booking.get('priority', 1)}:{booking.get('seat_code')}); heap order holds"
                    ],
                    "after": after_heap,
                }
            )
        return traces

    def _unindex_booking(
        self, state: VenueDSAState, booking: dict[str, Any]
    ) -> list[dict[str, Any]]:
        bid = int(booking["booking_id"])
        r, c = int(booking["row"]), int(booking["col"])
        cid = str(booking.get("customer_id", ""))

        matrix_cancel = state.matrix.cancel_seat(r, c)
        sll_del = state.history_sll.delete_by_value(bid, field="booking_id")
        state.sorted_sll.delete_by_booking_id(bid)
        dll_del = state.inspection_dll.delete_by_value(bid, field="booking_id")

        before_root = state.bst.root.key if state.bst.root else "NULL"
        before_bst = f"size={state.bst.size}, root={before_root}, height={state.bst.height()}"
        bst_del = state.bst.delete(cid)
        after_root = state.bst.root.key if state.bst.root else "NULL"
        after_bst = f"size={state.bst.size}, root={after_root}, height={state.bst.height()}"
        bst_trace = {
            "structure": f"BST ({state.bst.key_field})",
            "operation": "bst_delete",
            "before": before_bst,
            "pointer_changes": [f"Delete {cid}: {bst_del['case']}"],
            "after": after_bst,
        }

        state.priority_heap.build_heap(self._active_bookings(state))
        return [
            matrix_cancel["trace"],
            sll_del,
            dll_del,
            bst_trace,
        ]

    async def book_seat(
        self,
        *,
        venue_id: int,
        customer_id: str,
        customer_name: str,
        row: int | None,
        col: int | None,
        seat_code: str | None,
        priority: int,
    ) -> dict[str, Any]:
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)
            r, c, resolved_code = self._resolve_coordinates(state, row, col, seat_code)

            # 1. Duplicate active customer check via 2-D Matrix Linear Scan
            existing_cust = state.matrix.is_customer_already_booked(customer_id)
            if existing_cust is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Duplicate customer prevented: Customer '{customer_id}' already holds "
                        f"active seat {existing_cust['seat_code']}."
                    ),
                )

            # 2. Duplicate seat check via M[row][col]
            cell = state.matrix.get_seat(r, c)
            if cell is not None and cell["status"] == "booked":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Duplicate seat prevented: Seat {resolved_code} (M[{r}][{c}]) is already "
                        f"booked by {cell['customer_name']} ({cell['customer_id']})."
                    ),
                )

            # 3. Check if already in waiting list
            if state.waitlist_queue.contains_customer(customer_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Customer '{customer_id}' is currently on the waiting queue.",
                )

            # 4. Persist to Neon PostgreSQL / Repository
            booking = await self.repo.insert_booking(
                venue_id=venue_id,
                customer_id=customer_id,
                customer_name=customer_name,
                row_num=r,
                col_num=c,
                seat_code=resolved_code,
                priority=priority,
            )

            # 5. Update in-memory data structures and record trace steps
            adt_traces = self._index_booking(state, booking)
            self._refresh_cll_counts(state.sections_cll, state.matrix)

            action_payload = {
                "booking_record": booking,
            }
            action_id = await self.repo.append_action_log(
                venue_id=venue_id,
                action_type="book",
                booking_id=booking["booking_id"],
                secondary_booking_id=None,
                waitlist_id=None,
                customer_id=customer_id,
                customer_name=customer_name,
                seat_code=resolved_code,
                row_num=r,
                col_num=c,
                payload=action_payload,
            )
            stack_trace = state.undo_stack.push(
                {
                    "action_id": action_id,
                    "action_type": "book",
                    "booking_id": booking["booking_id"],
                    "customer_id": customer_id,
                    "customer_name": customer_name,
                    "seat_code": resolved_code,
                    "row": r,
                    "col": c,
                    "performed_at": booking["booked_at"],
                    **action_payload,
                }
            )

            traces = [*adt_traces, stack_trace]
            state.last_traces = traces

            return {
                "message": f"Seat {resolved_code} booked successfully for {customer_name} ({customer_id}).",
                "booking": booking,
                "traces": traces,
                "bundle": self._serialize_bundle(state),
            }

    async def cancel_booking(self, booking_id: int) -> dict[str, Any]:
        # Locate which venue owns this booking
        target_state: VenueDSAState | None = None
        target_booking: dict[str, Any] | None = None
        for vid in list(self._states.keys()):
            st = self._states[vid]
            hit = st.history_sll.search_unsorted(booking_id, field="booking_id")
            if hit["found"]:
                target_state = st
                target_booking = hit["record"]
                break

        if target_state is None or target_booking is None:
            # Try loading all venues from repository in case server didn't warm that venue
            for v in await self.repo.list_venues():
                st = await self.ensure_loaded(v["id"])
                hit = st.history_sll.search_unsorted(booking_id, field="booking_id")
                if hit["found"]:
                    target_state = st
                    target_booking = hit["record"]
                    break

        if target_state is None or target_booking is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Active booking #{booking_id} not found.",
            )

        venue_id = target_state.venue["id"]
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)
            hit = state.history_sll.search_unsorted(booking_id, field="booking_id")
            if not hit["found"]:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Active booking #{booking_id} is no longer active.",
                )
            booking = hit["record"]
            r, c, seat_code = int(booking["row"]), int(booking["col"]), booking["seat_code"]

            # 1. Cancel in DB + ADTs
            cancelled_db = await self.repo.cancel_booking(booking_id)
            if not cancelled_db:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Booking #{booking_id} was already cancelled.",
                )

            traces = self._unindex_booking(state, booking)

            auto_assigned: dict[str, Any] | None = None

            # 2. Check Priority Waiting Queue for automatic assignment
            if not state.waitlist_queue.is_empty():
                deq_res = state.waitlist_queue.dequeue()
                traces.append(deq_res)
                wait_customer = deq_res["customer"]
                waitlist_id = wait_customer["waitlist_id"]

                await self.repo.mark_waitlist_assigned(waitlist_id)
                await self._sync_waitlist_positions(venue_id, state)
                assigned_booking = await self.repo.insert_booking(
                    venue_id=venue_id,
                    customer_id=wait_customer["customer_id"],
                    customer_name=wait_customer["customer_name"],
                    row_num=r,
                    col_num=c,
                    seat_code=seat_code,
                    priority=wait_customer.get("priority", 1),
                )
                auto_assigned = assigned_booking

                traces.extend(self._index_booking(state, assigned_booking))

                payload = {
                    "cancelled_booking": cancelled_db,
                    "assigned_booking": assigned_booking,
                    "waitlist_entry": wait_customer,
                }
                action_id = await self.repo.append_action_log(
                    venue_id=venue_id,
                    action_type="cancel_and_assign",
                    booking_id=booking_id,
                    secondary_booking_id=assigned_booking["booking_id"],
                    waitlist_id=waitlist_id,
                    customer_id=booking["customer_id"],
                    customer_name=booking["customer_name"],
                    seat_code=seat_code,
                    row_num=r,
                    col_num=c,
                    payload=payload,
                )
                stack_trace = state.undo_stack.push(
                    {
                        "action_id": action_id,
                        "action_type": "cancel_and_assign",
                        "booking_id": booking_id,
                        "secondary_booking_id": assigned_booking["booking_id"],
                        "waitlist_id": waitlist_id,
                        "customer_id": booking["customer_id"],
                        "customer_name": booking["customer_name"],
                        "seat_code": seat_code,
                        "row": r,
                        "col": c,
                        "performed_at": cancelled_db["cancelled_at"],
                        **payload,
                    }
                )
                traces.append(stack_trace)
                msg = (
                    f"Cancelled {seat_code} ({booking['customer_name']}). "
                    f"Waitlist auto-assigned {seat_code} to {wait_customer['customer_name']} "
                    f"({wait_customer['customer_id']}, P{wait_customer.get('priority', 1)})!"
                )
            else:
                payload = {"cancelled_booking": cancelled_db}
                action_id = await self.repo.append_action_log(
                    venue_id=venue_id,
                    action_type="cancel",
                    booking_id=booking_id,
                    secondary_booking_id=None,
                    waitlist_id=None,
                    customer_id=booking["customer_id"],
                    customer_name=booking["customer_name"],
                    seat_code=seat_code,
                    row_num=r,
                    col_num=c,
                    payload=payload,
                )
                stack_trace = state.undo_stack.push(
                    {
                        "action_id": action_id,
                        "action_type": "cancel",
                        "booking_id": booking_id,
                        "customer_id": booking["customer_id"],
                        "customer_name": booking["customer_name"],
                        "seat_code": seat_code,
                        "row": r,
                        "col": c,
                        "performed_at": cancelled_db["cancelled_at"],
                        **payload,
                    }
                )
                traces.append(stack_trace)
                msg = f"Cancelled booking for seat {seat_code}. Seat is now available."

            self._refresh_cll_counts(state.sections_cll, state.matrix)
            state.last_traces = traces

            return {
                "message": msg,
                "cancelled_booking": cancelled_db,
                "auto_assigned_booking": auto_assigned,
                "traces": traces,
                "bundle": self._serialize_bundle(state),
            }

    async def join_waitlist(
        self, *, venue_id: int, customer_id: str, customer_name: str, priority: int
    ) -> dict[str, Any]:
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)

            if not state.matrix.is_full():
                avail = len(state.matrix.find_available_seats())
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Venue still has {avail} available seat(s). Book an available seat directly; "
                        f"the FIFO Waiting Queue opens when all seats are full."
                    ),
                )

            if state.matrix.is_customer_already_booked(customer_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Customer '{customer_id}' already holds an active seat in this venue.",
                )

            existing_wait = state.waitlist_queue.contains_customer(customer_id)
            if existing_wait:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Customer '{customer_id}' is already in the waiting queue at position #{existing_wait['position']}.",
                )

            if state.waitlist_queue.is_full():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Queue Overflow! Waiting queue reached MAX_SIZE ({state.waitlist_queue.max_size}).",
                )

            next_pos = state.waitlist_queue.preview_insert_position(priority)
            entry = await self.repo.insert_waitlist(
                venue_id=venue_id,
                customer_id=customer_id,
                customer_name=customer_name,
                priority=priority,
                position=next_pos,
            )
            enq_trace = state.waitlist_queue.enqueue(entry)
            entry["position"] = enq_trace["position"]
            await self._sync_waitlist_positions(venue_id, state)
            payload = {"waitlist_entry": entry}
            action_id = await self.repo.append_action_log(
                venue_id=venue_id,
                action_type="waitlist_join",
                booking_id=None,
                secondary_booking_id=None,
                waitlist_id=entry["waitlist_id"],
                customer_id=customer_id,
                customer_name=customer_name,
                seat_code="WAIT",
                row_num=None,
                col_num=None,
                payload=payload,
            )
            stack_trace = state.undo_stack.push(
                {
                    "action_id": action_id,
                    "action_type": "waitlist_join",
                    "waitlist_id": entry["waitlist_id"],
                    "customer_id": customer_id,
                    "customer_name": customer_name,
                    "seat_code": "WAIT",
                    "performed_at": entry["joined_at"],
                    **payload,
                }
            )
            traces = [enq_trace, stack_trace]
            state.last_traces = traces

            return {
                "message": (
                    f"{customer_name} ({customer_id}, P{priority}) joined the waiting queue "
                    f"at position #{enq_trace['position']}."
                ),
                "waitlist_entry": entry,
                "traces": traces,
                "bundle": self._serialize_bundle(state),
            }

    async def undo_last_action(self, venue_id: int) -> dict[str, Any]:
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)
            pop_res = state.undo_stack.pop()
            if not pop_res["success"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=pop_res["error"],
                )

            action = pop_res["popped"]
            action_type = action["action_type"]
            traces: list[dict[str, Any]] = [pop_res]

            if action_type == "book":
                bid = int(action["booking_id"])
                existing = (
                    state.history_sll.search_unsorted(bid, field="booking_id")["record"]
                    or action.get("booking_record")
                    or action
                )
                cancelled = await self.repo.cancel_booking(bid)
                if cancelled:
                    traces.extend(self._unindex_booking(state, existing))
                msg = f"Undid booking of seat {action['seat_code']} for {action['customer_name']}."

            elif action_type == "waitlist_join":
                wid = int(action["waitlist_id"])
                await self.repo.mark_waitlist_cancelled(wid)
                state.waitlist_queue.remove_by_customer(action["customer_id"])
                await self._sync_waitlist_positions(venue_id, state)
                msg = f"Undid waitlist entry for {action['customer_name']} ({action['customer_id']})."

            elif action_type == "cancel":
                bid = int(action["booking_id"])
                r, c = int(action["row"]), int(action["col"])
                seat = state.matrix.get_seat(r, c)
                if seat and seat["status"] == "booked":
                    # Restore stack item if seat was subsequently booked by another path
                    state.undo_stack.push(action)
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Cannot undo cancellation: seat {action['seat_code']} is now occupied.",
                    )
                restored = await self.repo.reactivate_booking(bid)
                if restored:
                    traces.extend(self._index_booking(state, restored))
                msg = f"Undid cancellation: restored seat {action['seat_code']} to {action['customer_name']}."

            elif action_type == "cancel_and_assign":
                orig_bid = int(action["booking_id"])
                assigned_bid = int(action["secondary_booking_id"])
                wid = int(action["waitlist_id"])
                wait_entry = dict(action["waitlist_entry"])
                r, c = int(action["row"]), int(action["col"])
                assigned_rec = (
                    state.history_sll.search_unsorted(assigned_bid, field="booking_id")["record"]
                    or action.get("assigned_booking")
                )

                # 1. Revert the auto-assigned booking
                await self.repo.cancel_booking(assigned_bid)
                if assigned_rec is not None:
                    traces.extend(self._unindex_booking(state, assigned_rec))
                else:
                    m_clear = state.matrix.cancel_seat(r, c)
                    s_del = state.history_sll.delete_by_value(assigned_bid, field="booking_id")
                    state.sorted_sll.delete_by_booking_id(assigned_bid)
                    d_del = state.inspection_dll.delete_by_value(assigned_bid, field="booking_id")
                    state.priority_heap.build_heap(self._active_bookings(state))
                    traces.extend([m_clear["trace"], s_del, d_del])

                # 2. Restore waiting customer into queue (priority DESC, original arrival tie-breaker)
                await self.repo.restore_waitlist_waiting(wid)
                state.waitlist_queue.enqueue_front(wait_entry)
                await self._sync_waitlist_positions(venue_id, state)

                # 3. Restore original customer's booking
                restored = await self.repo.reactivate_booking(orig_bid)
                if restored:
                    traces.extend(self._index_booking(state, restored))

                msg = (
                    f"Undid cancellation & FIFO assignment: restored {action['seat_code']} to "
                    f"{action['customer_name']} and returned {wait_entry['customer_name']} to FRONT of Waitlist."
                )
            else:
                msg = f"Undid action '{action_type}'."

            if action.get("action_id"):
                await self.repo.mark_action_undone(int(action["action_id"]))

            self._refresh_cll_counts(state.sections_cll, state.matrix)
            state.last_traces = traces

            return {
                "message": msg,
                "undone_action": action,
                "traces": traces,
                "bundle": self._serialize_bundle(state),
            }

    async def search_bookings(
        self,
        *,
        venue_id: int,
        query: str,
        field: str = "seat_code",
        algorithm: str = "linear",
        partial: bool = True,
    ) -> dict[str, Any]:
        state = await self.ensure_loaded(venue_id)
        records = self._active_bookings(state)

        if algorithm == "binary":
            return binary_search(records, query, field=field)
        if algorithm == "sll_unsorted":
            return state.history_sll.search_unsorted(query, field=field)
        if algorithm == "srchsl_descending":
            if field != "seat_code":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="SRCHSL descending sorted-list search operates on seat_code.",
                )
            return state.sorted_sll.srchsl_descending_search(query)
        return linear_search(records, query, field=field, partial_match=partial)

    async def sort_bookings(
        self,
        *,
        venue_id: int,
        by: str = "seat_code",
        order: str = "asc",
        algorithm: str = "selection",
    ) -> dict[str, Any]:
        state = await self.ensure_loaded(venue_id)
        records = self._active_bookings(state)
        ascending = order.lower() != "desc"

        sorter = SORT_ALGORITHMS.get(algorithm, selection_sort)
        return sorter(records, field=by, ascending=ascending)

    async def search_bst(self, venue_id: int, query: str) -> dict[str, Any]:
        state = await self.ensure_loaded(venue_id)
        res = state.bst.search(query)
        return {
            **res,
            "bst": state.bst.to_visual(),
        }

    async def inspect_hash_table(
        self,
        *,
        venue_id: int,
        strategy: CollisionStrategy = "separate_chaining",
        table_size: int = 13,
        key: str | None = None,
    ) -> dict[str, Any]:
        state = await self.ensure_loaded(venue_id)
        records = self._active_bookings(state)
        ht = BookingHashTable.from_records(
            records,
            key_field="customer_id",
            table_size=table_size,
            strategy=strategy,
        )
        lookup = ht.search(key) if key and key.strip() else None
        return {
            "hash_table": ht.to_visual(),
            "lookup": lookup,
        }

    async def move_dll_cursor(self, venue_id: int, direction: str) -> dict[str, Any]:
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)
            res = state.inspection_dll.move_cursor(direction)
            return {
                **res,
                "dll": state.inspection_dll.to_visual(),
            }

    async def rotate_circular(self, venue_id: int, action: str = "rotate") -> dict[str, Any]:
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)
            if action == "reset":
                cur = state.sections_cll.reset_cursor()
                res = {"rotated": False, "reset": True, "current": cur}
            else:
                res = state.sections_cll.rotate()
            return {
                **res,
                "cll": state.sections_cll.to_visual(),
            }

    async def seed_sample_bookings(self, venue_id: int) -> dict[str, Any]:
        """Add up to 6 sample bookings in available seats."""
        samples = [
            ("CSC-25F-045", "Abdullah Qureshi", 0, 0, 3),
            ("CSC-25F-012", "Ayesha Khan", 0, 4, 2),
            ("CSC-25F-088", "Hamza Tariq", 1, 2, 1),
            ("CSC-25F-031", "Zainab Malik", 2, 1, 2),
            ("CSC-25F-067", "Bilal Ahmed", 0, 3, 1),
            ("CSC-25F-019", "Hira Siddiqui", 3, 2, 1),
        ]
        state = await self.ensure_loaded(venue_id)
        booked = []
        last_bundle = None
        for cid, cname, r, c, prio in samples:
            if r >= state.matrix.rows or c >= state.matrix.cols:
                continue
            if state.matrix.is_customer_already_booked(cid):
                continue
            cell = state.matrix.get_seat(r, c)
            if cell and cell["status"] == "available":
                res = await self.book_seat(
                    venue_id=venue_id,
                    customer_id=cid,
                    customer_name=cname,
                    row=r,
                    col=c,
                    seat_code=None,
                    priority=prio,
                )
                booked.append(res["booking"])
                last_bundle = res["bundle"]
                state = await self.ensure_loaded(venue_id)

        return {
            "message": f"Added {len(booked)} sample bookings.",
            "seeded_count": len(booked),
            "bundle": last_bundle if last_bundle is not None else self._serialize_bundle(state),
        }

    async def fill_remaining_seats(self, venue_id: int) -> dict[str, Any]:
        """Fill remaining available seats so the waiting list can be tested."""
        filled = 0
        async with self._get_lock(venue_id):
            state = await self.ensure_loaded(venue_id)
            avail = state.matrix.find_available_seats()
            for idx, cell in enumerate(avail, start=1):
                r, c, code = int(cell["row"]), int(cell["col"]), cell["seat_code"]
                cid = f"DEMO-{venue_id}-{code}"
                cname = f"Guest {code}"
                # Ensure unique customer ID if already taken
                if state.matrix.is_customer_already_booked(cid):
                    cid = f"DEMO-{venue_id}-{code}-{idx}"
                booking = await self.repo.insert_booking(
                    venue_id=venue_id,
                    customer_id=cid,
                    customer_name=cname,
                    row_num=r,
                    col_num=c,
                    seat_code=code,
                    priority=1,
                )
                self._index_booking(state, booking, include_heap=False)
                filled += 1
            state.priority_heap.build_heap(self._active_bookings(state))
            self._refresh_cll_counts(state.sections_cll, state.matrix)
            bundle = self._serialize_bundle(state)

        return {
            "message": f"Filled {filled} remaining seat(s). Hall is now full and the waiting list is open.",
            "filled_count": filled,
            "bundle": bundle,
        }

    async def reset_venue(self, venue_id: int) -> dict[str, Any]:
        async with self._get_lock(venue_id):
            await self.ensure_loaded(venue_id)
            await self.repo.reset_venue(venue_id)
            state = await self.ensure_loaded(venue_id, force_reload=True)
            bundle = self._serialize_bundle(state)
        return {
            "message": f"Venue #{venue_id} reset: all bookings, waiting list, and undo stack cleared.",
            "bundle": bundle,
        }
