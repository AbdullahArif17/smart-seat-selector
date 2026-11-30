import type {
  BSTSearchResponse,
  CollisionStrategy,
  HashInspectResponse,
  JosephusResponse,
  SearchResponse,
  SortAlgorithm,
  SortResponse,
  Venue,
  VenueBundle,
  VenueType,
} from "@/types";

function resolveApiBase(): string {
  const configured = process.env.NEXT_PUBLIC_API_URL?.trim().replace(/\/+$/, "");
  if (configured && configured !== "same-origin") {
    return configured;
  }
  if (process.env.NODE_ENV === "production") {
    // Use relative /api/* paths in production when proxied via BACKEND_URL rewrite or Vercel Services
    return "";
  }
  return "http://localhost:8000";
}

const API_BASE = resolveApiBase();

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers || {}),
      },
      cache: "no-store",
    });
  } catch {
    throw new Error(
      "Unable to reach API server. Verify NEXT_PUBLIC_API_URL or BACKEND_URL and ensure the FastAPI backend is running."
    );
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg =
      typeof data?.detail === "string"
        ? data.detail
        : data?.detail?.[0]?.msg || `Request failed (${res.status})`;
    throw new Error(msg);
  }
  return data as T;
}

export const api = {
  getHealth: () =>
    apiFetch<{
      status: string;
      storage_mode: string;
      sync_mode?: string;
      database_connected: boolean;
    }>("/api/health"),

  listVenues: () =>
    apiFetch<{ venues: Venue[]; storage_mode: string }>("/api/venues"),

  createVenue: (payload: {
    name: string;
    venue_type: VenueType;
    total_rows: number;
    total_cols: number;
    description?: string;
  }) =>
    apiFetch<{ venue: Venue }>("/api/venues", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getVenueBundle: (venueId: number) =>
    apiFetch<VenueBundle>(`/api/venues/${venueId}`),

  findNextAvailableSeat: (venueId: number) =>
    apiFetch<{
      found: boolean;
      LOC: number;
      seat: { seat_code: string; row: number; col: number } | null;
      comparisons: number;
      steps: Array<Record<string, unknown>>;
    }>(`/api/venues/${venueId}/available-seat`),

  bookSeat: (payload: {
    venue_id: number;
    customer_id: string;
    customer_name: string;
    row?: number;
    col?: number;
    seat_code?: string;
    priority?: number;
  }) =>
    apiFetch<{
      message: string;
      booking: Record<string, unknown>;
      traces: Array<Record<string, unknown>>;
      bundle: VenueBundle;
    }>("/api/bookings", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  cancelBooking: (bookingId: number) =>
    apiFetch<{
      message: string;
      cancelled_booking: Record<string, unknown>;
      auto_assigned_booking: Record<string, unknown> | null;
      traces: Array<Record<string, unknown>>;
      bundle: VenueBundle;
    }>(`/api/bookings/${bookingId}`, { method: "DELETE" }),

  joinWaitlist: (payload: {
    venue_id: number;
    customer_id: string;
    customer_name: string;
    priority?: number;
  }) =>
    apiFetch<{
      message: string;
      waitlist_entry: Record<string, unknown>;
      traces: Array<Record<string, unknown>>;
      bundle: VenueBundle;
    }>("/api/waitlist/join", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  undoLastAction: (venueId: number) =>
    apiFetch<{
      message: string;
      undone_action: Record<string, unknown>;
      traces: Array<Record<string, unknown>>;
      bundle: VenueBundle;
    }>("/api/undo", {
      method: "POST",
      body: JSON.stringify({ venue_id: venueId }),
    }),

  searchBookings: (params: {
    venue_id: number;
    query: string;
    type: "seat_code" | "customer_name" | "customer_id";
    algorithm: "linear" | "binary" | "sll_unsorted" | "srchsl_descending";
    partial?: boolean;
  }) => {
    const qs = new URLSearchParams({
      venue_id: String(params.venue_id),
      query: params.query,
      type: params.type,
      algorithm: params.algorithm,
      partial: String(params.partial ?? true),
    });
    return apiFetch<SearchResponse>(`/api/search?${qs.toString()}`);
  },

  sortBookings: (params: {
    venue_id: number;
    by: "seat_code" | "customer_name" | "customer_id" | "row_col" | "priority" | "booked_at";
    order: "asc" | "desc";
    algorithm: SortAlgorithm;
  }) => {
    const qs = new URLSearchParams({
      venue_id: String(params.venue_id),
      by: params.by,
      order: params.order,
      algorithm: params.algorithm,
    });
    return apiFetch<SortResponse>(`/api/sort?${qs.toString()}`);
  },

  searchBst: (venueId: number, key: string) => {
    const qs = new URLSearchParams({ venue_id: String(venueId), key });
    return apiFetch<BSTSearchResponse>(`/api/dsa/bst/search?${qs.toString()}`);
  },

  inspectHashTable: (params: {
    venue_id: number;
    strategy: CollisionStrategy;
    table_size?: number;
    key?: string;
  }) => {
    const qs = new URLSearchParams({
      venue_id: String(params.venue_id),
      strategy: params.strategy,
      table_size: String(params.table_size ?? 13),
    });
    if (params.key?.trim()) {
      qs.set("key", params.key.trim());
    }
    return apiFetch<HashInspectResponse>(`/api/dsa/hash?${qs.toString()}`);
  },

  moveDllCursor: (venueId: number, direction: "next" | "prev" | "head" | "tail") =>
    apiFetch<{
      moved: boolean;
      reason?: string;
      before_cursor?: string;
      after_cursor?: string;
      dll: VenueBundle["dll"];
    }>("/api/dsa/dll/cursor", {
      method: "POST",
      body: JSON.stringify({ venue_id: venueId, direction }),
    }),

  rotateCircular: (venueId: number, action: "rotate" | "reset" = "rotate") =>
    apiFetch<{
      rotated: boolean;
      wrapped_around?: boolean;
      pointer_changes?: string[];
      current: Record<string, unknown> | null;
      cll: VenueBundle["cll"];
    }>("/api/dsa/circular/rotate", {
      method: "POST",
      body: JSON.stringify({ venue_id: venueId, action }),
    }),

  runJosephus: (n: number, m: number) =>
    apiFetch<JosephusResponse>("/api/dsa/josephus", {
      method: "POST",
      body: JSON.stringify({ n, m }),
    }),

  demoSeedBookings: (venueId: number) =>
    apiFetch<{ message: string; seeded_count: number; bundle: VenueBundle }>(
      `/api/venues/${venueId}/demo/seed`,
      { method: "POST" }
    ),

  demoFillVenue: (venueId: number) =>
    apiFetch<{ message: string; filled_count: number; bundle: VenueBundle }>(
      `/api/venues/${venueId}/demo/fill`,
      { method: "POST" }
    ),

  resetVenue: (venueId: number) =>
    apiFetch<{ message: string; bundle: VenueBundle }>(
      `/api/venues/${venueId}/reset`,
      { method: "POST" }
    ),
};
