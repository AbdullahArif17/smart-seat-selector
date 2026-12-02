"""
Waiting Queue ADT (Priority Queue + FIFO Tie-Breaker).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 4 Slides 32-44 & Assignment 1 Q3):
- Priority Queue orders entries by priority descending (e.g. 3=Faculty/VIP,
  2=Priority/Senior, 1=Standard), keeping FIFO order for equal priorities:
  - FRONT points to the highest-priority (earliest among ties) waiting customer.
  - REAR points to the lowest-priority (latest among ties) waiting customer.
  - enqueue(item): Check Overflow (size >= MAX_SIZE), then insert ahead of lower priorities.
  - dequeue(): Check Underflow (FRONT == NULL), then remove and return FRONT.
- When all entries share the same priority, this reduces cleanly to FIFO.
"""

from __future__ import annotations

from typing import Any


class QueueNode:
    """Node in the FIFO Waiting Queue."""

    _addr_counter = 5000

    def __init__(self, data: dict[str, Any]) -> None:
        QueueNode._addr_counter += 4
        self.address: str = f"@{QueueNode._addr_counter}"
        self.data: dict[str, Any] = dict(data)
        self.next: QueueNode | None = None


class WaitingQueue:
    """Waiting Queue with priority ordering (FIFO tie-breaker) and Overflow/Underflow checks."""

    def __init__(self, max_size: int = 100) -> None:
        self.max_size: int = max_size
        self.front: QueueNode | None = None
        self.rear: QueueNode | None = None
        self.size: int = 0

    def is_empty(self) -> bool:
        return self.front is None

    def is_full(self) -> bool:
        return self.size >= self.max_size

    @staticmethod
    def _prio(data: dict[str, Any]) -> int:
        return int(data.get("priority", 1) or 1)

    def _renumber_positions(self) -> None:
        cur = self.front
        pos = 1
        while cur is not None:
            cur.data["position"] = pos
            cur = cur.next
            pos += 1

    def preview_insert_position(self, priority: int) -> int:
        """Return 1-based queue position where a new entry of `priority` will be placed."""
        prio = int(priority or 1)
        pos = 1
        cur = self.front
        while cur is not None and self._prio(cur.data) >= prio:
            cur = cur.next
            pos += 1
        return pos

    def _snapshot(self) -> str:
        if self.front is None:
            return "FRONT=-1, REAR=-1 (Queue Empty)"
        parts: list[str] = []
        cur = self.front
        limit = 10
        while cur is not None and limit > 0:
            prio = self._prio(cur.data)
            parts.append(
                f"[{cur.data.get('customer_name')} ({cur.data.get('customer_id')}, P{prio})@{cur.address}]"
            )
            cur = cur.next
            limit -= 1
        suffix = " -> ..." if cur is not None else " -> NULL"
        return f"FRONT -> " + " -> ".join(parts) + suffix + f" (REAR={self.rear.address if self.rear else 'NULL'})"

    def contains_customer(self, customer_id: str) -> dict[str, Any] | None:
        """Linear scan of the queue to prevent duplicate waitlist entries."""
        target = customer_id.strip().upper()
        cur = self.front
        pos = 1
        while cur is not None:
            if str(cur.data.get("customer_id", "")).strip().upper() == target:
                return {"position": pos, **cur.data}
            cur = cur.next
            pos += 1
        return None

    def _should_pass(
        self,
        existing: QueueNode,
        new_prio: int,
        new_id: int | None,
        *,
        undo_restore: bool,
    ) -> bool:
        ex_prio = self._prio(existing.data)
        if ex_prio > new_prio:
            return True
        if ex_prio < new_prio:
            return False
        if undo_restore:
            ex_id = existing.data.get("waitlist_id")
            if ex_id is not None and new_id is not None:
                return int(ex_id) < new_id
            return False
        return True

    def _insert_node(
        self, new_node: QueueNode, *, undo_restore: bool = False
    ) -> tuple[int, list[str]]:
        new_prio = self._prio(new_node.data)
        raw_id = new_node.data.get("waitlist_id")
        new_id = int(raw_id) if raw_id is not None else None
        cname = new_node.data.get("customer_name")

        if self.front is None or self.rear is None:
            self.front = new_node
            self.rear = new_node
            self.size += 1
            self._renumber_positions()
            return 1, [
                "Queue was empty (FRONT = NULL, REAR = NULL)",
                f"Create NEW node {cname} (P{new_prio})@{new_node.address}",
                f"Set FRONT = REAR = NEW ({new_node.address})  [indices: front=0, rear=0]",
            ]

        if not self._should_pass(self.front, new_prio, new_id, undo_restore=undo_restore):
            old_front = self.front
            old_prio = self._prio(old_front.data)
            new_node.next = old_front
            self.front = new_node
            self.size += 1
            self._renumber_positions()
            return 1, [
                f"Priority P{new_prio} moves ahead of current FRONT (P{old_prio})@{old_front.address}",
                f"Create NEW node {cname} (P{new_prio})@{new_node.address}",
                f"Set NEW->NEXT = old FRONT ({old_front.address}) and FRONT = NEW ({new_node.address})",
            ]

        pre = self.front
        cur = self.front.next
        pos = 2
        while cur is not None and self._should_pass(
            cur, new_prio, new_id, undo_restore=undo_restore
        ):
            pre = cur
            cur = cur.next
            pos += 1

        if cur is None:
            old_rear = self.rear
            old_rear.next = new_node
            self.rear = new_node
            self.size += 1
            self._renumber_positions()
            return pos, [
                f"Create NEW node {cname} (P{new_prio})@{new_node.address}",
                f"Set old REAR->NEXT = NEW ({old_rear.address}->NEXT = {new_node.address})",
                f"Set REAR = NEW ({new_node.address})  [rear moves forward to {self.size - 1}]",
            ]

        new_node.next = cur
        pre.next = new_node
        self.size += 1
        self._renumber_positions()
        return pos, [
            f"Create NEW node {cname} (P{new_prio})@{new_node.address}",
            f"Priority P{new_prio} > P{self._prio(cur.data)} at position #{pos}: insert after {pre.address}",
            f"Set NEW->NEXT = {cur.address} and {pre.address}->NEXT = {new_node.address}",
        ]

    def enqueue(self, customer: dict[str, Any]) -> dict[str, Any]:
        """
        Insert customer by priority descending (P3 VIP before P2 Priority before P1 Standard),
        preserving FIFO arrival order when priorities match.
        """
        before = self._snapshot()
        if self.is_full():
            return {
                "success": False,
                "overflow": True,
                "error": f"Queue Overflow! Waiting list reached MAX_SIZE ({self.max_size}).",
                "before": before,
                "after": before,
                "size": self.size,
            }

        new_node = QueueNode(customer)
        pos, changes = self._insert_node(new_node, undo_restore=False)
        return {
            "success": True,
            "overflow": False,
            "structure": "Priority Waiting Queue (Priority DESC, FIFO Ties)",
            "operation": "enqueue",
            "customer": dict(new_node.data),
            "position": pos,
            "before": before,
            "pointer_changes": changes,
            "after": self._snapshot(),
            "size": self.size,
        }

    def enqueue_front(self, customer: dict[str, Any]) -> dict[str, Any]:
        """
        Restore a dequeued customer back into priority order (used by Undo).
        """
        new_node = QueueNode(customer)
        pos, _ = self._insert_node(new_node, undo_restore=True)
        return {
            "success": True,
            "customer": dict(new_node.data),
            "position": pos,
            "size": self.size,
        }

    def dequeue(self) -> dict[str, Any]:
        """
        Remove and return the customer at FRONT of the queue (highest priority, earliest among ties).
        Checks Queue Underflow when empty.
        """
        before = self._snapshot()
        if self.is_empty():
            return {
                "success": False,
                "underflow": True,
                "error": "Queue Underflow! Waiting list is empty.",
                "customer": None,
                "before": before,
                "after": before,
                "size": 0,
            }

        assert self.front is not None
        temp = self.front
        dequeued = dict(temp.data)
        self.front = self.front.next
        if self.front is None:
            self.rear = None
            next_msg = "Queue became empty -> set FRONT = NULL, REAR = NULL"
        else:
            next_msg = f"Set FRONT = FRONT->NEXT ({self.front.address})"

        self.size -= 1
        self._renumber_positions()
        return {
            "success": True,
            "underflow": False,
            "structure": "Priority Waiting Queue (Priority DESC, FIFO Ties)",
            "operation": "dequeue",
            "customer": dequeued,
            "before": before,
            "pointer_changes": [
                f"Set TEMP = FRONT ({dequeued.get('customer_name')} (P{self._prio(dequeued)})@{temp.address})",
                next_msg,
                f"Free TEMP ({temp.address}) and assign freed seat to {dequeued.get('customer_name')}",
            ],
            "after": self._snapshot(),
            "size": self.size,
        }

    def remove_by_customer(self, customer_id: str) -> dict[str, Any] | None:
        """Remove a specific waiting customer (e.g., when undoing a waitlist join)."""
        target = customer_id.strip().upper()
        pre: QueueNode | None = None
        cur: QueueNode | None = self.front
        while cur is not None:
            if str(cur.data.get("customer_id", "")).strip().upper() == target:
                if pre is None:
                    self.front = cur.next
                else:
                    pre.next = cur.next
                if cur is self.rear:
                    self.rear = pre
                self.size -= 1
                self._renumber_positions()
                return dict(cur.data)
            pre = cur
            cur = cur.next
        return None

    def peek_front(self) -> dict[str, Any] | None:
        if self.is_empty():
            return None
        assert self.front is not None
        return dict(self.front.data)

    def display(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        cur = self.front
        pos = 1
        while cur is not None:
            items.append(
                {
                    **cur.data,
                    "priority": self._prio(cur.data),
                    "position": pos,
                    "is_front": cur is self.front,
                    "is_rear": cur is self.rear,
                    "address": cur.address,
                    "next_address": cur.next.address if cur.next else "NULL",
                }
            )
            cur = cur.next
            pos += 1
        return items

    def clear(self) -> None:
        self.front = None
        self.rear = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        return {
            "front_index": 0 if self.size > 0 else -1,
            "rear_index": self.size - 1 if self.size > 0 else -1,
            "count": self.size,           # Lecture 4 Slide 23-24 Circular Queue COUNT
            "maxsize": self.max_size,     # Lecture 4 Slide 23-24 MAXSIZE
            "front_address": self.front.address if self.front else "NULL",
            "rear_address": self.rear.address if self.rear else "NULL",
            "size": self.size,
            "max_size": self.max_size,
            "is_empty": self.is_empty(),
            "is_full": self.is_full(),
            "chain": self._snapshot(),
            "items": self.display(),
        }
