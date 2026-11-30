"""
Binary Search Tree (BST) ADT & Traversals (Preorder, Inorder, Postorder, Level-Order).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lectures 5 & 6):
- Binary Tree node: left, info/data, right.
- BST Property (Lecture 5 Slide 30-35):
  Left subtree keys < node key < right subtree keys.
  Used in Lecture 5 specifically to detect duplicates in O(log n) instead of O(n^2)/O(n).
- Traversals (Lecture 6 Slides 2-38):
  - Preorder  (N, L, R)
  - Inorder   (L, N, R)  -> produces sorted ascending order
  - Postorder (L, R, N)
  - Level-Order (Queue-based BFS, left-to-right per level)
- BST Deletion (Lecture 6 Slides 39-50):
  1. Leaf node -> remove directly
  2. One child -> bypass node and connect child
  3. Two children -> replace with Inorder Successor (left-most node in right subtree),
     then delete that successor.
"""

from __future__ import annotations

from collections import deque
from typing import Any

from dsa.records import extract_compare_key, extract_query_key


class BSTNode:
    """Binary Search Tree node with left/right child pointers."""

    _addr_counter = 6000

    def __init__(self, key: str, data: dict[str, Any]) -> None:
        BSTNode._addr_counter += 4
        self.address: str = f"@{BSTNode._addr_counter}"
        self.key: str = key
        self.data: dict[str, Any] = dict(data)
        self.left: BSTNode | None = None
        self.right: BSTNode | None = None


class BookingBST:
    """BST index over active bookings (keyed by customer_id by default)."""

    def __init__(self, key_field: str = "customer_id") -> None:
        self.key_field = key_field
        self.root: BSTNode | None = None
        self.size: int = 0

    def insert(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Insert a booking record into the BST (Lecture 5 Slides 34-35 & 61-69).
        Detects duplicate keys in O(h) comparisons.
        """
        raw_key = str(data.get(self.key_field, ""))
        cmp_key = extract_compare_key(data, self.key_field)
        new_node = BSTNode(raw_key, data)

        if self.root is None:
            self.root = new_node
            self.size = 1
            return {
                "structure": f"Binary Search Tree (key={self.key_field})",
                "operation": "bst_insert",
                "duplicate": False,
                "comparisons": 0,
                "path": [f"Tree was empty -> set ROOT = {raw_key}@{new_node.address}"],
            }

        p = self.root
        q: BSTNode | None = None
        path: list[str] = []
        comparisons = 0

        while p is not None:
            q = p
            p_cmp = extract_compare_key(p.data, self.key_field)
            comparisons += 1
            if cmp_key == p_cmp:
                path.append(f"Compare {raw_key} == {p.key} -> DUPLICATE FOUND!")
                return {
                    "structure": f"Binary Search Tree (key={self.key_field})",
                    "operation": "bst_insert",
                    "duplicate": True,
                    "comparisons": comparisons,
                    "path": path,
                }
            elif cmp_key < p_cmp:
                path.append(f"{raw_key} < {p.key} -> go LEFT")
                p = p.left
            else:
                path.append(f"{raw_key} > {p.key} -> go RIGHT")
                p = p.right

        assert q is not None
        if cmp_key < extract_compare_key(q.data, self.key_field):
            q.left = new_node
            path.append(f"p->setLeft({raw_key}@{new_node.address})")
        else:
            q.right = new_node
            path.append(f"p->setRight({raw_key}@{new_node.address})")

        self.size += 1
        return {
            "structure": f"Binary Search Tree (key={self.key_field})",
            "operation": "bst_insert",
            "duplicate": False,
            "comparisons": comparisons,
            "path": path,
        }

    def search(self, query_key: str) -> dict[str, Any]:
        """Search BST in O(h) comparisons with path trace."""
        target = extract_query_key(query_key, self.key_field)
        cur = self.root
        steps: list[dict[str, Any]] = []
        comparisons = 0

        while cur is not None:
            cur_cmp = extract_compare_key(cur.data, self.key_field)
            comparisons += 1
            if target == cur_cmp:
                steps.append(
                    {
                        "step": comparisons,
                        "node": cur.key,
                        "address": cur.address,
                        "action": f"FOUND {cur.key} (seat {cur.data.get('seat_code')})",
                    }
                )
                return {
                    "found": True,
                    "comparisons": comparisons,
                    "record": dict(cur.data),
                    "steps": steps,
                }
            elif target < cur_cmp:
                steps.append(
                    {
                        "step": comparisons,
                        "node": cur.key,
                        "address": cur.address,
                        "action": f"{query_key} < {cur.key} -> move LEFT",
                    }
                )
                cur = cur.left
            else:
                steps.append(
                    {
                        "step": comparisons,
                        "node": cur.key,
                        "address": cur.address,
                        "action": f"{query_key} > {cur.key} -> move RIGHT",
                    }
                )
                cur = cur.right

        return {"found": False, "comparisons": comparisons, "record": None, "steps": steps}

    def delete(self, key_value: str) -> dict[str, Any]:
        """
        Lecture 6 Slides 39-50: BST Deletion handling Leaf, 1-Child, and 2-Children
        (Inorder Successor = left-most node in right subtree).
        """
        target = extract_query_key(key_value, self.key_field)
        case_used: list[str] = []

        def _delete(node: BSTNode | None, key_cmp: Any) -> BSTNode | None:
            if node is None:
                return None
            node_cmp = extract_compare_key(node.data, self.key_field)
            if key_cmp < node_cmp:
                node.left = _delete(node.left, key_cmp)
                return node
            if key_cmp > node_cmp:
                node.right = _delete(node.right, key_cmp)
                return node

            # Found node to delete
            if node.left is None and node.right is None:
                case_used.append("Case 1 (Leaf node) -> removed directly")
                self.size -= 1
                return None
            if node.left is None:
                case_used.append("Case 2 (One right child) -> bypassed to right child")
                self.size -= 1
                return node.right
            if node.right is None:
                case_used.append("Case 2 (One left child) -> bypassed to left child")
                self.size -= 1
                return node.left

            # Case 3: Two children -> find inorder successor (left-most in right subtree)
            succ = node.right
            while succ.left is not None:
                succ = succ.left
            case_used.append(
                f"Case 3 (Two children) -> replaced with Inorder Successor {succ.key}"
            )
            node.key = succ.key
            node.data = dict(succ.data)
            node.right = _delete(
                node.right, extract_compare_key(succ.data, self.key_field)
            )
            return node

        self.root = _delete(self.root, target)
        return {
            "deleted": len(case_used) > 0,
            "case": case_used[0] if case_used else "Not found",
            "size": self.size,
        }

    def preorder(self) -> list[dict[str, Any]]:
        """Preorder (N, L, R) — Lecture 6 Slide 2."""
        out: list[dict[str, Any]] = []

        def _walk(n: BSTNode | None) -> None:
            if n is not None:
                out.append(dict(n.data))
                _walk(n.left)
                _walk(n.right)

        _walk(self.root)
        return out

    def inorder(self) -> list[dict[str, Any]]:
        """Inorder (L, N, R) — Lecture 6 Slide 3 (sorted ascending order)."""
        out: list[dict[str, Any]] = []

        def _walk(n: BSTNode | None) -> None:
            if n is not None:
                _walk(n.left)
                out.append(dict(n.data))
                _walk(n.right)

        _walk(self.root)
        return out

    def postorder(self) -> list[dict[str, Any]]:
        """Postorder (L, R, N) — Lecture 6 Slide 4."""
        out: list[dict[str, Any]] = []

        def _walk(n: BSTNode | None) -> None:
            if n is not None:
                _walk(n.left)
                _walk(n.right)
                out.append(dict(n.data))

        _walk(self.root)
        return out

    def level_order(self) -> list[dict[str, Any]]:
        """Level-Order Traversal using Queue (Lecture 6 Slides 24-38)."""
        if self.root is None:
            return []
        out: list[dict[str, Any]] = []
        q: deque[tuple[BSTNode, int]] = deque([(self.root, 0)])
        while q:
            node, depth = q.popleft()
            out.append({"depth": depth, "level": depth + 1, **node.data})
            if node.left is not None:
                q.append((node.left, depth + 1))
            if node.right is not None:
                q.append((node.right, depth + 1))
        return out

    def height(self) -> int:
        """Height = longest path edges from root to deepest leaf (-1 if empty)."""

        def _h(n: BSTNode | None) -> int:
            if n is None:
                return -1
            return 1 + max(_h(n.left), _h(n.right))

        return _h(self.root)

    def clear(self) -> None:
        self.root = None
        self.size = 0

    def to_visual(self) -> dict[str, Any]:
        def _node_dict(n: BSTNode | None) -> dict[str, Any] | None:
            if n is None:
                return None
            return {
                "key": n.key,
                "address": n.address,
                "seat_code": n.data.get("seat_code"),
                "customer_name": n.data.get("customer_name"),
                "left": _node_dict(n.left),
                "right": _node_dict(n.right),
            }

        return {
            "key_field": self.key_field,
            "size": self.size,
            "height": self.height(),
            "root": _node_dict(self.root),
            "preorder": [x.get(self.key_field) for x in self.preorder()],
            "inorder": [x.get(self.key_field) for x in self.inorder()],
            "postorder": [x.get(self.key_field) for x in self.postorder()],
            "level_order": [
                {"key": x.get(self.key_field), "seat_code": x.get("seat_code"), "level": x["level"]}
                for x in self.level_order()
            ],
        }
