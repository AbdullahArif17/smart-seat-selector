"""
Hash Table & Collision Resolution ADT (O(1) Customer / Booking Index).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lectures 10 & 11):
- String-to-Integer Key Encoding (Slide 22): A..Z -> 1..26, 0..9 -> 27..36.
- Division Method (Slides 9-11): h(k) = k mod m, where m is prime (default m = 13).
- Collision Resolution Techniques (Slides 26-61):
  1. Separate Chaining (Open Hashing): array of linked buckets (insert at front).
  2. Linear Probing (Open Addressing): hi(x) = (h(x) + i) mod m + Tombstones on deletion.
  3. Quadratic Probing: hi(x) = (h(x) + i^2) mod m.
  4. Double Hashing: hi(x) = (h(x) + i * h'(k)) mod m, where h'(k) = R - (k mod R), R < m.
"""

from __future__ import annotations

from typing import Any, Literal

CollisionStrategy = Literal[
    "separate_chaining",
    "linear_probing",
    "quadratic_probing",
    "double_hashing",
]

TOMBSTONE = "__TOMBSTONE__"


def encode_string_key(key: str) -> int:
    """
    Encode alphanumeric string key following Lecture 10-11 Slide 22:
    A..Z -> 1..26, 0..9 -> 27..36 (combined via base-37 positional weight so order matters).
    """
    cleaned = "".join(ch for ch in key.strip().upper() if ch.isalnum())
    if not cleaned:
        return 0
    total = 0
    for ch in cleaned:
        if "A" <= ch <= "Z":
            val = ord(ch) - ord("A") + 1
        else:
            val = int(ch) + 27
        total = total * 37 + val
    return total


class BookingHashTable:
    """Hash Table supporting all 4 Lecture 10-11 collision resolution modes."""

    def __init__(
        self,
        table_size: int = 13,
        strategy: CollisionStrategy = "separate_chaining",
    ) -> None:
        if table_size < 5:
            raise ValueError("table_size must be at least 5")
        self.m: int = table_size
        self.r: int = self._largest_prime_below(table_size)
        self.strategy: CollisionStrategy = strategy
        self.buckets: list[Any] = [[] for _ in range(self.m)] if strategy == "separate_chaining" else [None] * self.m
        self.count: int = 0
        self.collisions: int = 0

    @staticmethod
    def _largest_prime_below(limit: int) -> int:
        for cand in range(limit - 1, 1, -1):
            if all(cand % d != 0 for d in range(2, int(cand**0.5) + 1)):
                return cand
        return 3

    def hash_division(self, numeric_key: int) -> int:
        """Primary hash: h(k) = k mod m."""
        return numeric_key % self.m

    def hash_secondary(self, numeric_key: int) -> int:
        """Secondary hash for Double Hashing: h'(k) = R - (k mod R), guaranteed != 0."""
        return self.r - (numeric_key % self.r)

    def _probe_index(self, h1: int, h2: int, i: int) -> int:
        if self.strategy == "linear_probing":
            return (h1 + i) % self.m
        if self.strategy == "quadratic_probing":
            return (h1 + i * i) % self.m
        # double_hashing
        return (h1 + i * h2) % self.m

    def insert(self, key: str, data: dict[str, Any]) -> dict[str, Any]:
        """Insert key + record, tracking home slot h(k), collisions, and probes."""
        norm_key = key.strip().upper()
        k_num = encode_string_key(norm_key)
        h1 = self.hash_division(k_num)
        h2 = self.hash_secondary(k_num)
        entry = {"key": norm_key, "numeric_key": k_num, "home_hash": h1, "data": dict(data)}

        if self.strategy == "separate_chaining":
            chain: list[dict[str, Any]] = self.buckets[h1]
            # Replace if key exists, else insert at front (Slide 58: 'new item inserted to front')
            for idx, existing in enumerate(chain):
                if existing["key"] == norm_key:
                    chain[idx] = entry
                    return {"inserted": True, "slot": h1, "probes": 1, "collision": False}
            collided = len(chain) > 0
            if collided:
                self.collisions += 1
            chain.insert(0, entry)
            self.count += 1
            return {"inserted": True, "slot": h1, "probes": 1, "collision": collided}

        # Open Addressing (Linear / Quadratic / Double Hashing)
        first_tombstone: int | None = None
        probes = 0
        for i in range(self.m):
            idx = self._probe_index(h1, h2, i)
            probes += 1
            slot_val = self.buckets[idx]

            if slot_val is None:
                target_idx = first_tombstone if first_tombstone is not None else idx
                if i > 0:
                    self.collisions += 1
                self.buckets[target_idx] = entry
                self.count += 1
                return {
                    "inserted": True,
                    "slot": target_idx,
                    "probes": probes,
                    "collision": i > 0,
                }
            if slot_val is TOMBSTONE:
                if first_tombstone is None:
                    first_tombstone = idx
                continue
            if slot_val["key"] == norm_key:
                self.buckets[idx] = entry
                return {"inserted": True, "slot": idx, "probes": probes, "collision": False}

        if first_tombstone is not None:
            self.buckets[first_tombstone] = entry
            self.count += 1
            return {
                "inserted": True,
                "slot": first_tombstone,
                "probes": probes,
                "collision": True,
            }

        return {
            "inserted": False,
            "error": f"Hash table full (m={self.m}, strategy={self.strategy}) — probe sequence exhausted.",
            "probes": probes,
        }

    def search(self, key: str) -> dict[str, Any]:
        """O(1) average lookup with exact probe sequence trace."""
        norm_key = key.strip().upper()
        k_num = encode_string_key(norm_key)
        h1 = self.hash_division(k_num)
        h2 = self.hash_secondary(k_num)
        probe_steps: list[dict[str, Any]] = []

        if self.strategy == "separate_chaining":
            chain: list[dict[str, Any]] = self.buckets[h1]
            for pos, item in enumerate(chain):
                matched = item["key"] == norm_key
                probe_steps.append(
                    {"step": pos + 1, "bucket": h1, "checked_key": item["key"], "match": matched}
                )
                if matched:
                    return {
                        "found": True,
                        "strategy": self.strategy,
                        "numeric_key": k_num,
                        "home_hash": h1,
                        "slot": h1,
                        "probes": len(probe_steps),
                        "record": dict(item["data"]),
                        "steps": probe_steps,
                    }
            return {
                "found": False,
                "strategy": self.strategy,
                "numeric_key": k_num,
                "home_hash": h1,
                "slot": None,
                "probes": max(1, len(probe_steps)),
                "record": None,
                "steps": probe_steps or [{"step": 1, "bucket": h1, "checked_key": "EMPTY", "match": False}],
            }

        for i in range(self.m):
            idx = self._probe_index(h1, h2, i)
            slot_val = self.buckets[idx]
            if slot_val is None:
                probe_steps.append({"step": i + 1, "slot": idx, "status": "EMPTY", "match": False})
                break
            if slot_val is TOMBSTONE:
                probe_steps.append(
                    {"step": i + 1, "slot": idx, "status": "TOMBSTONE (continue)", "match": False}
                )
                continue
            matched = slot_val["key"] == norm_key
            probe_steps.append(
                {
                    "step": i + 1,
                    "slot": idx,
                    "checked_key": slot_val["key"],
                    "match": matched,
                }
            )
            if matched:
                return {
                    "found": True,
                    "strategy": self.strategy,
                    "numeric_key": k_num,
                    "home_hash": h1,
                    "slot": idx,
                    "probes": len(probe_steps),
                    "record": dict(slot_val["data"]),
                    "steps": probe_steps,
                }

        return {
            "found": False,
            "strategy": self.strategy,
            "numeric_key": k_num,
            "home_hash": h1,
            "slot": None,
            "probes": len(probe_steps),
            "record": None,
            "steps": probe_steps,
        }

    def delete(self, key: str) -> dict[str, Any]:
        """
        Delete key from hash table.
        Open Addressing places TOMBSTONE (Lecture 10-11 Slide 38) so probes past this
        slot don't break!
        """
        norm_key = key.strip().upper()
        k_num = encode_string_key(norm_key)
        h1 = self.hash_division(k_num)
        h2 = self.hash_secondary(k_num)

        if self.strategy == "separate_chaining":
            chain: list[dict[str, Any]] = self.buckets[h1]
            for idx, item in enumerate(chain):
                if item["key"] == norm_key:
                    chain.pop(idx)
                    self.count -= 1
                    return {"deleted": True, "slot": h1}
            return {"deleted": False, "slot": None}

        for i in range(self.m):
            idx = self._probe_index(h1, h2, i)
            slot_val = self.buckets[idx]
            if slot_val is None:
                return {"deleted": False, "slot": None}
            if slot_val is not TOMBSTONE and slot_val["key"] == norm_key:
                self.buckets[idx] = TOMBSTONE
                self.count -= 1
                return {"deleted": True, "slot": idx, "tombstone": True}

        return {"deleted": False, "slot": None}

    @classmethod
    def from_records(
        cls,
        records: list[dict[str, Any]],
        key_field: str = "customer_id",
        table_size: int = 13,
        strategy: CollisionStrategy = "separate_chaining",
    ) -> "BookingHashTable":
        ht = cls(table_size=table_size, strategy=strategy)
        for rec in records:
            ht.insert(str(rec.get(key_field, "")), rec)
        return ht

    def to_visual(self) -> dict[str, Any]:
        slots = []
        if self.strategy == "separate_chaining":
            for i in range(self.m):
                chain = self.buckets[i]
                slots.append(
                    {
                        "index": i,
                        "status": "occupied" if chain else "empty",
                        "chain": [
                            {
                                "key": item["key"],
                                "numeric_key": item["numeric_key"],
                                "seat_code": item["data"].get("seat_code"),
                                "customer_name": item["data"].get("customer_name"),
                            }
                            for item in chain
                        ],
                    }
                )
        else:
            for i in range(self.m):
                val = self.buckets[i]
                if val is None:
                    slots.append({"index": i, "status": "empty", "entry": None})
                elif val is TOMBSTONE:
                    slots.append({"index": i, "status": "tombstone", "entry": None})
                else:
                    slots.append(
                        {
                            "index": i,
                            "status": "occupied",
                            "entry": {
                                "key": val["key"],
                                "home_hash": val["home_hash"],
                                "seat_code": val["data"].get("seat_code"),
                                "customer_name": val["data"].get("customer_name"),
                            },
                        }
                    )

        return {
            "formula": f"h(k) = k mod {self.m}",
            "secondary_formula": f"h'(k) = {self.r} - (k mod {self.r})"
            if self.strategy == "double_hashing"
            else None,
            "strategy": self.strategy,
            "table_size": self.m,
            "count": self.count,
            "load_factor": round(self.count / self.m, 2),
            "collisions": self.collisions,
            "slots": slots,
        }
