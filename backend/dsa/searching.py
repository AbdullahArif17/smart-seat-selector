"""
Searching Algorithms (Linear Search & Binary Search).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 2, pp. 8-13 & Lab 2):
1. Linear Search (DATA, K, LOC, ITEM, N):
   - Works on unsorted or sorted data.
   - Compares ITEM with DATA[K] one by one from K = 1 to N.
   - Returns LOC (1-based position in lecture; 0 means 'Not found').
2. Binary Search (A, START, END, MID, SKEY):
   - PREREQUISITE: Array A MUST be sorted (ascending).
   - START = 0, END = N - 1.
   - Loop while START <= END:
     MID = floor((START + END) / 2)
     If A[MID] == SKEY -> FOUND at index MID
     Else if SKEY < A[MID] -> END = MID - 1 (discard right half)
     Else -> START = MID + 1 (discard left half)
   - Terminates with Not Found when START > END.
"""

from __future__ import annotations

from typing import Any

from dsa.records import extract_compare_key, extract_query_key
from dsa.sorting import selection_sort


def linear_search(
    records: list[dict[str, Any]],
    item: str,
    field: str = "seat_code",
    partial_match: bool = False,
) -> dict[str, Any]:
    """
    Lecture-style Linear Search on booking records.
    Returns all matching records plus exact 1-based LOC and step-by-step dry run.
    """
    n = len(records)
    target_key = extract_query_key(item, field)
    target_str = str(item).strip().lower()

    k = 0
    first_loc = -1
    matches: list[dict[str, Any]] = []
    steps: list[dict[str, Any]] = []

    while k < n:
        rec = records[k]
        rec_val = rec.get(field, "")
        rec_key = extract_compare_key(rec, field)

        if partial_match and field in ("customer_name", "customer_id", "seat_code"):
            matched = target_str in str(rec_val).strip().lower()
        else:
            matched = rec_key == target_key

        steps.append(
            {
                "K": k + 1,  # 1-based lecture counter
                "index": k,
                "DATA[K]": rec_val,
                "seat_code": rec.get("seat_code"),
                "customer_name": rec.get("customer_name"),
                "ITEM": item,
                "match": matched,
                "LOC": (k + 1) if matched else (first_loc + 1 if first_loc != -1 else 0),
            }
        )

        if matched:
            if first_loc == -1:
                first_loc = k
            matches.append(dict(rec))
            if not partial_match:
                break
        k += 1

    found = first_loc != -1
    return {
        "algorithm": "Linear Search",
        "field": field,
        "item": item,
        "partial_match": partial_match,
        "found": found,
        "LOC": first_loc + 1 if found else 0,  # 1-based; 0 = Not Found
        "index": first_loc,                    # 0-based; -1 = Not Found
        "record": dict(records[first_loc]) if found else None,
        "matches": matches,
        "comparisons": len(steps),
        "total_records": n,
        "steps": steps,
    }


def binary_search(
    records: list[dict[str, Any]],
    skey: str,
    field: str = "seat_code",
) -> dict[str, Any]:
    """
    Lecture-style Binary Search (START, END, MID, A[MID], SKEY).
    Because Binary Search REQUIRES a sorted array (Lecture Notes p. 10:
    'Before writing the algorithm, WRITE array must be sorted'), we first check
    sortedness and sort ascending by `field` using Selection Sort if unsorted,
    reporting whether pre-sorting was needed.
    """
    if not records:
        return {
            "algorithm": "Binary Search",
            "field": field,
            "skey": skey,
            "pre_sorted": False,
            "found": False,
            "LOC": 0,
            "index": -1,
            "record": None,
            "matches": [],
            "comparisons": 0,
            "steps": [],
            "note": "Dataset is empty (START=0 > END=-1).",
        }

    # Check if already sorted ascending by `field`
    keys = [extract_compare_key(r, field) for r in records]
    already_sorted = all(keys[i] <= keys[i + 1] for i in range(len(keys) - 1))
    if already_sorted:
        sorted_records = [dict(r) for r in records]
        pre_sorted = False
    else:
        sorted_records = selection_sort(records, field=field, ascending=True)["sorted"]
        pre_sorted = True

    target_key = extract_query_key(skey, field)
    start = 0
    end = len(sorted_records) - 1
    steps: list[dict[str, Any]] = []

    while start <= end:
        mid = (start + end) // 2
        mid_rec = sorted_records[mid]
        mid_key = extract_compare_key(mid_rec, field)
        mid_display = mid_rec.get(field)

        if mid_key == target_key:
            steps.append(
                {
                    "round": len(steps) + 1,
                    "START": start,
                    "END": end,
                    "MID": mid,
                    "A[MID]": mid_display,
                    "SKEY": skey,
                    "action": f"A[MID] == SKEY -> FOUND at index {mid} (LOC={mid + 1})",
                }
            )
            # Collect any adjacent duplicates (e.g., searching by customer_name)
            matches = [dict(mid_rec)]
            left = mid - 1
            while left >= 0 and extract_compare_key(sorted_records[left], field) == target_key:
                matches.insert(0, dict(sorted_records[left]))
                left -= 1
            right = mid + 1
            while (
                right < len(sorted_records)
                and extract_compare_key(sorted_records[right], field) == target_key
            ):
                matches.append(dict(sorted_records[right]))
                right += 1

            return {
                "algorithm": "Binary Search",
                "field": field,
                "skey": skey,
                "pre_sorted": pre_sorted,
                "found": True,
                "LOC": mid + 1,
                "index": mid,
                "record": dict(mid_rec),
                "matches": matches,
                "comparisons": len(steps),
                "steps": steps,
                "sorted_order": [r.get(field) for r in sorted_records],
            }
        elif target_key < mid_key:
            steps.append(
                {
                    "round": len(steps) + 1,
                    "START": start,
                    "END": end,
                    "MID": mid,
                    "A[MID]": mid_display,
                    "SKEY": skey,
                    "action": f"SKEY < A[MID] -> discard right half, set END = {mid - 1}",
                }
            )
            end = mid - 1
        else:
            steps.append(
                {
                    "round": len(steps) + 1,
                    "START": start,
                    "END": end,
                    "MID": mid,
                    "A[MID]": mid_display,
                    "SKEY": skey,
                    "action": f"SKEY > A[MID] -> discard left half, set START = {mid + 1}",
                }
            )
            start = mid + 1

    return {
        "algorithm": "Binary Search",
        "field": field,
        "skey": skey,
        "pre_sorted": pre_sorted,
        "found": False,
        "LOC": 0,
        "index": -1,
        "record": None,
        "matches": [],
        "comparisons": len(steps),
        "steps": steps,
        "sorted_order": [r.get(field) for r in sorted_records],
        "note": f"Loop ended because START ({start}) > END ({end}) — Not found.",
    }
