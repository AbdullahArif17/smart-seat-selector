"""
Binary Max-Heap ADT (Priority Queue Implementation).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 4 Slides 39-44 & Lecture 8):
- Priority Queue ranks entries by Priority (e.g., 3=Faculty/VIP, 2=Priority/Senior, 1=Standard).
- Binary Heap satisfies:
  1) Shape Property: Complete Binary Tree stored in a 1-based array A[1..N].
     - Parent(i) = i // 2
     - Left(i)   = 2 * i
     - Right(i)  = 2 * i + 1
  2) Heap Order Property (Max-Heap): parent priority >= children priorities.
- Operations:
  - insert() -> place at next leaf N+1 and percolateUp (exchange with parent)
  - delete_max() -> replace root A[1] with last leaf A[N] and percolateDown
  - build_heap() -> bottom-up O(N) heapify: for i = N // 2 down to 1: percolateDown(i)
"""

from __future__ import annotations

from typing import Any


class PriorityMaxHeap:
    """1-based array Binary Max-Heap ordered by (priority, -sequence)."""

    def __init__(self) -> None:
        # Index 0 unused sentinel, matching Lecture 8 Slides 11-54
        self._heap: list[dict[str, Any] | None] = [None]
        self._seq: int = 0

    @property
    def size(self) -> int:
        return len(self._heap) - 1

    def _compare_key(self, item: dict[str, Any]) -> tuple[int, int]:
        # Higher priority wins; tie-breaker favors earlier sequence (-seq)
        return (int(item.get("priority", 1)), -int(item.get("_heap_seq", 0)))

    def insert(self, record: dict[str, Any]) -> dict[str, Any]:
        """Insert at next leaf position and percolateUp to restore Max-Heap."""
        self._seq += 1
        entry = {**record, "_heap_seq": self._seq}
        self._heap.append(entry)
        i = self.size
        swaps: list[str] = []

        while i > 1:
            parent = i // 2
            cur_item = self._heap[i]
            par_item = self._heap[parent]
            assert cur_item is not None and par_item is not None
            if self._compare_key(cur_item) > self._compare_key(par_item):
                self._heap[i], self._heap[parent] = par_item, cur_item
                swaps.append(
                    f"PercolateUp: swap A[{i}] (P{cur_item['priority']}:{cur_item.get('seat_code')}) "
                    f"with parent A[{parent}] (P{par_item['priority']}:{par_item.get('seat_code')})"
                )
                i = parent
            else:
                break

        return {
            "operation": "heap_insert",
            "size": self.size,
            "swaps": swaps,
        }

    def _percolate_down(self, idx: int, trace: list[str] | None = None) -> None:
        n = self.size
        i = idx
        while 2 * i <= n:
            left = 2 * i
            right = 2 * i + 1
            largest = left
            left_item = self._heap[left]
            assert left_item is not None
            if right <= n:
                right_item = self._heap[right]
                assert right_item is not None
                if self._compare_key(right_item) > self._compare_key(left_item):
                    largest = right

            cur_item = self._heap[i]
            child_item = self._heap[largest]
            assert cur_item is not None and child_item is not None
            if self._compare_key(child_item) > self._compare_key(cur_item):
                self._heap[i], self._heap[largest] = child_item, cur_item
                if trace is not None:
                    trace.append(
                        f"PercolateDown: swap A[{i}] (P{cur_item['priority']}) with larger child A[{largest}] (P{child_item['priority']})"
                    )
                i = largest
            else:
                break

    def build_heap(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        """Lecture 8 Slides 45-54: O(N) bottom-up BuildHeap (for i = N//2 down to 1)."""
        self._heap = [None]
        self._seq = 0
        for r in records:
            self._seq += 1
            self._heap.append({**r, "_heap_seq": self._seq})

        trace: list[str] = []
        for i in range(self.size // 2, 0, -1):
            self._percolate_down(i, trace=trace)

        return {
            "operation": "build_heap",
            "size": self.size,
            "steps": trace,
        }

    def delete_max(self) -> dict[str, Any] | None:
        """Remove and return root (highest priority), placing last leaf at A[1] and percolating down."""
        if self.size == 0:
            return None
        root_item = self._heap[1]
        last_item = self._heap.pop()
        if self.size >= 1:
            self._heap[1] = last_item
            self._percolate_down(1)
        assert root_item is not None
        return dict(root_item)

    def clear(self) -> None:
        self._heap = [None]
        self._seq = 0

    def _ordered_priority_list(self) -> list[dict[str, Any]]:
        """Non-destructively extract items in descending priority order via delete_max()."""
        snapshot_heap = PriorityMaxHeap()
        snapshot_heap._heap = [dict(item) if item is not None else None for item in self._heap]
        snapshot_heap._seq = self._seq

        ranked: list[dict[str, Any]] = []
        while snapshot_heap.size > 0:
            top = snapshot_heap.delete_max()
            if top is None:
                break
            ranked.append(
                {
                    "rank": len(ranked) + 1,
                    "priority": int(top.get("priority", 1)),
                    "seat_code": top.get("seat_code"),
                    "customer_id": top.get("customer_id"),
                    "customer_name": top.get("customer_name"),
                }
            )
        return ranked

    def to_visual(self) -> dict[str, Any]:
        nodes = []
        for idx in range(1, len(self._heap)):
            item = self._heap[idx]
            if item is None:
                continue
            nodes.append(
                {
                    "index": idx,  # 1-based array index
                    "parent_index": idx // 2 if idx > 1 else None,
                    "left_index": 2 * idx if 2 * idx <= self.size else None,
                    "right_index": 2 * idx + 1 if 2 * idx + 1 <= self.size else None,
                    "priority": item.get("priority", 1),
                    "seat_code": item.get("seat_code"),
                    "customer_id": item.get("customer_id"),
                    "customer_name": item.get("customer_name"),
                }
            )
        return {
            "type": "Max-Heap (1-based array A[1..N])",
            "size": self.size,
            "root": nodes[0] if nodes else None,
            "nodes": nodes,
            "priority_order": self._ordered_priority_list(),
        }
