# Smart Seat Selector

Seat booking app and Data Structures & Algorithms project for **CSC-102** (Dr. Syeda Nazia Ashraf).

- Live app: https://smart-seat-selector.vercel.app
- Walkthrough and demo script: [GUIDE.md](./GUIDE.md)
- Project & viva preparation guide: [PREPARATION_GUIDE.md](./PREPARATION_GUIDE.md)

The project uses Next.js (App Router, TypeScript, Tailwind CSS) for the UI, FastAPI for the backend API and pure-Python data structures, and Neon PostgreSQL for storage.

## Project layout

```text
smart-seat-selector/
├── .env.example
├── GUIDE.md                         # Feature walkthrough, demo steps, and API reference
├── PREPARATION_GUIDE.md             # Architecture, DSA topics (how & why), and viva Q&A
├── README.md
├── vercel.json                      # Vercel Services routing (frontend/ + backend/ main:app)
├── backend/
│   ├── main.py                      # FastAPI entry point, CORS, and startup init
│   ├── requirements.txt
│   ├── .env.example
│   ├── db/
│   │   ├── schema.sql               # Tables, unique partial indexes, and preset halls
│   │   ├── connection.py            # asyncpg connection pool for Neon
│   │   ├── init_db.py               # Manual schema setup script
│   │   └── repository.py            # PostgresRepository + in-memory fallback
│   ├── dsa/                         # Pure Python DSA modules (no SQL or HTTP imports)
│   │   ├── records.py
│   │   ├── seat_matrix.py           # 2-D array M[row][col], linear scan, MAX/LOC/K
│   │   ├── singly_linked_list.py    # SLL (HEAD, PRE/CUR) + FINDA vs SRCHSL
│   │   ├── doubly_linked_list.py    # Two-way DLL [PREV | DATA | NEXT] + cursor
│   │   ├── circular_linked_list.py  # Circular list (TAIL->NEXT == HEAD) & row rotation
│   │   ├── stack.py                 # LIFO Undo Stack (TOS, MAXSTK)
│   │   ├── queue.py                 # Waiting Queue (Priority DESC, FIFO ties, FRONT/REAR)
│   │   ├── bst.py                   # BST (duplicate check, 4 traversals, 3-case delete)
│   │   ├── heap.py                  # Priority Max-Heap (1-based A[1..N], BuildHeap)
│   │   ├── hashing.py               # Base-37 hash table + 4 collision modes
│   │   ├── searching.py             # Linear search (LOC) and binary search (START/END/MID)
│   │   └── sorting.py               # Selection, Insertion, Bubble, Merge, and Quick sort
│   ├── models/schemas.py
│   ├── routes/
│   ├── services/venue_engine.py     # Ties DSA state, Postgres writes, and step traces together
│   └── tests/
└── frontend/
    ├── .env.local.example
    └── src/
        ├── app/
        ├── components/
        ├── lib/api.ts
        └── types/index.ts
```

## Local setup

### 1. Database (optional locally)

Create a project on [Neon](https://neon.tech) and copy its PostgreSQL connection string (`?sslmode=require`), then create `backend/.env`:

```bash
cd backend
copy .env.example .env
```

If `DATABASE_URL` is left empty or set to the placeholder value, the backend falls back to an in-memory store so you can still run everything locally (changes just reset when the server stops).

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate              # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python -m db.init_db               # Only needed if initializing Neon manually beforehand
uvicorn main:app --reload --port 8000
```

Run tests:

```bash
cd backend
pytest -v
```

### 3. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

## Deployment

### Vercel + Neon (current setup)

Root [`vercel.json`](./vercel.json) uses Vercel Services to serve both Next.js (`frontend/`) and FastAPI (`backend/`, entrypoint `main:app`) on one domain (`/api/*` -> backend, `/*` -> frontend). Connect Neon Postgres from Vercel Storage (which injects `DATABASE_URL` and `POSTGRES_URL`) and set:

- `REQUIRE_DATABASE=true`
- `SYNC_MODE=fresh` (tells `VenueDSAEngine` to rebuild in-memory structures from Neon on each serverless request)
- `ALLOW_VERCEL_PREVIEWS=true`

### Separate hosts (Vercel frontend + Render/Railway backend)

If hosting the backend separately on Render ([`render.yaml`](./render.yaml)) or Railway ([`backend/Dockerfile`](./backend/Dockerfile), [`backend/Procfile`](./backend/Procfile)), set `DATABASE_URL`, `REQUIRE_DATABASE=true`, `ALLOW_VERCEL_PREVIEWS=true`, and `ALLOWED_ORIGINS` on the backend, and set `BACKEND_URL` (or `NEXT_PUBLIC_API_URL`) on the Vercel frontend project (`rootDirectory=frontend`).

### Docker Compose

```bash
docker compose up --build
```

The frontend runs on port `3000` and proxies `/api/*` to the backend container on port `8000`.

## How the data structures fit together

Following the course separation of ADT behavior from implementation (`backend/dsa/` vs `backend/db/`):

1. All data structures live in `backend/dsa/` without database code, so `pytest` tests them directly.
2. When a venue loads in `VenueDSAEngine.ensure_loaded()`, `PostgresRepository` fetches active bookings, waiting queue rows, and un-undone action logs from Neon and populates the Matrix, Linked Lists, Stack, Queue, BST, and Max-Heap.
3. Every booking, cancellation, waitlist join, or undo runs under a per-venue `asyncio.Lock`, updates Neon in a transaction, updates the Python structures, and returns before/after pointer snapshots for the UI.

## Course topics covered (CSC-102 Lectures 1-11)

- **2-D Array (`seat_matrix.py`):** `M[row][col]` seat grid, duplicate seat and duplicate active customer checks, linear scan for next open seat (`LOC`), and Lecture 2's `MAX / LOC / K` scan to find the busiest row.
- **Singly Linked List (`singly_linked_list.py`):** Explicit `DATA`, `NEXT`, `HEAD`, `NULL` pointers, `insert_at_head`, and two-pointer `PRE`/`CUR` deletion. Keeps Lecture 2's ascending `FINDA` insertion strictly separate from descending `SRCHSL` search.
- **Doubly Linked List (`doubly_linked_list.py`):** `[PREV | DATA | NEXT]` nodes with forward/backward traversal, 1-based position lookup (Lab 6), and an interactive `CUR` cursor.
- **Circular Linked List (`circular_linked_list.py`):** Keeps `TAIL->NEXT == HEAD` and supports ring rotation across venue rows.
- **LIFO Stack (`stack.py`):** Linked stack tracking `TOS` and `MAXSTK` with push/pop/peek, overflow/underflow checks, and multi-step undo (including rolling back waitlist auto-assignments).
- **Waiting Queue (`queue.py`):** Priority-ordered queue (`FRONT`/`REAR`, `COUNT`/`MAXSIZE`) with FIFO ties and overflow/underflow guards. Higher priority moves closer to `FRONT`, and canceling a seat automatically assigns it to `FRONT`.
- **Binary Search Tree (`bst.py`):** Keyed by `customer_id` with `O(h)` duplicate checks and lookup traces, Preorder/Inorder/Postorder/Level-Order traversals, and Leaf / 1-Child / 2-Child (Inorder Successor) deletion.
- **Priority Max-Heap (`heap.py`):** 1-based array `A[1..N]` ordering bookings by priority (`P3` VIP, `P2` Senior/Priority, `P1` Standard) with `percolateUp`, `delete_max`, and `BuildHeap`.
- **Searching and Sorting (`searching.py`, `sorting.py`):** Linear search (`LOC`), Binary search (`START/END/MID`), and all 5 Lecture 9 sorts with pass traces: Selection Sort, Insertion Sort, Bubble Sort (early exit), Merge Sort, and Quick Sort (`Partition` with `Pivot=A[end]`).
- **Hash Table (`hashing.py`):** Base-37 alphanumeric string encoding (`A..Z -> 1..26`, `0..9 -> 27..36`), `h(k) = k mod 13`, and 4 collision modes: Separate Chaining, Linear Probing (with `TOMBSTONE` markers), Quadratic Probing, and Double Hashing.
