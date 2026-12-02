"""
Persistence Repository Layer: Neon PostgreSQL (asyncpg) + In-Memory Demo Fallback.

Keeps SQL/persistence cleanly decoupled from the pure Python DSA modules in `dsa/`.
All state-changing DB operations run inside transactions so seats, bookings,
waitlist entries, and action_log rows stay consistent.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Protocol

import asyncpg

from dsa.records import make_seat_code


def _iso(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.isoformat()
    return str(val)


class BaseRepository(Protocol):
    storage_mode: str

    async def list_venues(self) -> list[dict[str, Any]]: ...
    async def get_venue(self, venue_id: int) -> dict[str, Any] | None: ...
    async def create_venue(
        self, name: str, venue_type: str, total_rows: int, total_cols: int, description: str
    ) -> dict[str, Any]: ...
    async def load_venue_records(self, venue_id: int) -> dict[str, Any]: ...
    async def insert_booking(
        self, venue_id: int, customer_id: str, customer_name: str, row_num: int, col_num: int, seat_code: str, priority: int
    ) -> dict[str, Any]: ...
    async def cancel_booking(self, booking_id: int) -> dict[str, Any] | None: ...
    async def reactivate_booking(self, booking_id: int) -> dict[str, Any] | None: ...
    async def insert_waitlist(
        self, venue_id: int, customer_id: str, customer_name: str, priority: int, position: int
    ) -> dict[str, Any]: ...
    async def mark_waitlist_assigned(self, waitlist_id: int) -> None: ...
    async def restore_waitlist_waiting(self, waitlist_id: int) -> None: ...
    async def mark_waitlist_cancelled(self, waitlist_id: int) -> None: ...
    async def sync_waitlist_positions(self, venue_id: int, ordered_waitlist_ids: list[int]) -> None: ...
    async def append_action_log(
        self,
        venue_id: int,
        action_type: str,
        booking_id: int | None,
        secondary_booking_id: int | None,
        waitlist_id: int | None,
        customer_id: str | None,
        customer_name: str | None,
        seat_code: str | None,
        row_num: int | None,
        col_num: int | None,
        payload: dict[str, Any],
    ) -> int: ...
    async def mark_action_undone(self, action_id: int) -> None: ...
    async def reset_venue(self, venue_id: int) -> None: ...


class PostgresRepository:
    """Async repository backed by Neon PostgreSQL via asyncpg."""

    storage_mode = "neon_postgres"

    def __init__(self, pool: asyncpg.Pool) -> None:
        self.pool = pool

    async def list_venues(self) -> list[dict[str, Any]]:
        sql = """
            SELECT v.id, v.name, v.venue_type, v.total_rows, v.total_cols, v.description, v.created_at,
                   COUNT(s.id) FILTER (WHERE s.status = 'booked') AS booked_count,
                   COUNT(s.id) AS total_seats
            FROM venues v
            LEFT JOIN seats s ON s.venue_id = v.id
            GROUP BY v.id
            ORDER BY v.id ASC
        """
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(sql)
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "venue_type": r["venue_type"],
                "total_rows": r["total_rows"],
                "total_cols": r["total_cols"],
                "description": r["description"] or "",
                "total_seats": r["total_seats"] or (r["total_rows"] * r["total_cols"]),
                "booked_seats": r["booked_count"] or 0,
                "created_at": _iso(r["created_at"]),
            }
            for r in rows
        ]

    async def get_venue(self, venue_id: int) -> dict[str, Any] | None:
        sql = """
            SELECT id, name, venue_type, total_rows, total_cols, description, created_at
            FROM venues WHERE id = $1
        """
        async with self.pool.acquire() as conn:
            r = await conn.fetchrow(sql, venue_id)
        if not r:
            return None
        return {
            "id": r["id"],
            "name": r["name"],
            "venue_type": r["venue_type"],
            "total_rows": r["total_rows"],
            "total_cols": r["total_cols"],
            "description": r["description"] or "",
            "created_at": _iso(r["created_at"]),
        }

    async def create_venue(
        self, name: str, venue_type: str, total_rows: int, total_cols: int, description: str
    ) -> dict[str, Any]:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    INSERT INTO venues (name, venue_type, total_rows, total_cols, description)
                    VALUES ($1, $2, $3, $4, $5)
                    RETURNING id, name, venue_type, total_rows, total_cols, description, created_at
                    """,
                    name,
                    venue_type,
                    total_rows,
                    total_cols,
                    description,
                )
                venue_id = row["id"]
                seat_rows = [
                    (venue_id, r, c, make_seat_code(r, c), "available")
                    for r in range(total_rows)
                    for c in range(total_cols)
                ]
                await conn.executemany(
                    """
                    INSERT INTO seats (venue_id, row_num, col_num, seat_code, status)
                    VALUES ($1, $2, $3, $4, $5)
                    """,
                    seat_rows,
                )
        return {
            "id": row["id"],
            "name": row["name"],
            "venue_type": row["venue_type"],
            "total_rows": row["total_rows"],
            "total_cols": row["total_cols"],
            "description": row["description"] or "",
            "created_at": _iso(row["created_at"]),
        }

    async def load_venue_records(self, venue_id: int) -> dict[str, Any]:
        async with self.pool.acquire() as conn:
            bookings = await conn.fetch(
                """
                SELECT id, venue_id, customer_id, customer_name, seat_code, row_num, col_num,
                       status, priority, booked_at, cancelled_at
                FROM bookings
                WHERE venue_id = $1 AND status = 'active'
                ORDER BY id ASC
                """,
                venue_id,
            )
            waitlist = await conn.fetch(
                """
                SELECT id, venue_id, customer_id, customer_name, priority, position, status, joined_at
                FROM waitlist
                WHERE venue_id = $1 AND status = 'waiting'
                ORDER BY priority DESC, id ASC
                """,
                venue_id,
            )
            actions = await conn.fetch(
                """
                SELECT id, venue_id, action_type, booking_id, secondary_booking_id, waitlist_id,
                       customer_id, customer_name, seat_code, row_num, col_num, payload, performed_at
                FROM action_log
                WHERE venue_id = $1 AND undone = FALSE
                ORDER BY id ASC
                """,
                venue_id,
            )

        return {
            "bookings": [
                {
                    "booking_id": r["id"],
                    "venue_id": r["venue_id"],
                    "customer_id": r["customer_id"],
                    "customer_name": r["customer_name"],
                    "seat_code": r["seat_code"],
                    "row": r["row_num"],
                    "col": r["col_num"],
                    "display_row": r["row_num"] + 1,
                    "display_col": r["col_num"] + 1,
                    "status": r["status"],
                    "priority": r["priority"],
                    "booked_at": _iso(r["booked_at"]),
                    "cancelled_at": _iso(r["cancelled_at"]),
                }
                for r in bookings
            ],
            "waitlist": [
                {
                    "waitlist_id": r["id"],
                    "venue_id": r["venue_id"],
                    "customer_id": r["customer_id"],
                    "customer_name": r["customer_name"],
                    "priority": r["priority"],
                    "position": r["position"],
                    "status": r["status"],
                    "joined_at": _iso(r["joined_at"]),
                }
                for r in waitlist
            ],
            "actions": [
                {
                    "action_id": r["id"],
                    "venue_id": r["venue_id"],
                    "action_type": r["action_type"],
                    "booking_id": r["booking_id"],
                    "secondary_booking_id": r["secondary_booking_id"],
                    "waitlist_id": r["waitlist_id"],
                    "customer_id": r["customer_id"],
                    "customer_name": r["customer_name"],
                    "seat_code": r["seat_code"],
                    "row": r["row_num"],
                    "col": r["col_num"],
                    "payload": json.loads(r["payload"]) if isinstance(r["payload"], str) else dict(r["payload"] or {}),
                    "performed_at": _iso(r["performed_at"]),
                }
                for r in actions
            ],
        }

    async def insert_booking(
        self,
        venue_id: int,
        customer_id: str,
        customer_name: str,
        row_num: int,
        col_num: int,
        seat_code: str,
        priority: int,
    ) -> dict[str, Any]:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                seat = await conn.fetchrow(
                    """
                    UPDATE seats
                    SET status = 'booked'
                    WHERE venue_id = $1 AND row_num = $2 AND col_num = $3 AND status = 'available'
                    RETURNING id
                    """,
                    venue_id,
                    row_num,
                    col_num,
                )
                if not seat:
                    raise ValueError(f"Seat {seat_code} is unavailable in database.")

                row = await conn.fetchrow(
                    """
                    INSERT INTO bookings (venue_id, customer_id, customer_name, seat_id, seat_code, row_num, col_num, status, priority)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, 'active', $8)
                    RETURNING id, venue_id, customer_id, customer_name, seat_code, row_num, col_num, status, priority, booked_at
                    """,
                    venue_id,
                    customer_id,
                    customer_name,
                    seat["id"],
                    seat_code,
                    row_num,
                    col_num,
                    priority,
                )
        return {
            "booking_id": row["id"],
            "venue_id": row["venue_id"],
            "customer_id": row["customer_id"],
            "customer_name": row["customer_name"],
            "seat_code": row["seat_code"],
            "row": row["row_num"],
            "col": row["col_num"],
            "display_row": row["row_num"] + 1,
            "display_col": row["col_num"] + 1,
            "status": row["status"],
            "priority": row["priority"],
            "booked_at": _iso(row["booked_at"]),
            "cancelled_at": None,
        }

    async def cancel_booking(self, booking_id: int) -> dict[str, Any] | None:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    UPDATE bookings
                    SET status = 'cancelled', cancelled_at = NOW()
                    WHERE id = $1 AND status = 'active'
                    RETURNING id, venue_id, seat_id, customer_id, customer_name, seat_code, row_num, col_num, priority, booked_at, cancelled_at
                    """,
                    booking_id,
                )
                if not row:
                    return None
                await conn.execute(
                    "UPDATE seats SET status = 'available' WHERE id = $1",
                    row["seat_id"],
                )
        return {
            "booking_id": row["id"],
            "venue_id": row["venue_id"],
            "customer_id": row["customer_id"],
            "customer_name": row["customer_name"],
            "seat_code": row["seat_code"],
            "row": row["row_num"],
            "col": row["col_num"],
            "display_row": row["row_num"] + 1,
            "display_col": row["col_num"] + 1,
            "status": "cancelled",
            "priority": row["priority"],
            "booked_at": _iso(row["booked_at"]),
            "cancelled_at": _iso(row["cancelled_at"]),
        }

    async def reactivate_booking(self, booking_id: int) -> dict[str, Any] | None:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    UPDATE bookings
                    SET status = 'active', cancelled_at = NULL
                    WHERE id = $1 AND status = 'cancelled'
                    RETURNING id, venue_id, seat_id, customer_id, customer_name, seat_code, row_num, col_num, priority, booked_at
                    """,
                    booking_id,
                )
                if not row:
                    return None
                await conn.execute(
                    "UPDATE seats SET status = 'booked' WHERE id = $1",
                    row["seat_id"],
                )
        return {
            "booking_id": row["id"],
            "venue_id": row["venue_id"],
            "customer_id": row["customer_id"],
            "customer_name": row["customer_name"],
            "seat_code": row["seat_code"],
            "row": row["row_num"],
            "col": row["col_num"],
            "display_row": row["row_num"] + 1,
            "display_col": row["col_num"] + 1,
            "status": "active",
            "priority": row["priority"],
            "booked_at": _iso(row["booked_at"]),
            "cancelled_at": None,
        }

    async def insert_waitlist(
        self, venue_id: int, customer_id: str, customer_name: str, priority: int, position: int
    ) -> dict[str, Any]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO waitlist (venue_id, customer_id, customer_name, priority, position, status)
                VALUES ($1, $2, $3, $4, $5, 'waiting')
                RETURNING id, venue_id, customer_id, customer_name, priority, position, status, joined_at
                """,
                venue_id,
                customer_id,
                customer_name,
                priority,
                position,
            )
        return {
            "waitlist_id": row["id"],
            "venue_id": row["venue_id"],
            "customer_id": row["customer_id"],
            "customer_name": row["customer_name"],
            "priority": row["priority"],
            "position": row["position"],
            "status": row["status"],
            "joined_at": _iso(row["joined_at"]),
        }

    async def mark_waitlist_assigned(self, waitlist_id: int) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE waitlist SET status = 'assigned', assigned_at = NOW() WHERE id = $1",
                waitlist_id,
            )

    async def restore_waitlist_waiting(self, waitlist_id: int) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE waitlist SET status = 'waiting', assigned_at = NULL WHERE id = $1",
                waitlist_id,
            )

    async def mark_waitlist_cancelled(self, waitlist_id: int) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE waitlist SET status = 'cancelled' WHERE id = $1",
                waitlist_id,
            )

    async def sync_waitlist_positions(
        self, venue_id: int, ordered_waitlist_ids: list[int]
    ) -> None:
        if not ordered_waitlist_ids:
            return
        updates = [(idx, wid, venue_id) for idx, wid in enumerate(ordered_waitlist_ids, start=1)]
        async with self.pool.acquire() as conn:
            await conn.executemany(
                "UPDATE waitlist SET position = $1 WHERE id = $2 AND venue_id = $3",
                updates,
            )

    async def append_action_log(
        self,
        venue_id: int,
        action_type: str,
        booking_id: int | None,
        secondary_booking_id: int | None,
        waitlist_id: int | None,
        customer_id: str | None,
        customer_name: str | None,
        seat_code: str | None,
        row_num: int | None,
        col_num: int | None,
        payload: dict[str, Any],
    ) -> int:
        async with self.pool.acquire() as conn:
            action_id = await conn.fetchval(
                """
                INSERT INTO action_log (
                    venue_id, action_type, booking_id, secondary_booking_id, waitlist_id,
                    customer_id, customer_name, seat_code, row_num, col_num, payload
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11::jsonb)
                RETURNING id
                """,
                venue_id,
                action_type,
                booking_id,
                secondary_booking_id,
                waitlist_id,
                customer_id,
                customer_name,
                seat_code,
                row_num,
                col_num,
                json.dumps(payload),
            )
        return int(action_id)

    async def mark_action_undone(self, action_id: int) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute("UPDATE action_log SET undone = TRUE WHERE id = $1", action_id)

    async def reset_venue(self, venue_id: int) -> None:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute("DELETE FROM action_log WHERE venue_id = $1", venue_id)
                await conn.execute("DELETE FROM waitlist WHERE venue_id = $1", venue_id)
                await conn.execute("DELETE FROM bookings WHERE venue_id = $1", venue_id)
                await conn.execute("UPDATE seats SET status = 'available' WHERE venue_id = $1", venue_id)


class MemoryRepository:
    """
    In-memory fallback repository matching PostgresRepository's async contract.
    Used only when DATABASE_URL is unset (for local quick-start & pytest).
    """

    storage_mode = "in_memory_demo"

    def __init__(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self._venues: dict[int, dict[str, Any]] = {
            1: {
                "id": 1,
                "name": "Galaxy Cinema Hall",
                "venue_type": "cinema",
                "total_rows": 8,
                "total_cols": 12,
                "description": "8x12 curved cinema auditorium (96 seats)",
                "created_at": now,
            },
            2: {
                "id": 2,
                "name": "SMIU Lecture Hall CSC-102",
                "venue_type": "university",
                "total_rows": 6,
                "total_cols": 10,
                "description": "6x10 university lecture theater (60 seats)",
                "created_at": now,
            },
            3: {
                "id": 3,
                "name": "Grand Event Hall",
                "venue_type": "event_hall",
                "total_rows": 10,
                "total_cols": 15,
                "description": "10x15 main convention & event hall (150 seats)",
                "created_at": now,
            },
        }
        self._next_venue_id = 4
        self._bookings: dict[int, dict[str, Any]] = {}
        self._next_booking_id = 1
        self._waitlist: dict[int, dict[str, Any]] = {}
        self._next_waitlist_id = 1
        self._actions: dict[int, dict[str, Any]] = {}
        self._next_action_id = 1

    async def list_venues(self) -> list[dict[str, Any]]:
        result = []
        for v in sorted(self._venues.values(), key=lambda x: x["id"]):
            booked = sum(
                1
                for b in self._bookings.values()
                if b["venue_id"] == v["id"] and b["status"] == "active"
            )
            result.append(
                {
                    **v,
                    "total_seats": v["total_rows"] * v["total_cols"],
                    "booked_seats": booked,
                }
            )
        return result

    async def get_venue(self, venue_id: int) -> dict[str, Any] | None:
        v = self._venues.get(venue_id)
        return dict(v) if v else None

    async def create_venue(
        self, name: str, venue_type: str, total_rows: int, total_cols: int, description: str
    ) -> dict[str, Any]:
        for v in self._venues.values():
            if v["name"].lower() == name.strip().lower():
                raise ValueError(f"Venue '{name}' already exists.")
        vid = self._next_venue_id
        self._next_venue_id += 1
        venue = {
            "id": vid,
            "name": name.strip(),
            "venue_type": venue_type,
            "total_rows": total_rows,
            "total_cols": total_cols,
            "description": description,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._venues[vid] = venue
        return dict(venue)

    async def load_venue_records(self, venue_id: int) -> dict[str, Any]:
        bookings = [
            dict(b)
            for b in sorted(self._bookings.values(), key=lambda x: x["booking_id"])
            if b["venue_id"] == venue_id and b["status"] == "active"
        ]
        waitlist = [
            dict(w)
            for w in sorted(
                self._waitlist.values(),
                key=lambda x: (-int(x.get("priority", 1)), int(x["waitlist_id"])),
            )
            if w["venue_id"] == venue_id and w["status"] == "waiting"
        ]
        actions = [
            dict(a)
            for a in sorted(self._actions.values(), key=lambda x: x["action_id"])
            if a["venue_id"] == venue_id and not a["undone"]
        ]
        return {"bookings": bookings, "waitlist": waitlist, "actions": actions}

    async def insert_booking(
        self,
        venue_id: int,
        customer_id: str,
        customer_name: str,
        row_num: int,
        col_num: int,
        seat_code: str,
        priority: int,
    ) -> dict[str, Any]:
        bid = self._next_booking_id
        self._next_booking_id += 1
        rec = {
            "booking_id": bid,
            "venue_id": venue_id,
            "customer_id": customer_id,
            "customer_name": customer_name,
            "seat_code": seat_code,
            "row": row_num,
            "col": col_num,
            "display_row": row_num + 1,
            "display_col": col_num + 1,
            "status": "active",
            "priority": priority,
            "booked_at": datetime.now(timezone.utc).isoformat(),
            "cancelled_at": None,
        }
        self._bookings[bid] = rec
        return dict(rec)

    async def cancel_booking(self, booking_id: int) -> dict[str, Any] | None:
        rec = self._bookings.get(booking_id)
        if not rec or rec["status"] != "active":
            return None
        rec["status"] = "cancelled"
        rec["cancelled_at"] = datetime.now(timezone.utc).isoformat()
        return dict(rec)

    async def reactivate_booking(self, booking_id: int) -> dict[str, Any] | None:
        rec = self._bookings.get(booking_id)
        if not rec or rec["status"] != "cancelled":
            return None
        rec["status"] = "active"
        rec["cancelled_at"] = None
        return dict(rec)

    async def insert_waitlist(
        self, venue_id: int, customer_id: str, customer_name: str, priority: int, position: int
    ) -> dict[str, Any]:
        wid = self._next_waitlist_id
        self._next_waitlist_id += 1
        entry = {
            "waitlist_id": wid,
            "venue_id": venue_id,
            "customer_id": customer_id,
            "customer_name": customer_name,
            "priority": priority,
            "position": position,
            "status": "waiting",
            "joined_at": datetime.now(timezone.utc).isoformat(),
        }
        self._waitlist[wid] = entry
        return dict(entry)

    async def mark_waitlist_assigned(self, waitlist_id: int) -> None:
        if waitlist_id in self._waitlist:
            self._waitlist[waitlist_id]["status"] = "assigned"

    async def restore_waitlist_waiting(self, waitlist_id: int) -> None:
        if waitlist_id in self._waitlist:
            self._waitlist[waitlist_id]["status"] = "waiting"

    async def mark_waitlist_cancelled(self, waitlist_id: int) -> None:
        if waitlist_id in self._waitlist:
            self._waitlist[waitlist_id]["status"] = "cancelled"

    async def sync_waitlist_positions(
        self, venue_id: int, ordered_waitlist_ids: list[int]
    ) -> None:
        for idx, wid in enumerate(ordered_waitlist_ids, start=1):
            entry = self._waitlist.get(wid)
            if entry and entry["venue_id"] == venue_id:
                entry["position"] = idx

    async def append_action_log(
        self,
        venue_id: int,
        action_type: str,
        booking_id: int | None,
        secondary_booking_id: int | None,
        waitlist_id: int | None,
        customer_id: str | None,
        customer_name: str | None,
        seat_code: str | None,
        row_num: int | None,
        col_num: int | None,
        payload: dict[str, Any],
    ) -> int:
        aid = self._next_action_id
        self._next_action_id += 1
        self._actions[aid] = {
            "action_id": aid,
            "venue_id": venue_id,
            "action_type": action_type,
            "booking_id": booking_id,
            "secondary_booking_id": secondary_booking_id,
            "waitlist_id": waitlist_id,
            "customer_id": customer_id,
            "customer_name": customer_name,
            "seat_code": seat_code,
            "row": row_num,
            "col": col_num,
            "payload": dict(payload),
            "performed_at": datetime.now(timezone.utc).isoformat(),
            "undone": False,
        }
        return aid

    async def mark_action_undone(self, action_id: int) -> None:
        if action_id in self._actions:
            self._actions[action_id]["undone"] = True

    async def reset_venue(self, venue_id: int) -> None:
        self._bookings = {k: v for k, v in self._bookings.items() if v["venue_id"] != venue_id}
        self._waitlist = {k: v for k, v in self._waitlist.items() if v["venue_id"] != venue_id}
        self._actions = {k: v for k, v in self._actions.items() if v["venue_id"] != venue_id}
