# Smart Seat Selector — Complete Explanation & User Guide

**Course Alignment:** CSC-102 Data Structures & Algorithms (Dr. Syeda Nazia Ashraf)  
**Live Deployment:** https://smart-seat-selector.vercel.app  
**Source Repository:** https://github.com/AbdullahArif17/smart-seat-selector

Smart Seat Selector is a full-stack seat reservation and Data Structures & Algorithms (DSA) visualization system for cinemas, university lecture halls, and event venues. Every booking, cancellation, waitlist entry, undo operation, search, and sort executes live across **coordinated pure-Python ADTs** ([`backend/dsa/`](./backend/dsa)), exposes **Before → Pointer Changes → After** dry-run traces, and persists state to **Neon PostgreSQL**.

---

## 1. How the System Works (Architecture)

```mermaid
flowchart LR
  UI["Next.js App Router UI (frontend/)"] -->|"Same-origin /api/* rewrites"| GW["Vercel Services Router (vercel.json)"]
  GW -->|"/api/*"| API["FastAPI Backend (backend/main.py)"]
  GW -->|"/*"| UI
  API --> ENG["VenueDSAEngine (backend/services/venue_engine.py)"]
  ENG <-->|"Pure Python ADTs (Zero SQL coupling)"| ADTS["Matrix · SLL · FINDA/SRCHSL · DLL · CLL · Stack · Queue · BST · Max-Heap · Hash Table · Search/Sort"]
  ENG <-->|"asyncpg Pool (SSL require, SYNC_MODE=fresh)"| DB[("Neon Serverless PostgreSQL")]
```

### Key Architectural Principles
1. **ADT = WHAT, Data Structure = HOW (`backend/dsa/`):**  
   All data structures (`SeatMatrix`, `SinglyLinkedList`, `SortedBookingSLL`, `DoublyLinkedList`, `CircularLinkedList`, `UndoStack`, `WaitingQueue`, `BookingBST`, `PriorityMaxHeap`, `BookingHashTable`) are implemented in pure Python with no database or HTTP imports. They can be unit-tested independently via `pytest`.
2. **Serverless Neon Persistence (`SYNC_MODE=fresh`):**  
   On Vercel (`VERCEL=1` with `DATABASE_URL` / `POSTGRES_URL`), `VenueDSAEngine` runs in `fresh` mode: each request loads active bookings, active waitlist entries, and un-undone `action_log` rows from Neon PostgreSQL and deterministically rebuilds the in-memory ADTs (`SeatMatrix`, linked lists, `UndoStack`, `WaitingQueue`, `BookingBST`, `PriorityMaxHeap`, and `BookingHashTable`).
3. **Database-Level Integrity ([`backend/db/schema.sql`](./backend/db/schema.sql)):**  
   Partial unique indexes (`uq_active_booking_seat`, `uq_active_booking_customer_venue`, `uq_waiting_customer_venue`) back up the application-level duplicate-seat and duplicate-customer checks inside PostgreSQL.
4. **Connection Pool Hardening ([`backend/db/connection.py`](./backend/db/connection.py)):**  
   `get_database_url()` accepts `DATABASE_URL` or `POSTGRES_URL`, normalizes `postgres://` / `postgresql+asyncpg://`, strips `channel_binding` so `asyncpg` does not forward it as a PostgreSQL startup setting, and recycles idle connections (`max_inactive_connection_lifetime=240.0`) before Neon's 5-minute auto-suspend.

---

## 2. Live Pre-Seeded Demo State

The live deployment is already connected to Neon PostgreSQL (`storage_mode: neon_postgres`) and seeded with four ready-to-explore venues:

| Venue | Matrix Size | Current Demo Data | Best Used For |
| --- | --- | --- | --- |
| **Galaxy Cinema Hall** | `8 × 12` (96 seats) | 8 bookings (`A1`, `A4`, `A5`, `B3`, `B5`, `C2`, `D3`, `E1`), `TOS=8/50` | Searching, sorting, BST/Heap/Hash inspection, booking & undo |
| **SMIU Lecture Hall CSC-102** | `6 × 10` (60 seats) | 6 sample bookings | Classroom/university seating demos |
| **Grand Event Hall** | `10 × 15` (150 seats) | 6 sample bookings | Large-grid occupancy & row-scan demos |
| **Waitlist Demo Lab** | `2 × 3` (6 seats) | `6 / 6` full + 2 queued customers (`Sara Raza` at `FRONT`, `Omar Farooq` at `REAR`) | Instant **FIFO Waitlist auto-assignment** on seat cancellation |

> **Vercel Access Note:** By default, the Vercel team sets `ssoProtection` (`all_except_custom_domains`), which prompts for Vercel account login when opening `https://smart-seat-selector.vercel.app`. To make the production URL public for classmates or evaluators without a Vercel login, open **Vercel Project Settings → Deployment Protection → Vercel Authentication** and switch it to **Only Preview Deployments**.

---

## 3. How to Use the Web Application

### 3.1 Switching or Creating Venues
- Click any venue tab in the top bar (`Galaxy Cinema Hall`, `SMIU Lecture Hall CSC-102`, `Grand Event Hall`, `Waitlist Demo Lab`) to load its `M[row][col]` matrix and DSA structures.
- Click **`+ New Venue`** to create a custom hall (`1–26` rows, `1–30` columns, `cinema` / `university` / `event_hall` / `custom`).

### 3.2 Quick Viva Action Buttons (Top Header)
- **`Load Sample Bookings`**: Seeds up to 6 varied student bookings (`CSC-25F-*`, priorities `1–3`) in the active hall if seats are free.
- **`Fill Hall (Test Waitlist)`**: Fills all remaining open seats in the current hall so the **FIFO Waiting Queue** opens immediately.
- **`Reset Venue`**: Clears active bookings, waiting queue entries, and undo history for the selected hall (keeping the venue and its seat grid intact).

### 3.3 Booking a Seat & Testing Duplicate Guards
1. Click any **green (available)** seat in the **2-D Matrix Seat Map** (or click **`Linear Scan: Next Free Seat`** to jump to the first open seat using the linear scan `LOC` algorithm).
2. Enter:
   - **Customer / Student ID** (e.g., `CSC-25F-120`)
   - **Customer Name** (e.g., `Ayesha Tariq`)
   - **Priority Level** (`1 — Standard`, `2 — Priority / Senior`, or `3 — Faculty / VIP`)
3. Click **`Confirm Booking`**.
4. **Duplicate Protection (HTTP 409):**
   - Trying to book an occupied seat rejects with a duplicate-seat conflict message.
   - Trying to book a different seat using an already-booked Customer ID rejects with a duplicate-customer conflict message.

### 3.4 Canceling a Seat & Automatic FIFO Waiting Queue Assignment
1. Switch to **`Waitlist Demo Lab`** (which is `6/6` full with `Sara Raza` at `FRONT` and `Omar Farooq` at `REAR`) — or fill any venue first and enqueue a waiting customer when **"Hall Full — Enqueue to Waiting List"** appears.
2. Click any **booked (crimson)** seat on the 2-D grid.
3. In the right-hand **Seat Inspector** card, click **`Cancel Seat`**.
4. Observe two synchronized effects:
   - The cancelled seat is immediately dequeued from the **FIFO Waiting Queue (`FRONT`)** and auto-assigned to `Sara Raza` (`W-2026-01`), while `Omar Farooq` advances to `FRONT`.
   - The **`cancel_and_assign`** operation is pushed onto the **LIFO Undo Stack**.

### 3.5 Using the LIFO Undo Stack
- Look at the **LIFO Undo Stack** panel (`TOS=<n> / MAXSTK=50`).
- Click **`Undo Last Action (POP)`** to revert the latest action:
  - **`book`**: cancels the booking and frees the seat across Matrix, SLL, FINDA, DLL, BST, and Max-Heap.
  - **`cancel`**: reactivates the cancelled booking if the seat is still free.
  - **`waitlist_join`**: removes the customer from the waiting queue.
  - **`cancel_and_assign`**: reverts the auto-assigned booking, restores the waiting customer back to **`FRONT`** of the queue, and restores the original seat holder.
- When `TOS=0` (`TOP = NULL`), clicking **`Undo Last Action (POP)`** demonstrates **Stack Underflow** handling (`HTTP 400`).

### 3.6 Searching & Sorting Booking Records
In the **Booking Records · Search & Sort** panel:
- **Search (`GET /api/search`):** Pick a field (`Seat Code`, `Customer Name`, `Customer ID`) and choose:
  - `Linear Search` (`LOC`, partial matching supported)
  - `Binary Search` (`START`, `END`, `MID`, `A[MID]` — pre-sorts ascending when needed)
  - `Unsorted SLL Search` (node-by-node traversal from `HEAD`)
  - `SRCHSL (Descending)` (searches `seat_code` using descending sorted-list early-exit logic)
- **Sort (`GET /api/sort`):** Pick any sort field (`Seat Code`, `Customer Name`, `Customer ID`, `Row / Column`, `Priority`, `Timestamp`), order (`Ascending` / `Descending`), and any of the 5 Lecture 9 algorithms:
  - `Selection Sort`
  - `Insertion Sort`
  - `Bubble Sort` (with `swapped` early-exit detection)
  - `Merge Sort`
  - `Quick Sort`
- Then open the **`Search & Sort Dry Run`** tab in the DSA Inspector below to view every comparison/pass snapshot.

### 3.7 Exploring the 8-Tab Live CSC-102 DSA Inspector

| Tab | What You Can Inspect & Do |
| --- | --- |
| **Before / After Traces** | Step-by-step **1. BEFORE → 2. POINTER CHANGES → 3. AFTER** cards emitted by the most recent mutation across Matrix, SLL, FINDA, DLL, BST, Max-Heap, Queue, and Stack. |
| **Singly & Sorted LL** | View chronological SLL (`HEAD → ... → NULL`) side-by-side with `FINDA` ascending sorted order (`A1 → A4 → A5 → ...`), kept strictly separate from descending `SRCHSL`. |
| **Doubly LL (2-Way)** | Inspect `[PREV \| DATA \| NEXT]` nodes and move the `CUR` cursor interactively with **`⏮ HEAD`**, **`← CUR→PREV`**, **`CUR→NEXT →`**, and **`TAIL ⏭`**. |
| **Circular LL & Josephus** | Verify `TAIL→NEXT == HEAD: TRUE`, rotate row occupancy around the ring with **`Rotate Next (PTR = PTR→NEXT)`**, and run the Lecture 3 **Josephus Simulator** (`N=10, M=3 → Survivor #5`). |
| **BST & Traversals** | Inspect the `customer_id` Binary Search Tree (`L < Node < R`), view **Inorder**, **Preorder**, **Postorder**, and **Level-Order (BFS Queue)** arrays, and run **`Trace BST Search`** for `O(h)` path steps. |
| **Max-Heap (Priority)** | Inspect the 1-based array `A[1..N]` (`Parent(i)=i/2`, `Left(i)=2i`, `Right(i)=2i+1`) ordering VIP (`P3`) ≥ Priority (`P2`) ≥ Standard (`P1`) bookings. |
| **Hash Table (O(1))** | Switch live among **Separate Chaining**, **Linear Probing + Tombstones**, **Quadratic Probing (`h + i²`)**, and **Double Hashing (`h + i·h'`)**, inspect bucket occupancy / load factor `λ` / collisions, and run **`Hash Lookup`** to trace Base-37 numeric encoding and exact probes. |
| **Search & Sort Dry Run** | Inspect the latest search comparison table, sorting pass-by-pass snapshots, and Lecture 2's **2-D Matrix `MAX / LOC / K`** busiest-row scan table. |

---

## 4. Suggested 3-Minute Presentation / Viva Walkthrough

1. Start on **Galaxy Cinema Hall** and point out the **`Neon PostgreSQL Connected`** badge and `Busiest Row` (`MAX=3, LOC=1`).
2. Click **`Linear Scan: Next Free Seat`**, enter a new Student ID & Priority `3`, and submit **`Confirm Booking`**.
3. Open **Before / After Traces** to show pointer updates across **Matrix**, **SLL**, **FINDA**, **DLL**, **BST**, **Max-Heap**, and **Undo Stack (`TOS`)**.
4. Switch to **`Search & Sort`** -> run **Binary Search** and **Quick Sort** (or **Merge Sort**), then view the step/pass snapshots in **Search & Sort Dry Run**.
5. Open **BST & Traversals** (`Trace BST Search` for `CSC-25F-045`), **Max-Heap**, and **Hash Table (`O(1)`)** (switch from `Separate Chaining` to `Linear Probing` or `Double Hashing` and run `Hash Lookup`).
6. Switch to **`Waitlist Demo Lab`**, click any red booked seat, and click **`Cancel Seat`** to demonstrate **FIFO Waiting Queue auto-assignment** (`Sara Raza` receives the freed seat).
7. Click **`Undo Last Action (POP)`** on `Waitlist Demo Lab` to revert the entire `cancel_and_assign` transaction and return `Sara Raza` to `FRONT` of the queue.

---

## 5. CSC-102 Lecture Alignment Reference

| Lecture Topic | Implementation File | Key Symbols & Concepts |
| --- | --- | --- |
| 2-D Array, Linear Scan, Find `MAX/LOC/K` | [`backend/dsa/seat_matrix.py`](./backend/dsa/seat_matrix.py) | `SeatMatrix`, `M[row][col]`, `find_first_available_seat`, `find_busiest_row` |
| Singly Linked List, `FINDA` vs `SRCHSL` | [`backend/dsa/singly_linked_list.py`](./backend/dsa/singly_linked_list.py) | `SinglyLinkedList`, `insert_at_head`, `PRE`/`CUR` delete, `SortedBookingSLL` |
| Doubly Linked List (`[PREV \| DATA \| NEXT]`) | [`backend/dsa/doubly_linked_list.py`](./backend/dsa/doubly_linked_list.py) | `DoublyLinkedList`, `move_cursor`, `traverse_forward`, `traverse_backward` |
| Circular Linked List & Josephus | [`backend/dsa/circular_linked_list.py`](./backend/dsa/circular_linked_list.py) | `CircularLinkedList`, `TAIL->NEXT == HEAD`, `rotate`, `josephus_simulation` |
| Stack (LIFO) | [`backend/dsa/stack.py`](./backend/dsa/stack.py) | `UndoStack`, `TOS`, `MAXSTK`, `push`, `pop`, `peek`, Underflow/Overflow |
| Queue (FIFO) | [`backend/dsa/queue.py`](./backend/dsa/queue.py) | `WaitingQueue`, `FRONT`/`REAR`, `COUNT`, `MAXSIZE`, `enqueue`, `dequeue` |
| Binary Search Tree & Traversals | [`backend/dsa/bst.py`](./backend/dsa/bst.py) | `BookingBST`, `O(h)` duplicate check, `preorder`, `inorder`, `postorder`, `level_order`, 3-case `delete` |
| Binary Max-Heap (Priority Queue) | [`backend/dsa/heap.py`](./backend/dsa/heap.py) | `PriorityMaxHeap`, 1-based `A[1..N]`, `percolateUp`, `delete_max`, `build_heap` |
| Searching (`LOC`, `START/END/MID`) | [`backend/dsa/searching.py`](./backend/dsa/searching.py) | `linear_search`, `binary_search` |
| Sorting (All 5 Lecture 9 Sorts) | [`backend/dsa/sorting.py`](./backend/dsa/sorting.py) | `selection_sort`, `insertion_sort`, `bubble_sort`, `merge_sort`, `quick_sort` |
| Hashing & Collision Resolution | [`backend/dsa/hashing.py`](./backend/dsa/hashing.py) | `encode_string_key` (Base-37), `BookingHashTable`, `h(k) = k mod m`, 4 probing/chaining modes |

---

## 6. REST API Endpoints Reference

| Method & Path | Description |
| --- | --- |
| `GET /api/health` | Reports `{ status, storage_mode, sync_mode, database_connected }` (`SELECT 1` DB check) |
| `GET /api/venues` · `POST /api/venues` | List all venues or create a custom `M[rows][cols]` venue |
| `GET /api/venues/{id}` | Full synchronized venue + DSA bundle (`matrix`, `bookings`, `waitlist`, `undo_stack`, `sll`, `sorted_sll`, `dll`, `cll`, `bst`, `priority_heap`, `hash_table`, `last_traces`) |
| `GET /api/venues/{id}/available-seat` | Matrix linear scan for next open seat (`LOC`) |
| `POST /api/venues/{id}/demo/seed` · `/demo/fill` · `/reset` | Viva demo helpers (seed 6 samples, fill open seats, reset venue) |
| `POST /api/bookings` · `DELETE /api/bookings/{booking_id}` | Book seat (with duplicate guards) or cancel seat (triggers FIFO waitlist auto-assign when queued) |
| `GET /api/waitlist` · `POST /api/waitlist/join` | Inspect or join FIFO Waiting Queue (when hall is 100% full) |
| `POST /api/undo` · `GET /api/undo/stack` | Pop `TOS` to undo last action or inspect LIFO Undo Stack |
| `GET /api/search` | Query bookings via `linear`, `binary`, `sll_unsorted`, or `srchsl_descending` |
| `GET /api/sort` | Sort bookings via `selection`, `insertion`, `bubble`, `merge`, or `quick` |
| `GET /api/dsa/linked-list` · `/sorted-list` · `/dll` · `/circular` · `/stack` · `/queue` · `/bst` · `/heap` | Inspect live states of individual ADTs |
| `POST /api/dsa/dll/cursor` · `/circular/rotate` · `/josephus` | Move DLL `CUR`, rotate CLL ring, or run Josephus dry run |
| `GET /api/dsa/bst/search?venue_id=&key=` | Trace `O(h)` BST search path |
| `GET /api/dsa/hash?venue_id=&strategy=&key=` | Inspect hash slots (`separate_chaining`, `linear_probing`, `quadratic_probing`, `double_hashing`) and trace key lookup |

---

## 7. Quick Local Setup

```bash
# 1. Backend (FastAPI + Python 3.13)
cd backend
python -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # Add your Neon DATABASE_URL (optional; defaults to in-memory demo mode)
uvicorn main:app --reload --port 8000

# Run backend unit & integration tests
pytest -v
```

```bash
# 2. Frontend (Next.js App Router)
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000` in your browser (or `https://smart-seat-selector.vercel.app` for the live Neon-backed Vercel deployment).
