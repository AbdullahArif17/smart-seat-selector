"""
FIFO Queue ADT for Waiting List Management.

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 2 p. 16 & Assignment 1 Q3):
- Queue follows First-In, First-Out (FIFO) discipline:
  - FRONT points to the earliest waiting customer (next to be served).
  - REAR points to the latest waiting customer.
  - enqueue(item): Check Overflow (size >= MAX_SIZE), then insert at REAR.
  - dequeue(): Check Underflow (FRONT == NULL), then remove and return FRONT.
- When all seats in a venue are booked, customers join the waiting queue.
- Upon cancellation of an active booking, the FRONT waiting customer is automatically
  dequeued and assigned to the newly freed seat.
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
    """FIFO Waiting Queue with front/rear tracking and Overflow/Underflow checks."""

    def __init__(self, max_size: int = 100) -> None:
        self.max_size: int = max_size
        self.front: QueueNode | None = None
        self.rear: QueueNode | None = None
        self.size: int = 0

    def is_empty(self) -> bool:
        return self.front is None

    def is_full(self) -> bool:
        return self.size >= self.max_size

    def _snapshot(self) -> str:
        if self.front is None:
            return "FRONT=-1, REAR=-1 (Queue Empty)"
        parts: list[str] = []
        cur = self.front
        limit = 10
        while cur is not None and limit > 0:
            parts.append(f"[{cur.data.get('customer_name')} ({cur.data.get('customer_id')})@{cur.address}]")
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

    def enqueue(self, customer: dict[str, Any]) -> dict[str, Any]:
        """
        Add customer to the REAR of the queue (FIFO).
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
        if self.rear is None:
            self.front = new_node
            self.rear = new_node
            changes = [
                "Queue was empty (FRONT = NULL, REAR = NULL)",
                f"Create NEW node {customer.get('customer_name')}@{new_node.address}",
                f"Set FRONT = REAR = NEW ({new_node.address})  [indices: front=0, rear=0]",
            ]
        else:
            old_rear = self.rear
            old_rear.next = new_node
            self.rear = new_node
            changes = [
                f"Create NEW node {customer.get('customer_name')}@{new_node.address}",
                f"Set old REAR->NEXT = NEW ({old_rear.address}->NEXT = {new_node.address})",
                f"Set REAR = NEW ({new_node.address})  [rear moves forward to {self.size}]",
            ]

        self.size += 1
        return {
            "success": True,
            "overflow": False,
            "structure": "Queue (FIFO — FRONT & REAR Pointers)",
            "operation": "enqueue",
            "customer": dict(customer),
            "position": self.size,
            "before": before,
            "pointer_changes": changes,
            "after": self._snapshot(),
            "size": self.size,
        }

    def enqueue_front(self, customer: dict[str, Any]) -> dict[str, Any]:
        """
        Restore an accidentally dequeued customer back to FRONT (used exclusively by Undo).
        """
        new_node = QueueNode(customer)
        if self.front is None:
            self.front = new_node
            self.rear = new_node
        else:
            new_node.next = self.front
            self.front = new_node
        self.size += 1
        return {"success": True, "customer": dict(customer), "size": self.size}

    def dequeue(self) -> dict[str, Any]:
        """
        Remove and return the customer at FRONT of the queue.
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
        return {
            "success": True,
            "underflow": False,
            "structure": "Queue (FIFO — FRONT & REAR Pointers)",
            "operation": "dequeue",
            "customer": dequeued,
            "before": before,
            "pointer_changes": [
                f"Set TEMP = FRONT ({dequeued.get('customer_name')}@{temp.address})",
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
                    "position": pos,
                    "is_front": cur is self.front,
                    "is_rear": cur is self.rear,
                    "address": cur.address,
                    "next_address": cur.next.address if cur.next else "NULL",
                    **cur.data,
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
