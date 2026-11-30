"""
LIFO Stack ADT for Action History & Undo Operations.

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Assignment 1 Q1-Q2 & Lab 7):
- Linked-list stack implementation matching Lab 7:
  - TOP pointer tracks the most recent node; empty stack has TOP = NULL.
  - push(item): Check Overflow (size >= MAX_SIZE), then newNode.next = TOP; TOP = newNode.
  - pop(): Check Underflow (TOP == NULL -> 'Stack Underflow! Cannot pop from empty stack.'),
    then temp = TOP; TOP = TOP->NEXT; delete temp.
  - peek(): Return TOP->DATA without removing.
  - display(): Print/return elements from TOP to bottom.
"""

from __future__ import annotations

from typing import Any


class StackNode:
    """Node in the linked Undo Stack."""

    _addr_counter = 4000

    def __init__(self, data: dict[str, Any]) -> None:
        StackNode._addr_counter += 4
        self.address: str = f"@{StackNode._addr_counter}"
        self.data: dict[str, Any] = dict(data)
        self.next: StackNode | None = None


class UndoStack:
    """LIFO Stack storing reversible booking/cancellation actions."""

    def __init__(self, max_size: int = 50) -> None:
        self.max_size: int = max_size
        self.top: StackNode | None = None
        self.size: int = 0

    def is_empty(self) -> bool:
        return self.top is None

    def is_full(self) -> bool:
        return self.size >= self.max_size

    def _snapshot(self) -> str:
        if self.top is None:
            return "TOP -> NULL (Empty Stack)"
        parts: list[str] = []
        cur = self.top
        limit = 8
        while cur is not None and limit > 0:
            action = cur.data.get("action_type", "action")
            seat = cur.data.get("seat_code", "?")
            parts.append(f"[{action}:{seat}@{cur.address}]")
            cur = cur.next
            limit -= 1
        suffix = " -> ..." if cur is not None else " -> NULL"
        return "TOP -> " + " -> ".join(parts) + suffix

    def push(self, action: dict[str, Any]) -> dict[str, Any]:
        """
        Push an action onto TOP of the stack with explicit Overflow check.
        """
        before = self._snapshot()
        if self.is_full():
            return {
                "success": False,
                "overflow": True,
                "error": f"Stack Overflow! Cannot push — Undo stack reached MAX_SIZE ({self.max_size}).",
                "before": before,
                "after": before,
                "stack_size": self.size,
            }

        before_top_label = (
            f"{self.top.data.get('action_type')}:{self.top.data.get('seat_code')}@{self.top.address}"
            if self.top
            else "NULL"
        )
        new_node = StackNode(action)
        new_node.next = self.top
        self.top = new_node
        self.size += 1

        return {
            "success": True,
            "overflow": False,
            "structure": "Stack (LIFO — Linked Implementation)",
            "operation": "push",
            "pushed": dict(action),
            "before": before,
            "pointer_changes": [
                f"Check overflow: size ({self.size - 1}) < MAX_SIZE ({self.max_size})",
                f"Create NEW node {action.get('action_type')}:{action.get('seat_code')}@{new_node.address}",
                f"Set NEW->NEXT = old TOP ({before_top_label})",
                f"Set TOP = NEW ({new_node.address})",
            ],
            "after": self._snapshot(),
            "stack_size": self.size,
        }

    def pop(self) -> dict[str, Any]:
        """
        Pop and return the TOP action with explicit Underflow check.
        """
        before = self._snapshot()
        if self.is_empty():
            return {
                "success": False,
                "underflow": True,
                "error": "Stack Underflow! Cannot pop from empty stack.",
                "before": before,
                "after": before,
                "stack_size": 0,
            }

        assert self.top is not None
        temp = self.top
        popped_data = dict(temp.data)
        self.top = self.top.next
        self.size -= 1

        new_top_label = (
            f"{self.top.data.get('action_type')}:{self.top.data.get('seat_code')}@{self.top.address}"
            if self.top
            else "NULL"
        )
        return {
            "success": True,
            "underflow": False,
            "structure": "Stack (LIFO — Linked Implementation)",
            "operation": "pop",
            "popped": popped_data,
            "before": before,
            "pointer_changes": [
                "Check underflow: TOP != NULL",
                f"Set TEMP = TOP ({temp.address})",
                f"Set TOP = TOP->NEXT ({new_top_label})",
                f"Free TEMP ({temp.address}) and return popped action",
            ],
            "after": self._snapshot(),
            "stack_size": self.size,
        }

    def peek(self) -> dict[str, Any] | None:
        """Lab 7 Task 4: Return TOP element without removing (None if empty)."""
        if self.is_empty():
            return None
        assert self.top is not None
        return dict(self.top.data)

    def display(self) -> list[dict[str, Any]]:
        """Lab 7 Task 1: Return stack contents from TOP to bottom."""
        items: list[dict[str, Any]] = []
        current = self.top
        level = 0
        while current is not None:
            items.append(
                {
                    "stack_index": level,
                    "is_top": level == 0,
                    "address": current.address,
                    "next_address": current.next.address if current.next else "NULL",
                    **current.data,
                }
            )
            current = current.next
            level += 1
        return items

    def clear(self) -> None:
        self.top = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        return {
            "top_address": self.top.address if self.top else "NULL",
            "tos": self.size,             # Lecture 3 Slide 28/41-42 notation: TOS
            "maxstk": self.max_size,      # Lecture 3 Slide 28/41 notation: MAXSTK
            "size": self.size,
            "max_size": self.max_size,
            "is_empty": self.is_empty(),
            "is_full": self.is_full(),
            "chain": self._snapshot(),
            "items": self.display(),
        }
