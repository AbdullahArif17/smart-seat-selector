"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type {
  AvailableSeatScanResult,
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
import { DSAInspectorTabs, type InspectorTab } from "@/components/DSAInspectorTabs";
import { OperationStepsPanel } from "@/components/OperationStepsPanel";
import { SeatGrid } from "@/components/SeatGrid";
import { WaitlistPanel } from "@/components/WaitlistPanel";

interface VenueWorkspaceProps {
  initialVenueId?: number;
}

export function VenueWorkspace({ initialVenueId }: VenueWorkspaceProps) {
  const [venues, setVenues] = useState<Venue[]>([]);
  const [activeVenueId, setActiveVenueId] = useState<number>(initialVenueId || 1);
  const [bundle, setBundle] = useState<VenueBundle | null>(null);
  const [selectedSeat, setSelectedSeat] = useState<SeatCell | null>(null);
  const [seatCodeInput, setSeatCodeInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [viewMode, setViewMode] = useState<"booking" | "dsa">("booking");
  const [inspectorTab, setInspectorTab] = useState<InspectorTab>("traces");
  const [toolsOpen, setToolsOpen] = useState(false);
  const [banner, setBanner] = useState<{ type: "success" | "error" | "info"; text: string } | null>(
    null
  );
  const [traces, setTraces] = useState<DSATrace[]>([]);
  const [scanResult, setScanResult] = useState<AvailableSeatScanResult | null>(null);
  const [lastActionLabel, setLastActionLabel] = useState<string | null>(null);
  const [showStepsPanel, setShowStepsPanel] = useState(false);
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
        setScanResult(null);
        setLastActionLabel(bRes.last_traces?.length ? "Latest Saved Action" : null);
        setShowStepsPanel(false);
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
      setScanResult(null);
      setLastActionLabel(`Booked ${String(res.booking.seat_code || payload.seat_code || "Seat")}`);
      setShowStepsPanel(false);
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
      setScanResult(null);
      setLastActionLabel(res.auto_assigned_booking ? "Canceled & Auto-Assigned from Waitlist" : "Canceled Booking");
      setShowStepsPanel(false);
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
      setScanResult(null);
      setLastActionLabel("Joined Priority Waiting List");
      setShowStepsPanel(false);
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
      setScanResult(null);
      setLastActionLabel("Undid Last Action");
      setShowStepsPanel(false);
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
      setScanResult(res);
      setLastActionLabel(
        res.found && res.seat
          ? `Found Open Seat ${res.seat.seat_code}`
          : "Hall Full Scan"
      );
      setShowStepsPanel(false);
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
          text: `Linear scan finished (${res.comparisons} checked, LOC=0): hall is full.`,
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
      setScanResult(null);
      setLastActionLabel("Loaded Sample Bookings");
      setShowStepsPanel(false);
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
      setScanResult(null);
      setLastActionLabel("Filled Hall (Waitlist Open)");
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
      setScanResult(null);
      setLastActionLabel(null);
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

  const topUndoItem = bundle?.undo_stack.items[0] ?? null;

  return (
    <div className="min-h-screen bg-[#F5F7FA] text-slate-900">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <Link href="/" className="text-lg font-bold tracking-tight text-slate-900">
              Smart Seat Selector
            </Link>
            {bundle && (
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                  bundle.storage_mode === "neon_postgres"
                    ? "bg-emerald-50 text-emerald-700"
                    : "bg-amber-50 text-amber-800"
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    bundle.storage_mode === "neon_postgres" ? "bg-emerald-500" : "bg-amber-500"
                  }`}
                />
                {bundle.storage_mode === "neon_postgres" ? "Synced" : "Demo"}
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {/* Mode Switch */}
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setViewMode("booking")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
                  viewMode === "booking"
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Seat Booking
              </button>
              <button
                type="button"
                onClick={() => setViewMode("dsa")}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
                  viewMode === "dsa"
                    ? "bg-slate-900 text-white shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <span>DSA Inspector</span>
                {traces.length > 0 && (
                  <span
                    className={`rounded-full px-1.5 py-0.5 font-mono text-[10px] leading-none ${
                      viewMode === "dsa"
                        ? "bg-indigo-500 text-white"
                        : "bg-indigo-100 text-indigo-700"
                    }`}
                  >
                    {traces.length}
                  </span>
                )}
              </button>
            </div>

            {/* Hall Actions Dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setToolsOpen((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                <span>Manage Hall</span>
                <span className="text-[10px] text-slate-400">▾</span>
              </button>

              {toolsOpen && (
                <>
                  <div
                    className="fixed inset-0 z-30"
                    onClick={() => setToolsOpen(false)}
                  />
                  <div className="absolute right-0 z-40 mt-2 w-56 rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg text-xs">
                    <button
                      type="button"
                      disabled={busy || loading}
                      onClick={() => {
                        setToolsOpen(false);
                        handleDemoSeed();
                      }}
                      className="w-full rounded-lg px-3 py-2 text-left font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50 cursor-pointer"
                    >
                      Load Sample Bookings
                    </button>
                    <button
                      type="button"
                      disabled={busy || loading}
                      onClick={() => {
                        setToolsOpen(false);
                        handleDemoFill();
                      }}
                      className="w-full rounded-lg px-3 py-2 text-left font-medium text-amber-800 hover:bg-amber-50 disabled:opacity-50 cursor-pointer"
                    >
                      Fill Hall (Test Waitlist)
                    </button>
                    <button
                      type="button"
                      disabled={busy || loading}
                      onClick={() => {
                        setToolsOpen(false);
                        handleResetVenue();
                      }}
                      className="w-full rounded-lg px-3 py-2 text-left font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-50 cursor-pointer"
                    >
                      Reset Current Hall
                    </button>
                    <div className="my-1 border-t border-slate-100" />
                    <button
                      type="button"
                      onClick={() => {
                        setToolsOpen(false);
                        setModalOpen(true);
                      }}
                      className="w-full rounded-lg px-3 py-2 text-left font-semibold text-indigo-700 hover:bg-indigo-50 cursor-pointer"
                    >
                      + Add New Hall
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Venue Selector Tabs */}
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center gap-2 border-t border-slate-100 px-4 py-2.5 sm:px-6">
          {venues.map((v) => {
            const active = v.id === activeVenueId;
            const total = v.total_seats ?? v.total_rows * v.total_cols;
            const booked = v.booked_seats ?? 0;
            const free = Math.max(0, total - booked);
            return (
              <button
                key={v.id}
                type="button"
                onClick={() => switchVenue(v.id)}
                className={`flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs transition cursor-pointer ${
                  active
                    ? "border-indigo-600 bg-indigo-600 text-white shadow-xs"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                <span className="font-semibold">{v.name}</span>
                <span
                  className={`rounded-md px-1.5 py-0.5 font-mono text-[10px] ${
                    active
                      ? "bg-indigo-500 text-white"
                      : free === 0
                      ? "bg-rose-100 text-rose-700"
                      : "bg-white text-slate-500"
                  }`}
                >
                  {free === 0 ? "Full" : `${free} free`}
                </span>
              </button>
            );
          })}
        </div>
      </header>

      <main className="mx-auto max-w-[1320px] space-y-5 px-4 py-6 sm:px-6">
        {/* Status Banner */}
        {banner && (
          <div
            className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border px-4 py-3 text-xs font-medium ${
              banner.type === "error"
                ? "border-rose-200 bg-rose-50 text-rose-800"
                : banner.type === "info"
                ? "border-indigo-200 bg-indigo-50 text-indigo-900"
                : "border-emerald-200 bg-emerald-50 text-emerald-900"
            }`}
          >
            <span>{banner.text}</span>
            <div className="flex items-center gap-3">
              {viewMode === "booking" && traces.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setInspectorTab("traces");
                    setViewMode("dsa");
                  }}
                  className="font-semibold underline underline-offset-2 hover:opacity-80 cursor-pointer"
                >
                  See DSA Trace →
                </button>
              )}
              <button
                type="button"
                onClick={() => setBanner(null)}
                className="font-bold opacity-60 hover:opacity-100 cursor-pointer"
              >
                ✕
              </button>
            </div>
          </div>
        )}

        {loading || !bundle ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
            Loading venue seats...
          </div>
        ) : viewMode === "booking" ? (
          <>
            {/* Top Grid: Seat Map (Left) + Booking / Undo Card (Right) */}
            <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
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

              <div className="space-y-4 xl:col-span-4">
                <BookingForm
                  venueId={activeVenueId}
                  isFull={bundle.matrix.is_full}
                  hasWaitlist={!bundle.waitlist.is_empty}
                  selectedSeat={selectedSeat}
                  seatCodeInput={seatCodeInput}
                  onSeatCodeInputChange={setSeatCodeInput}
                  onClearSelection={() => selectSeatCell(null)}
                  busy={busy}
                  onBook={handleBook}
                  onCancelBooking={handleCancelBooking}
                  onJoinWaitlist={handleJoinWaitlist}
                />

                {/* Compact Undo Card */}
                <section className="flex items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3.5 shadow-xs">
                  <div className="min-w-0">
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                      Last Action
                    </div>
                    <div className="truncate text-xs font-medium text-slate-700">
                      {topUndoItem
                        ? `${topUndoItem.action_type.replace(/_/g, " ")}: ${topUndoItem.seat_code || "-"} (${topUndoItem.customer_name})`
                        : "Nothing to undo"}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={busy || bundle.undo_stack.is_empty}
                    onClick={handleUndo}
                    className="shrink-0 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-100 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                  >
                    Undo{bundle.undo_stack.size > 0 ? ` (${bundle.undo_stack.size})` : ""}
                  </button>
                </section>
              </div>
            </div>

            {/* Waitlist Panel (always visible for quick priority inspection & testing) */}
            <WaitlistPanel
              waitlist={bundle.waitlist}
              isFull={bundle.matrix.is_full}
              busy={busy}
              onFillHall={handleDemoFill}
            />

            {/* Step-by-Step Execution Panel */}
            <OperationStepsPanel
              traces={traces}
              scanResult={scanResult}
              lastActionLabel={lastActionLabel}
              collapsible
              expanded={showStepsPanel}
              onToggleExpand={() => setShowStepsPanel((v) => !v)}
              onOpenInspector={() => {
                setInspectorTab("traces");
                setViewMode("dsa");
              }}
            />

            {/* Bookings Table */}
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
              onInspectDryRun={() => {
                setInspectorTab("dryrun");
                setViewMode("dsa");
              }}
            />
          </>
        ) : (
          <>
            {/* Quick Summary Strip in DSA Inspector Mode */}
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs shadow-xs">
                <div className="text-slate-400 font-medium">2-D Seat Matrix</div>
                <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
                  M[{bundle.matrix.rows}][{bundle.matrix.cols}]
                </div>
                <div className="mt-0.5 text-[11px] text-slate-500">
                  {bundle.matrix.booked_seats}/{bundle.matrix.total_seats} booked
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs shadow-xs">
                <div className="text-slate-400 font-medium">Busiest Row (MAX/LOC)</div>
                <div className="mt-1 font-mono text-sm font-semibold text-indigo-700">
                  {bundle.busiest_row.MAX > 0 && bundle.busiest_row.row_label
                    ? `Row ${bundle.busiest_row.row_label}`
                    : "None"}
                </div>
                <div className="mt-0.5 font-mono text-[11px] text-slate-500">
                  MAX={bundle.busiest_row.MAX}, LOC={bundle.busiest_row.LOC}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs shadow-xs">
                <div className="text-slate-400 font-medium">LIFO Undo Stack</div>
                <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
                  TOS={bundle.undo_stack.tos ?? bundle.undo_stack.size} /{" "}
                  {bundle.undo_stack.maxstk ?? bundle.undo_stack.max_size}
                </div>
                <div className="mt-0.5 text-[11px] text-slate-500">
                  {bundle.undo_stack.is_empty ? "Empty (Underflow ready)" : "Active stack frames"}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs shadow-xs">
                <div className="text-slate-400 font-medium">Priority Waiting Queue</div>
                <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
                  COUNT={bundle.waitlist.count ?? bundle.waitlist.size} /{" "}
                  {bundle.waitlist.maxsize ?? bundle.waitlist.max_size}
                </div>
                <div className="mt-0.5 text-[11px] text-slate-500">
                  {bundle.waitlist.is_empty ? "FRONT = NULL" : `FRONT: ${bundle.waitlist.items[0]?.customer_name}`}
                </div>
              </div>
            </div>

            <DSAInspectorTabs
              key={bundle.venue.id}
              traces={traces}
              scanResult={scanResult}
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
              undoStack={bundle.undo_stack}
              waitlist={bundle.waitlist}
              isFull={bundle.matrix.is_full}
              busy={busy}
              onUndo={handleUndo}
              activeTab={inspectorTab}
              onTabChange={setInspectorTab}
              onMoveDllCursor={handleMoveDllCursor}
              onRotateCircular={handleRotateCircular}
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
