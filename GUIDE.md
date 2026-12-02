# Smart Seat Selector User Guide

Built for **CSC-102 Data Structures & Algorithms** (Dr. Syeda Nazia Ashraf).

- Live app: https://smart-seat-selector.vercel.app
- GitHub repo: https://github.com/AbdullahArif17/smart-seat-selector

Smart Seat Selector manages seat bookings across cinema halls, lecture rooms, and event venues. Every action you take in the UI runs through our Python data structures in [`backend/dsa/`](./backend/dsa), records before/after pointer changes, and saves to Neon PostgreSQL so data stays intact across reloads.

## How it works under the hood

```text
Next.js UI (frontend/)
   │  fetch("/api/*")
   ▼
Vercel routing (vercel.json)
   │  /api/* -> FastAPI (backend/main.py)
   │  /*     -> Next.js App Router (frontend/)
   ▼
VenueDSAEngine (backend/services/venue_engine.py)
   ├── Pure Python ADTs (backend/dsa/) -> Matrix, SLL, FINDA/SRCHSL, DLL, CLL, Stack, Queue, BST, Heap, Hash Table
   └── PostgresRepository (backend/db/) -> asyncpg pool -> Neon PostgreSQL
```

All the data structure classes live in [`backend/dsa/`](./backend/dsa) with zero SQL or FastAPI imports inside them. When you make a request on Vercel, `VenueDSAEngine` runs in `SYNC_MODE=fresh`: it queries Neon for the venue's active bookings, active waitlist entries, and un-undone actions, rebuilds the in-memory data structures for that request, applies your operation, and writes the change back to Postgres.

Neon connections are normalized in [`backend/db/connection.py`](./backend/db/connection.py) (`get_database_url()`). It reads `DATABASE_URL` or `POSTGRES_URL`, strips `channel_binding` so `asyncpg` does not reject it during startup, enforces SSL for remote hosts, and retires idle connections after 4 minutes (`240.0s`) before Neon suspends compute. PostgreSQL itself also enforces duplicate-seat and duplicate-customer constraints via partial unique indexes in [`backend/db/schema.sql`](./backend/db/schema.sql).

## What is already loaded on the live site

The production Neon database currently has four halls with sample data ready to test:

- **Galaxy Cinema Hall** (8x12, 96 seats): 8 bookings (`A1`, `A4`, `A5`, `B3`, `B5`, `C2`, `D3`, `E1`), `TOS=8/50` on the undo stack. Good starting point for search, sort, BST, heap, and hash table demos.
- **SMIU Lecture Hall CSC-102** (6x10, 60 seats): 6 sample bookings.
- **Grand Event Hall** (10x15, 150 seats): 6 sample bookings.
- **Waitlist Demo Lab** (2x3, 6 seats): All 6 seats are booked and 2 customers are waiting (`Sara Raza` and `Omar Farooq`). Use this hall if you want to test priority waitlist auto-assignment right away.

> **Note on Vercel login:** The Vercel team currently has `ssoProtection` set to `all_except_custom_domains`, so `smart-seat-selector.vercel.app` asks for a Vercel login by default. If you want anyone to open the link without signing into Vercel, go to Vercel Project Settings -> Deployment Protection -> Vercel Authentication and switch it to **Only Preview Deployments**.

## Using the app

The top bar has two views: **Seat Booking** (simple everyday booking) and **DSA Inspector** (live data structure visuals, stack/queue pointers, and step traces).

### Switching or adding halls

Use the hall pills under the header to switch halls and see how many seats are free. Open `Manage Hall` in the top right to access quick actions:
- `Load Sample Bookings` inserts up to 6 varied student records (`CSC-25F-*`) into free seats.
- `Fill Hall (Test Waitlist)` fills every empty seat left in the hall so you can test the waiting list without clicking 90 times.
- `Reset Current Hall` wipes active bookings, waitlist entries, and undo history for the current hall.
- `+ Add New Hall` creates a custom seating layout (1 to 26 rows, 1 to 30 seats per row).

### Booking a seat and duplicate checks

1. Click any green seat on the grid, or click `Find Next Free Seat` to jump straight to the first open seat.
2. Fill in a Student / Customer ID, Full Name, and Priority (`1` Standard, `2` Priority/Senior, `3` Faculty/VIP).
3. Click `Confirm Booking`.

Higher priority bookings appear first in the **Bookings** table by default. If you enter a seat that is already taken, or reuse a Customer ID that already holds an active seat in the same hall, the backend returns HTTP `409` and shows why it was blocked.

### Waiting list and priority auto-assignment

The **Waiting List** section stays visible below the seat map at all times. If seats are still open, you can click `Fill Hall & Test Waitlist` directly on that card (or switch to **Waitlist Demo Lab**). Higher priority customers (`P3` VIP, then `P2` Priority, then `P1` Standard) move toward `#1 · Next Seat` (`FRONT`), while equal priorities keep FIFO arrival order.

1. Click any red booked seat on the map.
2. In the details card on the right, click `Cancel Seat` (or click `Cancel` in the **Bookings** table).
3. If someone is waiting, the app frees that seat, dequeues the `#1` (`FRONT`) customer, and books them into that seat automatically.

### Live step-by-step execution

Right below the Waiting List, the **Step-by-Step Execution** panel shows numbered steps (`Before` -> `Steps Executed` -> `After`) for every booking, cancellation, waitlist join, undo, or `Find Next Free Seat` linear scan. You can collapse it anytime with `Hide Steps` or jump to **DSA Inspector**.

### Undoing actions (LIFO stack)

In **Seat Booking**, the **Last Action** bar lets you undo the most recent change in one click. To see every stack frame (`TOS` / `MAXSTK`, max capacity 50), switch to **DSA Inspector -> Stack & Queue** and click `Undo Last Action (POP)`:

- Undoing a `book` cancels the booking and removes it from the matrix, lists, BST, and heap.
- Undoing a `cancel` restores the booking (as long as nobody else booked that seat afterward).
- Undoing a `waitlist_join` removes that waiting customer.
- Undoing a `cancel_and_assign` reverts the auto-assigned booking, puts the waitlist customer back at `FRONT` of their priority group, and restores the original seat holder.

If `TOS=0`, clicking `Undo Last Action (POP)` triggers a `Stack Underflow` error (`HTTP 400`).

### Searching and sorting bookings

In the **Bookings** table below the seat map:

- Use the quick bar to search by Name, Seat Code, or Customer ID, or switch the sort preset (`Priority (High to Low)`, `Seat (A to Z)`, `Name (A to Z)`, `Newest Booked`).
- Click `Search / Sort Algorithms` to reveal the CSC-102 algorithm pickers (`Linear Search`, `Binary Search`, `Unsorted SLL Search`, `SRCHSL`, and `Selection`, `Insertion`, `Bubble`, `Merge`, `Quick` Sort).

After running an algorithm, comparison steps and pass snapshots appear directly inline under the result banner (`Hide steps` / `Show steps`), or you can click `DSA Dry Run →` to inspect them in **DSA Inspector -> Search & Sort Dry Run**.

### Live DSA Inspector tabs

Switch to **DSA Inspector** at the top to see the live state of every structure in memory across nine tabs:

- `Pointer Traces` shows `BEFORE`, `POINTER CHANGES`, and `AFTER` snapshots for the latest operation.
- `Stack & Queue` shows the full LIFO Undo Stack (`TOS`, `MAXSTK`, linked addresses) beside the Priority Waiting Queue (`FRONT`, `REAR`, `COUNT`, `MAXSIZE`).
- `Singly & Sorted LL` shows the chronological `HEAD -> ... -> NULL` history next to the `FINDA` ascending list (`A1 -> A4 -> A5...`). `FINDA` (ascending insertion) is kept separate from `SRCHSL` (descending search).
- `Doubly LL` shows `[PREV | DATA | NEXT]` nodes. Use `⏮ HEAD`, `← CUR→PREV`, `CUR→NEXT →`, and `TAIL ⏭` to step the cursor.
- `Circular LL` displays the venue row ring (`TAIL->NEXT == HEAD`) and lets you step `PTR = PTR->NEXT` around the circle with `Rotate Next (PTR = PTR→NEXT)`.
- `BST` displays the `customer_id` Binary Search Tree (`L < Node < R`), prints Preorder, Inorder, Postorder, and Level-Order (BFS queue) outputs, and lets you trace an `O(h)` lookup via `Trace BST Search`.
- `Max-Heap (Priority)` shows the `Priority Extraction Order (deleteMax)` list ranked `P3 -> P2 -> P1`, along with the 1-based binary heap array `A[1..N]` (`Parent (i/2)`, `Left (2i)`, `Right (2i+1)`).
- `Hash Table` lets you switch between `Separate Chaining`, `Linear Probing + Tombstones`, `Quadratic Probing`, and `Double Hashing`, check load factor and collision count, and run `Hash Lookup` to see Base-37 string encoding and the probe path for any Customer ID.
- `Search & Sort Dry Run` shows the latest search trace, sorting pass snapshots, and the `MAX / LOC / K` busiest-row scan table.

## Quick 3-minute viva flow

If you are presenting this in class or lab:

1. Open **Galaxy Cinema Hall**, point out the `Synced` status dot, then switch to **DSA Inspector** to show the `2-D Seat Matrix` and `Busiest Row` (`MAX=3, LOC=1`) cards.
2. Switch back to **Seat Booking**, click `Find Next Free Seat`, enter a new Student ID with Priority `3`, and book it.
3. Click `See DSA Trace` in the banner to open **Pointer Traces** across the Matrix, SLL, FINDA, DLL, BST, Max-Heap, and Undo Stack.
4. On **Bookings**, open `Search / Sort Algorithms`, run `Binary Search` and `Quick Sort` (or `Merge Sort`), and click `View passes in DSA Inspector` for **Search & Sort Dry Run**.
5. Check **BST** (trace `CSC-25F-045`), **Max-Heap (Priority)**, and **Hash Table** (toggle to `Linear Probing` or `Double Hashing` and run `Hash Lookup`).
6. Switch to **Waitlist Demo Lab**, click any red seat, and cancel it to watch the `FRONT` waiting customer auto-assign to that seat.
7. Click `Undo` in the **Last Action** bar (or `Undo Last Action (POP)` in **Stack & Queue**) to roll back the assignment.

## Course topic to code map

| Lecture topic | File | Main classes / functions |
| --- | --- | --- |
| 2-D array, linear scan, `MAX/LOC/K` | [`backend/dsa/seat_matrix.py`](./backend/dsa/seat_matrix.py) | `SeatMatrix`, `find_first_available_seat`, `find_busiest_row` |
| Singly linked list, `FINDA`, `SRCHSL` | [`backend/dsa/singly_linked_list.py`](./backend/dsa/singly_linked_list.py) | `SinglyLinkedList`, `SortedBookingSLL` |
| Doubly linked list | [`backend/dsa/doubly_linked_list.py`](./backend/dsa/doubly_linked_list.py) | `DoublyLinkedList`, `move_cursor` |
| Circular linked list | [`backend/dsa/circular_linked_list.py`](./backend/dsa/circular_linked_list.py) | `CircularLinkedList`, `rotate`, `search_circular` |
| LIFO stack | [`backend/dsa/stack.py`](./backend/dsa/stack.py) | `UndoStack` (`TOS`, `MAXSTK`, `push`, `pop`, `peek`) |
| Priority & FIFO queue | [`backend/dsa/queue.py`](./backend/dsa/queue.py) | `WaitingQueue` (`FRONT`, `REAR`, `COUNT`, `MAXSIZE`) |
| Binary search tree | [`backend/dsa/bst.py`](./backend/dsa/bst.py) | `BookingBST` (insert, search, 3-case delete, 4 traversals) |
| Binary max-heap | [`backend/dsa/heap.py`](./backend/dsa/heap.py) | `PriorityMaxHeap` (1-based `A[1..N]`, `build_heap`, `delete_max`) |
| Searching | [`backend/dsa/searching.py`](./backend/dsa/searching.py) | `linear_search`, `binary_search` |
| Sorting | [`backend/dsa/sorting.py`](./backend/dsa/sorting.py) | `selection_sort`, `insertion_sort`, `bubble_sort`, `merge_sort`, `quick_sort` |
| Hashing | [`backend/dsa/hashing.py`](./backend/dsa/hashing.py) | `encode_string_key` (Base-37), `BookingHashTable` (`k mod m`, 4 collision modes) |

## API endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Health check (`status`, `storage_mode`, `sync_mode`, `database_connected`) |
| `GET /api/venues`, `POST /api/venues` | List venues or create a custom venue |
| `GET /api/venues/{id}` | Load full venue state and all DSA snapshots |
| `GET /api/venues/{id}/available-seat` | Linear scan for first open seat |
| `POST /api/venues/{id}/demo/seed`, `/demo/fill`, `/reset` | Demo data helpers |
| `POST /api/bookings`, `DELETE /api/bookings/{booking_id}` | Create booking or cancel booking (with FIFO waitlist check) |
| `GET /api/waitlist`, `POST /api/waitlist/join` | Inspect or join waiting queue when hall is full |
| `POST /api/undo`, `GET /api/undo/stack` | Pop `TOS` to undo or inspect undo stack |
| `GET /api/search` | Search active bookings (`linear`, `binary`, `sll_unsorted`, `srchsl_descending`) |
| `GET /api/sort` | Sort active bookings (`selection`, `insertion`, `bubble`, `merge`, `quick`) |
| `GET /api/dsa/linked-list`, `/sorted-list`, `/dll`, `/circular`, `/stack`, `/queue`, `/bst`, `/heap` | Inspect individual ADT states |
| `POST /api/dsa/dll/cursor`, `/circular/rotate` | Interactive DLL cursor and CLL rotation |
| `GET /api/dsa/bst/search?venue_id=&key=` | Trace BST lookup steps |
| `GET /api/dsa/hash?venue_id=&strategy=&key=` | Inspect hash slots and probe trace |

## Running locally

Backend:

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # Optional: add Neon DATABASE_URL (falls back to in-memory demo without it)
uvicorn main:app --reload --port 8000
pytest -v
```

Frontend (in a second terminal):

```bash
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Visit `http://localhost:3000`.
