# Smart Seat Selector

**CSC-102 Data Structures & Algorithms — Dr. Syeda Nazia Ashraf**

Full-stack seat booking and availability management system for cinemas, university lecture halls, and event halls, combining pure Python CSC-102 Data Structures & Algorithms with FastAPI, Next.js (App Router + TypeScript + Tailwind CSS), and Neon PostgreSQL persistence.

> **New here?** See [GUIDE.md](./GUIDE.md) for a step-by-step walkthrough of how the system works, how to use every UI feature & DSA Inspector tab, the 3-minute viva demo script, and the live Neon-backed Vercel deployment (`https://smart-seat-selector.vercel.app`).

---

## Folder Structure

```text
smart-seat-selector/
├── .env.example                     # Root environment reference
├── GUIDE.md                         # Complete architecture explanation & step-by-step user guide
├── README.md                        # Setup, deployment & CSC-102 lecture alignment
├── vercel.json                      # Vercel Services routing (frontend/ + backend/ main:app)
├── backend/
│   ├── main.py                      # FastAPI application entry & CORS/lifespan
│   ├── requirements.txt             # Python dependencies
│   ├── .env.example                 # Backend Neon DATABASE_URL template
│   ├── db/
│   │   ├── schema.sql               # PostgreSQL tables, partial unique indexes & presets
│   │   ├── connection.py            # asyncpg connection pool for Neon (SSL=require)
│   │   ├── init_db.py               # Standalone schema migration script
│   │   └── repository.py            # PostgresRepository + In-Memory demo fallback
│   ├── dsa/                         # Pure Python CSC-102 ADT modules (zero DB coupling)
│   │   ├── records.py               # Structured Booking Record & natural seat key helpers
│   │   ├── seat_matrix.py           # 2-D Array M[row][col], linear scan, MAX/LOC/K
│   │   ├── singly_linked_list.py    # SLL (HEAD, PTR, PRE/CUR) + FINDA vs SRCHSL
│   │   ├── doubly_linked_list.py    # Two-way DLL [PREV | DATA | NEXT] & CUR cursor
│   │   ├── circular_linked_list.py  # Circular list (TAIL->NEXT == HEAD) & Josephus
│   │   ├── stack.py                 # LIFO Undo Stack (TOS, MAXSTK, push/pop checks)
│   │   ├── queue.py                 # FIFO Waiting Queue (FRONT/REAR, COUNT, MAXSIZE)
│   │   ├── bst.py                   # BST (insert duplicate check, traversals, 3-case delete)
│   │   ├── heap.py                  # Priority Max-Heap (1-based array A[1..N], BuildHeap)
│   │   ├── hashing.py               # Base-37 Hash Table (chaining, linear/quadratic/double)
│   │   ├── searching.py             # Linear Search (LOC) & Binary Search (START/END/MID)
│   │   └── sorting.py               # Selection, Insertion, Bubble, Merge & Quick Sort
│   ├── models/schemas.py            # Pydantic v2 validation schemas
│   ├── routes/                      # REST endpoints (/api/venues, /api/bookings, /api/dsa/*)
│   ├── services/venue_engine.py     # Coordinates ADTs + Neon DB + Before/After traces
│   └── tests/                       # Pytest unit + FastAPI integration tests
└── frontend/
    ├── .env.local.example           # NEXT_PUBLIC_API_URL template
    └── src/
        ├── app/                     # Next.js App Router pages (/ and /venues/[id])
        ├── components/              # SeatGrid, BookingForm, WaitlistPanel, UndoStackPanel,
        │                            # BookingTable, DSAInspectorTabs, VenueWorkspace
        ├── lib/api.ts               # Typed REST client
        └── types/index.ts           # TypeScript interfaces
```

---

## Setup & Run Instructions

### 1. Configure Neon PostgreSQL
1. Sign up or log in at [https://neon.tech](https://neon.tech) and create a PostgreSQL project.
2. Copy your Neon connection string (for example:
   `postgresql://neondb_owner:password@ep-xxxxx.region.aws.neon.tech/neondb?sslmode=require`).
3. Create `backend/.env` from `backend/.env.example` and paste your `DATABASE_URL`:
   ```bash
   cd backend
   copy .env.example .env
   ```

> **Note:** If `DATABASE_URL` is left unset or as the placeholder string, the backend automatically starts in **In-Memory Demo Mode** (useful for quick local exploration without a database, though data resets on restart). Once a valid `DATABASE_URL` is provided in `backend/.env`, all data persists in Neon PostgreSQL.

### 2. Backend Setup (FastAPI + Python)
```bash
cd backend
python -m venv venv
venv\Scripts\activate              # Windows PowerShell/CMD
pip install -r requirements.txt

# Run SQL schema initialization & seed presets on Neon PostgreSQL
python -m db.init_db

# Start FastAPI server on port 8000
uvicorn main:app --reload --port 8000
```

Run backend automated tests:
```bash
cd backend
pytest -v
```

### 3. Frontend Setup (Next.js App Router)
```bash
cd frontend
npm install
copy .env.local.example .env.local

# Start development server on port 3000
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Cloud Deployment Guide

### Option 1: Vercel (Frontend) + Render / Railway (Backend) + Neon (PostgreSQL) — Recommended
1. **Database (Neon):** Create a Neon project at [https://neon.tech](https://neon.tech) and copy the pooled connection string (`?sslmode=require`).
2. **Backend (Render via `render.yaml`, or Railway via `backend/Dockerfile` / `backend/Procfile`):**
   - Set Root Directory to `backend/` (automatic if using `render.yaml`).
   - Set environment variables:
     - `DATABASE_URL=<your-neon-url>`
     - `REQUIRE_DATABASE=true`
     - `ALLOW_VERCEL_PREVIEWS=true`
     - `ALLOWED_ORIGINS=https://<your-vercel-app>.vercel.app`
   - Health check path: `/api/health` (verifies database connectivity via `SELECT 1`).
3. **Frontend (Vercel):**
   - Import the repo in Vercel and set **Root Directory** to `frontend`.
   - Set **either**:
     - `BACKEND_URL=https://<your-backend-url>` (recommended — Next.js `rewrites()` proxies `/api/*` same-origin with zero CORS), **or**
     - `NEXT_PUBLIC_API_URL=https://<your-backend-url>` (direct browser calls).

### Option 2: FastAPI on Vercel Python Functions (`backend/vercel.json`)
- Create a Vercel project with Root Directory = `backend` (configured via `backend/vercel.json` using Fluid Compute).
- Set `DATABASE_URL`, `REQUIRE_DATABASE=true`, and `SYNC_MODE=fresh` (auto-enabled on `VERCEL=1` so every function invocation syncs cleanly with Neon PostgreSQL).

### Option 3: Docker Compose (Local Parity or VPS)
```bash
# Optional: export DATABASE_URL="postgresql://..." for Neon persistence
docker compose up --build
```
- Frontend runs at `http://localhost:3000` and proxies `/api/*` to `http://backend:8000`.

---

## How In-Memory ADTs Coordinate with Neon PostgreSQL

Following **ADT = WHAT, Data Structure = HOW** (Lecture 2, pp. 18–25):

1. **Pure ADT Isolation (`backend/dsa/`):** Every data structure (`SeatMatrix`, `SinglyLinkedList`, `SortedBookingSLL`, `DoublyLinkedList`, `CircularLinkedList`, `UndoStack`, `WaitingQueue`, `BookingBST`, `PriorityMaxHeap`, `BookingHashTable`) is implemented purely in Python without SQL dependencies, so it can be unit-tested, traced step-by-step, and inspected directly.
2. **Startup / Venue Load (`VenueDSAEngine.ensure_loaded`):** When the server starts (or loads a venue), `PostgresRepository` fetches active bookings, waiting queue entries, and un-undone `action_log` rows from Neon PostgreSQL and reconstructs all in-memory ADTs deterministically.
3. **Atomic Operation & Sync:** Every API mutation (booking, cancellation, waitlist join, undo) executes under a per-venue `asyncio.Lock`, updates Neon PostgreSQL inside a database transaction, updates every coordinated in-memory ADT, and returns exact **BEFORE → POINTER CHANGES → AFTER** snapshots for the live UI inspector.

---

## Alignment with CSC-102 Lectures (Dr. Syeda Nazia Ashraf, Lectures 1–11)

- **2-D Array / Matrix (`SeatMatrix` — Lectures 1–2):** Models `M[row][col]` with bounds checks, duplicate seat prevention, linear scan for duplicate active customer prevention, linear scan for next available seat (`LOC`), and Lecture 2's **Find MAX / LOC / K** algorithm (1-based `LOC`) to detect the busiest row.
- **Singly Linked List (`SinglyLinkedList` & `SortedBookingSLL` — Lecture 2 / Lab Notes):**
  - Uses explicit `DATA` (`INFO`), `NEXT` (`LINK`), `HEAD` (`START`), and `NULL`.
  - Maintains `insert_at_head` (`NEW->NEXT = HEAD` before `HEAD = NEW`) and two-pointer `PRE` / `CUR` deletion (`PRE = CUR` before `CUR = CUR->NEXT`).
  - **Strict Separation of Sorted Algorithms (Lecture Notes pp. 2, 20–21, 28–30):**
    - `FINDA` (`insert_sorted_ascending`) maintains an **ascending** sorted seat list (`SAVE`, `PTR`, `LOC`).
    - `SRCHSL` (`srchsl_descending_search`) searches a **descending** sorted list with early exit when `ITEM > INFO[PTR]`.
- **Doubly / Two-Way Linked List (`DoublyLinkedList` — Assignment 1 / Lab 6):** `[PREV | DATA | NEXT]` nodes supporting forward (`HEAD -> ... -> NULL`), backward (`TAIL -> ... -> NULL`), two-sided deletion updates, 1-based position search (Lab 6 Task 4), and an interactive `CUR` inspection cursor (Lab 6 Task 6).
- **Circular Linked List (`CircularLinkedList` — Lecture 3):** Enforces `TAIL->NEXT == HEAD` (never `NULL` when non-empty), safe `PTR == HEAD` cycle termination, `predLoc`/`location` circular search, rotation wrap-around, and the **Lecture 3 Josephus Simulation** (`N=10, M=3 -> elimination [4, 8, 2, 7, 3, 10, 9, 1, 6], survivor = 5`).
- **Stack (`UndoStack` — Lecture 3 / Lab 7):** Linked stack (`TOP`, `TOS`, `MAXSTK`) with `push`, `pop`, `peek`, **Stack Overflow**, **Stack Underflow** (`TOP == NULL`), and TOP-to-bottom display.
- **Queue & Priority Queue (`WaitingQueue`, `PriorityMaxHeap` — Lectures 4 & 8):**
  - **FIFO Waiting Queue:** `FRONT` and `REAR` pointers (`COUNT` / `MAXSIZE`) with `enqueue`, `dequeue`, **Queue Overflow/Underflow** checks, and automatic seat assignment to the `FRONT` customer upon cancellation.
  - **Priority Max-Heap (`heap.py`):** 1-based array `A[1..N]` (`Parent(i)=i//2`, `Left(i)=2i`, `Right(i)=2i+1`) supporting `percolateUp`, `delete_max` (`percolateDown`), and bottom-up `BuildHeap` over booking priorities (`P3` VIP, `P2` Senior/Priority, `P1` Standard).
- **Trees & Binary Search Tree (`BookingBST` — Lectures 5–6):** Keyed by `customer_id` with O(h) duplicate detection, interactive O(h) search traces (`/api/dsa/bst/search`), **Preorder (N, L, R)**, **Inorder (L, N, R)**, **Postorder (L, R, N)**, **Level-Order (BFS Queue)** traversals, and all three deletion cases (Leaf, 1 Child, and 2 Children via Inorder Successor).
- **Searching & Sorting (`searching.py`, `sorting.py` — Lecture 9):**
  - **Linear Search** (`K`, `ITEM`, `LOC`, `0` when absent) & **Binary Search** (`START`, `END`, `MID`, `A[MID]`, `SKEY`).
  - All 5 Lecture 9 sorting algorithms with pass-by-pass dry runs: **Selection Sort** (`minindex`), **Insertion Sort** (`val`, `pos` shifting), **Bubble Sort** (`swapped` early-exit), **Merge Sort** (`MergeSort(A)` + `Merge(L,R,A)`), and **Quick Sort** (`Partition` with `Pivot=A[end]`, `Pindex=start`).
- **Hashing & Collision Resolution (`BookingHashTable` — Lectures 10–11):** Lecture Slide 22 base-37 alphanumeric string encoding (`A..Z -> 1..26`, `0..9 -> 27..36`), division hashing `h(k) = k mod m` (`m=13`), load factor `λ` and collision counters, plus live strategy switching via `/api/dsa/hash` across **Separate Chaining**, **Linear Probing** (with `TOMBSTONE` markers on delete), **Quadratic Probing**, and **Double Hashing** (`h'(k) = R - (k mod R)`).
