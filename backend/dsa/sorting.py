"""
Sorting Algorithms (Selection, Insertion, Bubble, Merge Sort, Quick Sort).

Lecture Alignment (Dr. Syeda Nazia Ashraf — CSC-102 Lecture 9, Lab 3 & Task 4):
1. Selection Sort (Lab 3 / L9 Slides 3-46):
   - Maintains minindex (ascending) or maxindex (descending) across unsorted suffix.
2. Insertion Sort (L9 Slides 47-51):
   - Card-sorting approach: picks `val = arr[i]` and shifts sorted prefix right until `pos`.
3. Bubble Sort (Task 4 / L9 Slides 52-61 — "Sink Sort"):
   - Adjacent pair swaps with `swapped` early-exit flag: 'Array sorted early at Pass X!'.
4. Merge Sort (L9 Slides 63-101 — Divide & Conquer O(n log n)):
   - MergeSort(A): splits into left/right halves and calls Merge(L, R, A) with i, j, k.
5. Quick Sort (L9 Slides 102-124 — Divide & Conquer):
   - QuickSort(A, start, end) + Partition(A, start, end) with Pivot = A[end], Pindex = start.
"""

from __future__ import annotations

from typing import Any

from dsa.records import extract_compare_key


def selection_sort(
    records: list[dict[str, Any]],
    field: str = "seat_code",
    ascending: bool = True,
) -> dict[str, Any]:
    """Selection Sort with pass-by-pass dry-run trace (Lab 3 & Lecture 9)."""
    arr = [dict(r) for r in records]
    n = len(arr)
    passes: list[dict[str, Any]] = []
    comparisons = 0
    swaps = 0
    original_order = [r.get(field) for r in arr]

    for i in range(max(0, n - 1)):
        ext_index = i
        for j in range(i + 1, n):
            comparisons += 1
            val_j = extract_compare_key(arr[j], field)
            val_ext = extract_compare_key(arr[ext_index], field)
            if (ascending and val_j < val_ext) or (not ascending and val_j > val_ext):
                ext_index = j

        if ext_index != i:
            before_i = arr[i].get(field)
            before_ext = arr[ext_index].get(field)
            arr[i], arr[ext_index] = arr[ext_index], arr[i]
            swaps += 1
            detail = f"Swapped index {i} ({before_i}) ↔ index {ext_index} ({before_ext})"
        else:
            detail = f"Index {i} ({arr[i].get(field)}) already in position — no swap"

        passes.append(
            {
                "pass": i + 1,
                "selected_index": ext_index,
                "placed_value": arr[i].get(field),
                "detail": detail,
                "state": [r.get(field) for r in arr],
                "seat_codes": [r.get("seat_code") for r in arr],
            }
        )

    return {
        "algorithm": "Selection Sort",
        "field": field,
        "order": "ascending" if ascending else "descending",
        "original": original_order,
        "sorted": arr,
        "passes": passes,
        "total_passes": len(passes),
        "total_comparisons": comparisons,
        "total_swaps": swaps,
    }


def insertion_sort(
    records: list[dict[str, Any]],
    field: str = "seat_code",
    ascending: bool = True,
) -> dict[str, Any]:
    """Insertion Sort with val/pos shift trace (Lecture 9 Slides 47-51)."""
    arr = [dict(r) for r in records]
    n = len(arr)
    passes: list[dict[str, Any]] = []
    comparisons = 0
    shifts = 0
    original_order = [r.get(field) for r in arr]

    for count in range(1, n):
        val_rec = arr[count]
        val_key = extract_compare_key(val_rec, field)
        pos = count - 1
        moved = 0

        while pos >= 0:
            comparisons += 1
            pos_key = extract_compare_key(arr[pos], field)
            should_shift = (pos_key > val_key) if ascending else (pos_key < val_key)
            if should_shift:
                arr[pos + 1] = arr[pos]
                pos -= 1
                shifts += 1
                moved += 1
            else:
                break

        arr[pos + 1] = val_rec
        passes.append(
            {
                "pass": count,
                "val": val_rec.get(field),
                "inserted_pos": pos + 1,
                "shifts": moved,
                "detail": f"Inserted val={val_rec.get(field)} at index {pos + 1} ({moved} shift(s))",
                "state": [r.get(field) for r in arr],
                "seat_codes": [r.get("seat_code") for r in arr],
            }
        )

    return {
        "algorithm": "Insertion Sort",
        "field": field,
        "order": "ascending" if ascending else "descending",
        "original": original_order,
        "sorted": arr,
        "passes": passes,
        "total_passes": len(passes),
        "total_comparisons": comparisons,
        "total_swaps": shifts,
    }


def bubble_sort(
    records: list[dict[str, Any]],
    field: str = "seat_code",
    ascending: bool = True,
) -> dict[str, Any]:
    """Bubble Sort (Sink Sort) with early-exit `swapped` flag (Lecture 9 & Lab Task 4)."""
    arr = [dict(r) for r in records]
    n = len(arr)
    passes: list[dict[str, Any]] = []
    comparisons = 0
    total_swaps = 0
    original_order = [r.get(field) for r in arr]

    for i in range(max(0, n - 1)):
        swapped = False
        pass_swaps = 0

        for j in range(n - 1 - i):
            comparisons += 1
            val_j = extract_compare_key(arr[j], field)
            val_next = extract_compare_key(arr[j + 1], field)
            should_swap = (val_j > val_next) if ascending else (val_j < val_next)

            if should_swap:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
                pass_swaps += 1
                total_swaps += 1

        early_exit = not swapped
        passes.append(
            {
                "pass": i + 1,
                "swaps_in_pass": pass_swaps,
                "early_exit": early_exit,
                "detail": f"Array sorted early at Pass {i + 1}! (0 swaps)"
                if early_exit
                else f"Completed Pass {i + 1} with {pass_swaps} swap(s)",
                "state": [r.get(field) for r in arr],
                "seat_codes": [r.get("seat_code") for r in arr],
            }
        )

        if early_exit:
            break

    return {
        "algorithm": "Bubble Sort",
        "field": field,
        "order": "ascending" if ascending else "descending",
        "original": original_order,
        "sorted": arr,
        "passes": passes,
        "total_passes": len(passes),
        "total_comparisons": comparisons,
        "total_swaps": total_swaps,
    }


def merge_sort(
    records: list[dict[str, Any]],
    field: str = "seat_code",
    ascending: bool = True,
) -> dict[str, Any]:
    """
    Merge Sort (Divide & Conquer — Lecture 9 Slides 63-101).
    MergeSort(A) + Merge(L, R, A) with i, j, k pointers.
    """
    arr = [dict(r) for r in records]
    original_order = [r.get(field) for r in arr]
    passes: list[dict[str, Any]] = []
    comparisons = 0
    merges = 0

    def _merge(left: list[dict[str, Any]], right: list[dict[str, Any]]) -> list[dict[str, Any]]:
        nonlocal comparisons, merges
        merged: list[dict[str, Any]] = []
        i = j = 0
        while i < len(left) and j < len(right):
            comparisons += 1
            lk = extract_compare_key(left[i], field)
            rk = extract_compare_key(right[j], field)
            take_left = (lk <= rk) if ascending else (lk >= rk)
            if take_left:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1
        while i < len(left):
            merged.append(left[i])
            i += 1
        while j < len(right):
            merged.append(right[j])
            j += 1

        merges += 1
        passes.append(
            {
                "pass": merges,
                "detail": (
                    f"Merge L={[r.get(field) for r in left]} + "
                    f"R={[r.get(field) for r in right]} -> {[r.get(field) for r in merged]}"
                ),
                "state": [r.get(field) for r in merged],
                "seat_codes": [r.get("seat_code") for r in merged],
            }
        )
        return merged

    def _sort(sub: list[dict[str, Any]]) -> list[dict[str, Any]]:
        n = len(sub)
        if n < 2:
            return sub
        mid = n // 2
        left = _sort(sub[:mid])
        right = _sort(sub[mid:])
        return _merge(left, right)

    sorted_arr = _sort(arr)
    return {
        "algorithm": "Merge Sort",
        "field": field,
        "order": "ascending" if ascending else "descending",
        "original": original_order,
        "sorted": sorted_arr,
        "passes": passes,
        "total_passes": len(passes),
        "total_comparisons": comparisons,
        "total_swaps": merges,
    }


def quick_sort(
    records: list[dict[str, Any]],
    field: str = "seat_code",
    ascending: bool = True,
) -> dict[str, Any]:
    """
    Quick Sort (Divide & Conquer — Lecture 9 Slides 123-124).
    Partition(A, start, end): Pivot = A[end], Pindex = start.
    """
    arr = [dict(r) for r in records]
    original_order = [r.get(field) for r in arr]
    passes: list[dict[str, Any]] = []
    comparisons = 0
    swaps = 0

    def _partition(start: int, end: int) -> int:
        nonlocal comparisons, swaps
        pivot_rec = arr[end]
        pivot_key = extract_compare_key(pivot_rec, field)
        pindex = start

        for i in range(start, end):
            comparisons += 1
            cur_key = extract_compare_key(arr[i], field)
            in_left = (cur_key <= pivot_key) if ascending else (cur_key >= pivot_key)
            if in_left:
                if i != pindex:
                    arr[i], arr[pindex] = arr[pindex], arr[i]
                    swaps += 1
                pindex += 1

        if pindex != end:
            arr[pindex], arr[end] = arr[end], arr[pindex]
            swaps += 1

        passes.append(
            {
                "pass": len(passes) + 1,
                "pivot": pivot_rec.get(field),
                "pindex": pindex,
                "detail": f"Partition({start}..{end}): Pivot={pivot_rec.get(field)} placed at Pindex={pindex}",
                "state": [r.get(field) for r in arr],
                "seat_codes": [r.get("seat_code") for r in arr],
            }
        )
        return pindex

    def _quicksort(start: int, end: int) -> None:
        if start < end:
            pindex = _partition(start, end)
            _quicksort(start, pindex - 1)
            _quicksort(pindex + 1, end)

    _quicksort(0, len(arr) - 1)
    return {
        "algorithm": "Quick Sort",
        "field": field,
        "order": "ascending" if ascending else "descending",
        "original": original_order,
        "sorted": arr,
        "passes": passes,
        "total_passes": len(passes),
        "total_comparisons": comparisons,
        "total_swaps": swaps,
    }
