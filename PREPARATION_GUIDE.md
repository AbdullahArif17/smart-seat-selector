# Smart Seat Selector — Project & Viva Preparation Guide

This guide explains what **Smart Seat Selector** does, how the frontend, backend, and database work together, and **how and why** each CSC-102 Data Structures & Algorithms (DSA) topic is implemented.

- **Course:** CSC-102 Data Structures & Algorithms (Dr. Syeda Nazia Ashraf)
- **Live App:** https://smart-seat-selector.vercel.app
- **GitHub Repo:** https://github.com/AbdullahArif17/smart-seat-selector
- **Day-to-day usage walkthrough:** [GUIDE.md](./GUIDE.md)

---

## 1. What the Project Is

Smart Seat Selector is a venue seat booking and waitlist management web application for cinemas, university lecture halls, and event venues.

Instead of relying only on SQL queries, every booking, cancellation, waitlist join, undo, search, and sort runs through **pure Python data structures** in [`backend/dsa/`](./backend/dsa) and persists to **Neon PostgreSQL**. The UI has two modes:

- **Seat Booking:** A clean booking interface for picking green/red seats on a map, booking with a priority level (`1: Standard`, `2: Priority / Senior`, `3: Faculty / VIP`), managing the priority waiting list, searching/sorting bookings, and undoing recent actions.
- **DSA Inspector:** A live visualization workspace showing pointer diagrams, before/after trace steps, linked lists, stack frames, queue pointers, BST traversals, Max-Heap arrays, hash buckets, and sorting passes.

---

## 2. Architecture & How It Works

### Tech Stack

| Layer | Technology | Role |
| --- | --- | --- |
| Frontend | Next.js 16 (App Router), React, TypeScript, Tailwind CSS | Seat map, forms, priority booking table, waitlist cards, DSA inspector |
| Backend API | Python FastAPI (`backend/main.py`) | REST endpoints (`/api/*`), input validation (Pydantic v2), DSA orchestration |
| Core DSA | Pure Python modules (`backend/dsa/*.py`) | 10+ ADTs with zero SQL or HTTP imports |
| Persistence | Neon PostgreSQL via `asyncpg` (`backend/db/`) | Durable storage with in-memory fallback (`MemoryRepository`) when `DATABASE_URL` is unset |
| Hosting | Vercel Services (`vercel.json`) | Routes `/api/*` to FastAPI and `/*` to Next.js on a single domain |

### Separation of Concerns (ADT vs Implementation)

Following CSC-102 Lecture 2 ("ADT = WHAT, Data Structure = HOW"):

1. **Pure ADTs (`backend/dsa/`):** Classes like `SeatMatrix`, `SinglyLinkedList`, `UndoStack`, `WaitingQueue`, `BookingBST`, `PriorityMaxHeap`, and `BookingHashTable` contain zero database or FastAPI imports. Each exposes clear ADT operations (`book_seat`, `push`, `pop`, `enqueue`, `dequeue`, `insert`, `delete`, `search`) and returns trace dictionaries (`before`, `pointer_changes`, `after`).
2. **Persistence Layer (`backend/db/`):** `PostgresRepository` (and `MemoryRepository` for local tests without Postgres) handles SQL queries and transactions in [`backend/db/repository.py`](./backend/db/repository.py).
3. **Engine Coordinator (`VenueDSAEngine`):** [`backend/services/venue_engine.py`](./backend/services/venue_engine.py) loads database rows into the in-memory ADTs, runs operations under a per-venue `asyncio.Lock`, writes the result back to PostgreSQL inside transactions, and returns the updated state bundle plus step traces.

### How Serverless Sync Works (`SYNC_MODE=fresh`)

On Vercel serverless functions, each HTTP request may hit a fresh or different worker instance. When `VERCEL=1` and Neon PostgreSQL is connected, `VenueDSAEngine` runs in `SYNC_MODE=fresh`:

1. `ensure_loaded(venue_id)` queries Neon for the venue's active `bookings`, active `waiting` entries (`ORDER BY priority DESC, id ASC`), and un-undone `action_log` rows (`ORDER BY id ASC`).
2. It rebuilds the in-memory `SeatMatrix`, `SinglyLinkedList`, `SortedBookingSLL`, `DoublyLinkedList`, `CircularLinkedList`, `UndoStack`, `WaitingQueue`, `BookingBST`, and `PriorityMaxHeap` (`build_heap`).
3. It runs the requested operation, updates Neon in a transaction, and serializes all snapshots to JSON for the frontend.

Database-level partial unique indexes in [`backend/db/schema.sql`](./backend/db/schema.sql) (`uq_active_booking_seat`, `uq_active_booking_customer_venue`, `uq_waiting_customer_venue`) guarantee no double-booked seat and no duplicate active customer per hall even under concurrent requests.

---

## 3. End-to-End Request Flows

### Booking a Seat (`POST /api/bookings`)
1. `_resolve_coordinates` maps `(row, col)` or `seat_code` (e.g. `A1` -> `(0, 0)`).
2. `SeatMatrix.is_customer_already_booked(customer_id)` scans the matrix to block duplicate active customers in the same hall (`HTTP 409`).
3. `SeatMatrix.get_seat(r, c)` verifies the seat is `"available"` (`HTTP 409` if already booked).
4. `WaitingQueue.contains_customer(customer_id)` ensures the customer is not already waiting (`HTTP 409`).
5. `PostgresRepository.insert_booking` atomically marks the seat `'booked'` and inserts the booking row.
6. `_index_booking` updates all coordinated structures (`SeatMatrix`, `SinglyLinkedList`, `SortedBookingSLL`, `DoublyLinkedList`, `BookingBST`, `PriorityMaxHeap`) and pushes a `"book"` frame onto `UndoStack`.

### Canceling a Seat & Priority Waitlist Auto-Assignment (`DELETE /api/bookings/{id}`)
1. Cancels the booking in the database and frees the seat (`_unindex_booking` clears it from Matrix, SLL, Sorted SLL, DLL, deletes from BST using 3-case deletion, and rebuilds `PriorityMaxHeap`).
2. Checks `state.waitlist_queue.is_empty()`:
   - **If waiting list is non-empty:** Dequeues the `FRONT` customer (highest priority, earliest arrival on ties), marks that waitlist row `'assigned'`, syncs remaining waitlist positions, inserts a new booking into that exact freed seat, indexes it across all structures, and pushes a `"cancel_and_assign"` frame onto `UndoStack`.
   - **If waiting list is empty:** Leaves the seat `"available"` and pushes a `"cancel"` frame onto `UndoStack`.

### Undoing an Action (`POST /api/undo`)
Pops the `TOP` action from `UndoStack` (returns `HTTP 400` `"Stack Underflow"` if `TOS == 0`):
- `book`: Cancels the booking and unindexes it from all structures.
- `cancel`: Re-activates the booking if the seat is still free (`HTTP 409` if someone else booked it afterward).
- `waitlist_join`: Marks the waitlist entry `'cancelled'` and removes it from `WaitingQueue`.
- `cancel_and_assign`: Cancels the auto-assigned booking, restores the waiting customer back into `WaitingQueue` at their priority/arrival position, and restores the original seat holder.

---

## 4. DSA Topics Implemented: How and Why

### 1. 2-D Array (`SeatMatrix`)
- **Lecture:** Lecture 2, pp. 5–10
- **Where:** [`backend/dsa/seat_matrix.py`](./backend/dsa/seat_matrix.py)
- **How:** Stores a `rows x cols` grid (`self.grid[r][c]`). Converts 0-based `(r, c)` to human codes (`A1`, `B12`) via `make_seat_code`. Implements:
  - Direct index lookup `M[r][c]` in `get_seat(row, col)`.
  - Row-major linear scan (`find_first_available_seat`) returning 1-based `LOC` (`0` if full) and step-by-step checks.
  - Duplicate customer scan (`is_customer_already_booked`).
  - Busiest row scan (`find_busiest_row`) using the Lecture 2 `MAX / LOC / K` algorithm.
- **Why:** Venue seating is naturally a 2-D row-by-column grid. Direct indexing gives `O(1)` seat status reads/writes, while `MAX / LOC / K` demonstrates finding the fullest row in `O(rows * cols)`.

### 2. Singly Linked List & Sorted SLL (`FINDA` vs `SRCHSL`)
- **Lecture:** Lecture 2, pp. 26–76 & Lab 5
- **Where:** [`backend/dsa/singly_linked_list.py`](./backend/dsa/singly_linked_list.py)
- **How:**
  - `SinglyLinkedList` maintains `HEAD`, synthetic node addresses (`@1004`, `@1008`, ...), `insert_at_head` (`NEW->NEXT = HEAD; HEAD = NEW`), `insert_at_tail`, `insert_after_prev`, `search_unsorted`, and two-pointer `PRE`/`CUR` deletion (`delete_by_value`).
  - `SortedBookingSLL` keeps two distinct lecture algorithms cleanly separated:
    - **`FINDA` (`insert_sorted_ascending`):** Maintains bookings sorted ascending by natural `seat_code` (`A1 -> A2 -> A5 -> A10`, parsed as `(row_idx, col_num)` so `A10` comes after `A2`).
    - **`SRCHSL` (`srchsl_descending_search`):** Searches a descending view (`A10 -> A5 -> A2 -> A1`) and triggers early exit as soon as `ITEM > INFO[PTR]`.
- **Why:** Lecture notes specifically warn not to confuse ascending `FINDA` insertion with descending `SRCHSL` early-exit search. Keeping `SinglyLinkedList` for chronological `insert_at_head` history and `SortedBookingSLL` for sorted seat lookup demonstrates both cleanly.

### 3. Doubly Linked List (`DoublyLinkedList`)
- **Lecture:** Lecture 2 pp. 77–93, Assignment 1 Q4, Lab 6
- **Where:** [`backend/dsa/doubly_linked_list.py`](./backend/dsa/doubly_linked_list.py)
- **How:** Each `DNode` stores `[PREV | DATA | NEXT]` with both `head` and `tail` pointers plus an interactive `cursor` (`CUR`). Supports forward traversal (`HEAD -> TAIL`), backward traversal (`TAIL -> HEAD`), `move_cursor` (`head`, `prev`, `next`, `tail`), 1-based `search_position`, and deletion updating both `PREV` and `NEXT`.
- **Why:** Allows inspectors to step both forward and backward through active bookings (`CUR->PREV` / `CUR->NEXT`) in `O(1)` per step without restarting from `HEAD`.

### 4. Circular Linked List (`CircularLinkedList`)
- **Lecture:** Lecture 3, pp. 2–10
- **Where:** [`backend/dsa/circular_linked_list.py`](./backend/dsa/circular_linked_list.py)
- **How:** Models the venue's row sections (`Row A -> Row B -> ... -> Row A`) where `TAIL->NEXT == HEAD` (never `NULL` when non-empty). Traversal starts at `HEAD` and stops when `PTR` returns to `HEAD`. `rotate()` advances `PTR = PTR->NEXT` and reports `wrapped_around: True` when stepping from `TAIL` back to `HEAD`.
- **Why:** Demonstrates circular pointer invariants (`TAIL->NEXT == HEAD`, singleton `NEW->NEXT = NEW`, and loop termination `PTR != HEAD` instead of `PTR != NULL`).

### 5. LIFO Stack (`UndoStack`)
- **Lecture:** Assignment 1 Q1–Q2 & Lab 7
- **Where:** [`backend/dsa/stack.py`](./backend/dsa/stack.py)
- **How:** Linked-list stack with `TOP` pointer (`max_size = 50`). `push()` checks Overflow (`size >= max_size`), then links `new_node.next = self.top; self.top = new_node`. `pop()` checks Underflow (`TOP == NULL`), then advances `self.top = self.top.next`.
- **Why:** Undo is strictly Last-In, First-Out: the most recent action (`book`, `cancel`, `waitlist_join`, `cancel_and_assign`) must be rolled back first so dependent states stay valid.

### 6. Priority Waiting Queue (`WaitingQueue`)
- **Lecture:** Lecture 4 (Slides 32–44) & Assignment 1 Q3
- **Where:** [`backend/dsa/queue.py`](./backend/dsa/queue.py)
- **How:** Linked queue tracking `FRONT`, `REAR`, `COUNT` (`size`), and `MAXSIZE` (`100`). `enqueue()` checks Overflow, then inserts by descending `priority` (`3` VIP > `2` Priority > `1` Standard) while keeping FIFO order when priorities tie (`node.priority >= new.priority`). `dequeue()` checks Underflow and removes `FRONT`.
- **Why:** Fair waiting lists must still respect priority levels selected in the form (`VIP` before `Standard`), while preserving first-come, first-served order among people of the same priority.

### 7. Binary Search Tree (`BookingBST`)
- **Lecture:** Lectures 5 & 6
- **Where:** [`backend/dsa/bst.py`](./backend/dsa/bst.py)
- **How:** Keyed by `customer_id` (`Left < Node < Right`):
  - `insert()` detects duplicate `customer_id`s in `O(h)` comparisons and records the exact `LEFT`/`RIGHT` decision path.
  - `search()` traces `O(h)` lookup comparisons.
  - Traversals: `preorder` `(N, L, R)`, `inorder` `(L, N, R)` (sorted ascending), `postorder` `(L, R, N)`, and `level_order` (BFS queue).
  - `delete()` handles all 3 lecture cases:
    - **Case 1 (Leaf):** Remove node directly.
    - **Case 2 (One Child):** Bypass node to its single child.
    - **Case 3 (Two Children):** Replace with **Inorder Successor** (leftmost node in right subtree), then delete that successor.
- **Why:** Lecture 5 motivates BSTs specifically for `O(log n)` duplicate detection and sorted `inorder` retrieval.

### 8. Binary Max-Heap (`PriorityMaxHeap`)
- **Lecture:** Lecture 4 (Slides 39–44) & Lecture 8 (Slides 1–60)
- **Where:** [`backend/dsa/heap.py`](./backend/dsa/heap.py)
- **How:** 1-based complete binary tree array `A[1..N]` (`self._heap[0] = None`) ordered by `(priority, -_heap_seq)` so higher priority wins and earlier arrivals break ties:
  - `Parent(i) = i // 2`, `Left(i) = 2 * i`, `Right(i) = 2 * i + 1`.
  - `insert()`: Appends at leaf `N + 1` and runs `percolateUp`.
  - `delete_max()`: Removes `A[1]`, moves `A[N]` to `A[1]`, and runs `_percolate_down`.
  - `build_heap()`: Bottom-up `O(N)` heapify (`for i = N // 2 down to 1: _percolate_down(i)`).
  - `_ordered_priority_list()`: Non-destructively extracts `delete_max()` on a copy to produce the `Priority Extraction Order` (`P3 -> P2 -> P1`) shown in the UI.
- **Why:** A Max-Heap maintains `Parent >= Children` in `O(log n)` per insert/deleteMax and `O(N)` bottom-up construction, while keeping `A[1]` as the highest-priority record.

### 9. Searching & Sorting (`searching.py`, `sorting.py`)
- **Lecture:** Lecture 2 (pp. 10–13), Lecture 9, Lab 3, Lab Task 4
- **Where:** [`backend/dsa/searching.py`](./backend/dsa/searching.py) & [`backend/dsa/sorting.py`](./backend/dsa/sorting.py)
- **How:**
  - **Searching:** `linear_search` (returns 1-based `LOC`, supports partial matching on names/IDs) and `binary_search` (`START`, `END`, `MID` with automatic pre-sorting if input is unsorted).
  - **Sorting (all 5 Lecture 9 algorithms with pass-by-pass snapshots):**
    - `selection_sort` (`minindex` / `maxindex` per pass)
    - `insertion_sort` (card-sorting `val` / `pos` shifts)
    - `bubble_sort` (Sink Sort with `swapped` early-exit flag: `'Array sorted early at Pass X!'`)
    - `merge_sort` (recursive divide-and-conquer `MergeSort` + `Merge(L, R, A)`)
    - `quick_sort` (`Partition(A, start, end)` with `Pivot = A[end]`, `Pindex = start`)
  - Consistent key extraction in [`backend/dsa/records.py`](./backend/dsa/records.py) (`extract_compare_key`, `parse_seat_code`) ensures `A10 > A2` naturally.
- **Why:** Lets users sort/search bookings by any field (`priority`, `seat_code`, `customer_name`, `customer_id`, `row_col`, `booked_at`) while inspecting exact comparisons, swaps, and pass snapshots.

### 10. Hash Table & Collision Resolution (`BookingHashTable`)
- **Lecture:** Lectures 10 & 11 (Slides 9–61)
- **Where:** [`backend/dsa/hashing.py`](./backend/dsa/hashing.py)
- **How:**
  - `encode_string_key`: Encodes alphanumeric `customer_id` using Lecture 10–11 Slide 22 (`A..Z -> 1..26`, `0..9 -> 27..36`) combined with positional base-37 (`total = total * 37 + val`, e.g., `"AB1"` -> `((1 * 37) + 2) * 37 + 28 = 1471`).
  - Primary hash: `h(k) = k mod m` (default prime `m = 13`).
  - **4 Collision Modes:**
    1. `separate_chaining`: Array of linked buckets (`insert` at front).
    2. `linear_probing`: `(h(k) + i) mod m` with `TOMBSTONE` markers on delete so probe chains do not break.
    3. `quadratic_probing`: `(h(k) + i^2) mod m`.
    4. `double_hashing`: `(h(k) + i * h'(k)) mod m` where `h'(k) = R - (k mod R)` (`R` = largest prime `< m`, `11` for `m=13`).
- **Why:** Provides `O(1)` average-case lookup by `customer_id`, demonstrates load factor (`λ = count / m`) and collision counting, and shows why `TOMBSTONE` markers are required in open addressing.

---

## 5. Complexity Quick Reference

| Structure / Algorithm | Core Operation | Time Complexity | Space |
| --- | --- | --- | --- |
| `SeatMatrix` | Access / book `M[r][c]` | `O(1)` | `O(R * C)` |
| `SeatMatrix` | Linear scan / `MAX, LOC, K` | `O(R * C)` | `O(1)` extra |
| `SinglyLinkedList` | `insert_at_head` / `delete_first` | `O(1)` | `O(N)` |
| `SortedBookingSLL` | `FINDA` insert / `SRCHSL` search | `O(N)` | `O(N)` |
| `DoublyLinkedList` | Cursor `next` / `prev` | `O(1)` | `O(N)` |
| `CircularLinkedList` | `rotate` (`PTR = PTR->NEXT`) | `O(1)` | `O(R)` |
| `UndoStack` | `push` / `pop` / `peek` | `O(1)` | `O(N)` (`MAXSTK=50`) |
| `WaitingQueue` | `dequeue` (`FRONT`) / `enqueue` | `O(1)` / `O(W)` | `O(W)` (`MAXSIZE=100`) |
| `BookingBST` | `insert` / `search` / `delete` | `O(h)` (`O(log N)` avg, `O(N)` worst) | `O(N)` |
| `PriorityMaxHeap` | `insert` / `delete_max` / `build_heap` | `O(log N)` / `O(log N)` / `O(N)` | `O(N)` |
| `Searching` | `linear_search` / `binary_search` | `O(N)` / `O(log N)` (on sorted) | `O(1)` / `O(N)` copy |
| `Sorting` | Selection, Insertion, Bubble | `O(N^2)` (Bubble `O(N)` best w/ early exit) | `O(N)` snapshots |
| `Sorting` | Merge Sort / Quick Sort | `O(N log N)` avg (`Quick` `O(N^2)` worst) | `O(N)` / `O(log N)` |
| `BookingHashTable` | `insert` / `search` / `delete` | `O(1)` avg (`O(N)` worst) | `O(m + N)` |

---

## 6. Common Viva / Defense Questions & Answers

**Q1: Why are there no SQL queries inside `backend/dsa/`?**  
Per Lecture 2's ADT principle, an ADT defines *what* operations exist (`push`, `pop`, `insert`, `search`) independently of *how* data is persisted. Keeping `backend/dsa/` pure Python lets us unit-test all 18 test cases directly with `pytest` and swap `MemoryRepository` for `PostgresRepository` without touching any DSA logic.

**Q2: Why do `FINDA` and `SRCHSL` use opposite directions?**  
Lecture 2 notes explicitly point out that the `FINDA` sorted insertion algorithm expects an **ascending** list, whereas `SRCHSL` sorted search expects a **descending** list (`stop early when ITEM > INFO[PTR]`). Keeping `insert_sorted_ascending` and `srchsl_descending_search` separate avoids mixing their stopping conditions.

**Q3: Why does `Max-Heap (Priority)` show `Priority Extraction Order` above `A[1..N]`?**  
In a binary Max-Heap array `A[1..N]`, the heap invariant only guarantees `Parent(i) >= Children(2i, 2i+1)`, not that sibling nodes or adjacent array indexes are globally sorted. Showing `deleteMax()` extraction order alongside `A[1..N]` makes both the sorted ranking (`P3 -> P2 -> P1`) and the tree array (`Parent(i) = i/2`) clear.

**Q4: Why does `BookingHashTable` use `TOMBSTONE` instead of setting deleted slots to `None` in linear probing?**  
If a deleted slot is set to `None` (empty), a subsequent search for a key that collided with that slot and probed further ahead will stop prematurely at `None` and falsely report "not found". Marking it `TOMBSTONE` lets searches continue probing while allowing new inserts to reuse the slot.

**Q5: How does `SYNC_MODE=fresh` prevent stale state on Vercel?**  
Serverless deployments can route consecutive requests to different containers. With `SYNC_MODE=fresh`, `VenueDSAEngine.ensure_loaded` reloads active bookings, waiting rows, and un-undone action logs from Neon PostgreSQL on each request, rebuilds the in-memory structures, applies the change inside a DB transaction, and returns fresh snapshots.

**Q6: How is priority handled across the app?**  
`3 = Faculty / VIP`, `2 = Priority / Senior`, `1 = Standard`. The **Bookings** table defaults to descending priority (`P3` first), `PriorityMaxHeap` keeps the highest-priority booking at `A[1]`, and `WaitingQueue` inserts higher-priority waiting customers ahead toward `FRONT` while keeping FIFO order for equal priorities.
