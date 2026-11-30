"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type {
  DSATrace,
  SearchResponse,
  SeatCell,
  SortAlgorithm,
  SortResponse,
  Venue,
  VenueBundle,
  VenueType,
} from "@/types";
import { BookingForm } from "@/components/BookingForm";
import { BookingTable } from "@/components/BookingTable";
import { CustomVenueModal } from "@/components/CustomVenueModal";
import { DSAInspectorTabs } from "@/components/DSAInspectorTabs";
import { SeatGrid } from "@/components/SeatGrid";
import { UndoStackPanel } from "@/components/UndoStackPanel";
import { WaitlistPanel } from "@/components/WaitlistPanel";

interface VenueWorkspaceProps {
  initialVenueId?: number;
}

const VENUE_BADGE: Record<VenueType, string> = {
  cinema: "Cinema Hall",
  university: "University Hall",
  event_hall: "Event Hall",
  custom: "Custom Matrix",
};

export function VenueWorkspace({ initialVenueId }: VenueWorkspaceProps) {
  const [venues, setVenues] = useState<Venue[]>([]);
  const [activeVenueId, setActiveVenueId] = useState<number>(initialVenueId || 1);
  const [bundle, setBundle] = useState<VenueBundle | null>(null);
  const [selectedSeat, setSelectedSeat] = useState<SeatCell | null>(null);
  const [seatCodeInput, setSeatCodeInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<{ type: "success" | "error" | "info"; text: string } | null>(
    null
  );
  const [traces, setTraces] = useState<DSATrace[]>([]);
  const [searchResult, setSearchResult] = useState<SearchResponse | null>(null);
  const [sortResult, setSortResult] = useState<SortResponse | null>(null);
  const [tableViewMode, setTableViewMode] = useState<"all" | "search" | "sort">("all");
  const [modalOpen, setModalOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function fetchVenue() {
      try {
        const [vRes, bRes] = await Promise.all([
          api.listVenues(),
          api.getVenueBundle(activeVenueId),
        ]);
        if (cancelled) return;
        setVenues(vRes.venues);
        setBundle(bRes);
        setTraces(bRes.last_traces || []);
        setSelectedSeat(null);
        setSeatCodeInput("");
        setSearchResult(null);
        setSortResult(null);
        setTableViewMode("all");
      } catch (e) {
        if (cancelled) return;
        setBanner({
          type: "error",
          text: e instanceof Error ? e.message : "Failed to connect to FastAPI backend.",
        });
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    fetchVenue();
    return () => {
      cancelled = true;
    };
  }, [activeVenueId]);

  const selectSeatCell = (cell: SeatCell | null) => {
    setSelectedSeat(cell);
    setSeatCodeInput(cell ? cell.seat_code : "");
  };

  const switchVenue = (vid: number) => {
    if (vid === activeVenueId) return;
    setLoading(true);
    setActiveVenueId(vid);
  };

  const refreshVenueList = async () => {
    try {
      const vRes = await api.listVenues();
      setVenues(vRes.venues);
    } catch {
      // ignore background refresh error
    }
  };

  const handleBook = async (payload: {
    customer_id: string;
    customer_name: string;
    row?: number;
    col?: number;
    seat_code?: string;
    priority: number;
  }) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.bookSeat({ venue_id: activeVenueId, ...payload });
      setBundle(res.bundle);
      setTraces(res.traces as DSATrace[]);
      selectSeatCell(null);
      setSearchResult(null);
      setSortResult(null);
      setTableViewMode("all");
      setBanner({ type: "success", text: res.message });
      await refreshVenueList();
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Booking failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleCancelBooking = async (bookingId: number) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.cancelBooking(bookingId);
      setBundle(res.bundle);
      setTraces(res.traces as DSATrace[]);
      selectSeatCell(null);
      setSearchResult(null);
      setSortResult(null);
      setTableViewMode("all");
      setBanner({
        type: res.auto_assigned_booking ? "info" : "success",
        text: res.message,
      });
      await refreshVenueList();
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Cancellation failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleJoinWaitlist = async (payload: {
    customer_id: string;
    customer_name: string;
    priority: number;
  }) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.joinWaitlist({ venue_id: activeVenueId, ...payload });
      setBundle(res.bundle);
      setTraces(res.traces as DSATrace[]);
      setBanner({ type: "info", text: res.message });
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Failed to join waiting queue.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleUndo = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.undoLastAction(activeVenueId);
      setBundle(res.bundle);
      setTraces(res.traces as DSATrace[]);
      selectSeatCell(null);
      setSearchResult(null);
      setSortResult(null);
      setTableViewMode("all");
      setBanner({ type: "info", text: res.message });
      await refreshVenueList();
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Undo failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleFindNextAvailable = async () => {
    setBanner(null);
    try {
      const res = await api.findNextAvailableSeat(activeVenueId);
      if (res.found && res.seat && bundle) {
        const cell = bundle.matrix.grid[res.seat.row][res.seat.col];
        selectSeatCell(cell);
        setBanner({
          type: "info",
          text: `Linear Scan found next available seat ${res.seat.seat_code} at LOC=${res.LOC} after ${res.comparisons} comparison(s).`,
        });
      } else {
        setBanner({
          type: "error",
          text: `Linear Scan finished (${res.comparisons} cells checked, LOC=0) — Hall is 100% full!`,
        });
      }
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Scan failed.",
      });
    }
  };

  const handleSearch = async (params: {
    query: string;
    type: "seat_code" | "customer_name" | "customer_id";
    algorithm: "linear" | "binary" | "sll_unsorted" | "srchsl_descending";
  }) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.searchBookings({ venue_id: activeVenueId, ...params });
      setSearchResult(res);
      setTableViewMode("search");
      return res;
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Search failed.",
      });
      return null;
    } finally {
      setBusy(false);
    }
  };

  const handleSort = async (params: {
    by: "seat_code" | "customer_name" | "customer_id" | "row_col" | "priority" | "booked_at";
    order: "asc" | "desc";
    algorithm: SortAlgorithm;
  }) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.sortBookings({ venue_id: activeVenueId, ...params });
      setSortResult(res);
      setTableViewMode("sort");
      return res;
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Sort failed.",
      });
      return null;
    } finally {
      setBusy(false);
    }
  };

  const handleMoveDllCursor = async (direction: "next" | "prev" | "head" | "tail") => {
    try {
      const res = await api.moveDllCursor(activeVenueId, direction);
      if (bundle) {
        setBundle({ ...bundle, dll: res.dll });
      }
      if (!res.moved && res.reason) {
        setBanner({ type: "info", text: res.reason });
      }
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Failed to move DLL cursor.",
      });
    }
  };

  const handleRotateCircular = async (action: "rotate" | "reset") => {
    try {
      const res = await api.rotateCircular(activeVenueId, action);
      if (bundle) {
        setBundle({ ...bundle, cll: res.cll });
      }
      if (res.wrapped_around) {
        setBanner({
          type: "info",
          text: "Circular Wrap-Around: PTR moved from TAIL->NEXT back to HEAD!",
        });
      }
    } catch (e) {
      setBanner({
        type: "error",
        text: e instanceof Error ? e.message : "Failed to rotate circular list.",
      });
    }
  };

  const handleDemoSeed = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.demoSeedBookings(activeVenueId);
      setBundle(res.bundle);
      setTraces(res.bundle.last_traces || []);
      setBanner({ type: "success", text: res.message });
      await refreshVenueList();
    } catch (e) {
      setBanner({ type: "error", text: e instanceof Error ? e.message : "Seed failed." });
    } finally {
      setBusy(false);
    }
  };

  const handleDemoFill = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.demoFillVenue(activeVenueId);
      setBundle(res.bundle);
      setBanner({ type: "info", text: res.message });
      await refreshVenueList();
    } catch (e) {
      setBanner({ type: "error", text: e instanceof Error ? e.message : "Fill failed." });
    } finally {
      setBusy(false);
    }
  };

  const handleResetVenue = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.resetVenue(activeVenueId);
      setBundle(res.bundle);
      setTraces([]);
      selectSeatCell(null);
      setSearchResult(null);
      setSortResult(null);
      setTableViewMode("all");
      setBanner({ type: "info", text: res.message });
      await refreshVenueList();
    } catch (e) {
      setBanner({ type: "error", text: e instanceof Error ? e.message : "Reset failed." });
    } finally {
      setBusy(false);
    }
  };

  const handleCreateVenue = async (payload: {
    name: string;
    venue_type: VenueType;
    total_rows: number;
    total_cols: number;
    description?: string;
  }) => {
    setBusy(true);
    try {
      const res = await api.createVenue(payload);
      await refreshVenueList();
      switchVenue(res.venue.id);
      setBanner({ type: "success", text: `Created venue '${res.venue.name}' (${res.venue.total_rows}×${res.venue.total_cols}).` });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F5F7FA] text-slate-900">
      {/* Top Architectural Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <div className="flex items-center gap-2.5">
              <Link href="/" className="text-lg font-bold tracking-tight text-slate-900">
                Smart Seat Selector
              </Link>
              <span className="rounded-md bg-indigo-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-700 border border-indigo-200">
                CSC-102 DSA
              </span>
              {bundle && (
                <span
                  className={`rounded-md px-2 py-0.5 font-mono text-[11px] font-medium border ${
                    bundle.storage_mode === "neon_postgres"
                      ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                      : "border-amber-200 bg-amber-50 text-amber-800"
                  }`}
                >
                  {bundle.storage_mode === "neon_postgres"
                    ? "Neon PostgreSQL Connected"
                    : "In-Memory Demo Mode"}
                </span>
              )}
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              Aligned with Dr. Syeda Nazia Ashraf&apos;s CSC-102 Lectures · 2D Matrix, Linked Lists (SLL/DLL/CLL), Stack (LIFO), Queue (FIFO), Search & Sort
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busy || loading}
              onClick={handleDemoSeed}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 cursor-pointer"
            >
              Load Sample Bookings
            </button>
            <button
              type="button"
              disabled={busy || loading}
              onClick={handleDemoFill}
              className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 hover:bg-amber-100 disabled:opacity-50 cursor-pointer"
            >
              Fill Hall (Test Waitlist)
            </button>
            <button
              type="button"
              disabled={busy || loading}
              onClick={handleResetVenue}
              className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50 cursor-pointer"
            >
              Reset Venue
            </button>
            <button
              type="button"
              onClick={() => setModalOpen(true)}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
            >
              + New Venue
            </button>
          </div>
        </div>

        {/* Venue Selector Tabs */}
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center gap-2 border-t border-slate-100 px-4 py-2.5 sm:px-6">
          {venues.map((v) => {
            const active = v.id === activeVenueId;
            return (
              <button
                key={v.id}
                type="button"
                onClick={() => switchVenue(v.id)}
                className={`flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs transition cursor-pointer ${
                  active
                    ? "border-indigo-600 bg-indigo-600 text-white shadow-xs"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                <span className="font-semibold">{v.name}</span>
                <span
                  className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                    active ? "bg-indigo-500 text-white" : "bg-white text-slate-500"
                  }`}
                >
                  {VENUE_BADGE[v.venue_type]} · {v.total_rows}×{v.total_cols}
                </span>
                <span
                  className={`font-mono text-[10px] ${
                    active ? "text-indigo-100" : "text-slate-400"
                  }`}
                >
                  {v.booked_seats ?? 0}/{v.total_seats ?? v.total_rows * v.total_cols}
                </span>
              </button>
            );
          })}
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] space-y-6 px-4 py-6 sm:px-6">
        {/* Status Banner */}
        {banner && (
          <div
            className={`flex items-center justify-between rounded-xl border px-4 py-3 text-xs font-medium ${
              banner.type === "error"
                ? "border-rose-200 bg-rose-50 text-rose-800"
                : banner.type === "info"
                ? "border-indigo-200 bg-indigo-50 text-indigo-900"
                : "border-emerald-200 bg-emerald-50 text-emerald-900"
            }`}
          >
            <span>{banner.text}</span>
            <button
              type="button"
              onClick={() => setBanner(null)}
              className="ml-4 font-bold opacity-60 hover:opacity-100 cursor-pointer"
            >
              ✕
            </button>
          </div>
        )}

        {loading || !bundle ? (
          <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
            Loading venue matrix and reconstructing DSA structures...
          </div>
        ) : (
          <>
            {/* Top Grid: Seat Matrix (Left) + Booking / Waitlist / Undo (Right) */}
            <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
              <div className="xl:col-span-8">
                <SeatGrid
                  venueType={bundle.venue.venue_type}
                  venueName={bundle.venue.name}
                  matrix={bundle.matrix}
                  busiestRow={bundle.busiest_row}
                  selectedSeat={selectedSeat}
                  onSelectSeat={selectSeatCell}
                  onFindNextAvailable={handleFindNextAvailable}
                />
              </div>

              <div className="space-y-5 xl:col-span-4">
                <BookingForm
                  venueId={activeVenueId}
                  isFull={bundle.matrix.is_full}
                  selectedSeat={selectedSeat}
                  seatCodeInput={seatCodeInput}
                  onSeatCodeInputChange={setSeatCodeInput}
                  busy={busy}
                  onBook={handleBook}
                  onCancelBooking={handleCancelBooking}
                  onJoinWaitlist={handleJoinWaitlist}
                />

                <UndoStackPanel
                  stack={bundle.undo_stack}
                  busy={busy}
                  onUndo={handleUndo}
                />
              </div>
            </div>

            {/* Waitlist Queue Panel */}
            <WaitlistPanel waitlist={bundle.waitlist} isFull={bundle.matrix.is_full} />

            {/* Booking Records + Search & Sort */}
            <BookingTable
              bookings={bundle.bookings}
              busy={busy}
              onCancelBooking={handleCancelBooking}
              onSearch={handleSearch}
              onSort={handleSort}
              onClearSearchSort={() => {
                setTableViewMode("all");
              }}
              activeSearchResult={searchResult}
              activeSortResult={sortResult}
              tableViewMode={tableViewMode}
            />

            {/* Live DSA Inspector */}
            <DSAInspectorTabs
              key={bundle.venue.id}
              traces={traces}
              sll={bundle.sll}
              sortedSll={bundle.sorted_sll}
              dll={bundle.dll}
              cll={bundle.cll}
              bst={bundle.bst}
              priorityHeap={bundle.priority_heap}
              hashTable={bundle.hash_table}
              busiestRow={bundle.busiest_row}
              searchResult={searchResult}
              sortResult={sortResult}
              onMoveDllCursor={handleMoveDllCursor}
              onRotateCircular={handleRotateCircular}
              onRunJosephus={async (n, m) => {
                try {
                  return await api.runJosephus(n, m);
                } catch (e) {
                  setBanner({
                    type: "error",
                    text: e instanceof Error ? e.message : "Josephus simulation failed.",
                  });
                  return null;
                }
              }}
              onSearchBst={async (key) => {
                try {
                  return await api.searchBst(activeVenueId, key);
                } catch (e) {
                  setBanner({
                    type: "error",
                    text: e instanceof Error ? e.message : "BST search failed.",
                  });
                  return null;
                }
              }}
              onInspectHashTable={async (strategy, key) => {
                try {
                  return await api.inspectHashTable({
                    venue_id: activeVenueId,
                    strategy,
                    key,
                  });
                } catch (e) {
                  setBanner({
                    type: "error",
                    text: e instanceof Error ? e.message : "Hash table inspection failed.",
                  });
                  return null;
                }
              }}
            />
          </>
        )}
      </main>

      <CustomVenueModal
        open={modalOpen}
        busy={busy}
        onClose={() => setModalOpen(false)}
        onCreate={handleCreateVenue}
      />
    </div>
  );
}
