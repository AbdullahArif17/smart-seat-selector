"use client";

import React, { useState } from "react";
import { getPriorityBadgeClass, getPriorityLabel, sortRecordsByPriority } from "@/lib/priority";
import type { BookingRecord, SearchResponse, SortAlgorithm, SortResponse } from "@/types";

interface BookingTableProps {
  bookings: BookingRecord[];
  busy: boolean;
  onCancelBooking: (bookingId: number) => Promise<void>;
  onSearch: (params: {
    query: string;
    type: "seat_code" | "customer_name" | "customer_id";
    algorithm: "linear" | "binary" | "sll_unsorted" | "srchsl_descending";
  }) => Promise<SearchResponse | null>;
  onSort: (params: {
    by: "seat_code" | "customer_name" | "customer_id" | "row_col" | "priority" | "booked_at";
    order: "asc" | "desc";
    algorithm: SortAlgorithm;
  }) => Promise<SortResponse | null>;
  onClearSearchSort: () => void;
  activeSearchResult: SearchResponse | null;
  activeSortResult: SortResponse | null;
  tableViewMode: "all" | "search" | "sort";
  onInspectDryRun?: () => void;
}

type QuickSortPreset = "priority_desc" | "seat_asc" | "name_asc" | "newest";

export function BookingTable({
  bookings,
  busy,
  onCancelBooking,
  onSearch,
  onSort,
  onClearSearchSort,
  activeSearchResult,
  activeSortResult,
  tableViewMode,
  onInspectDryRun,
}: BookingTableProps) {
  const [query, setQuery] = useState("");
  const [searchField, setSearchField] = useState<"seat_code" | "customer_name" | "customer_id">("customer_name");
  const [searchAlgo, setSearchAlgo] = useState<"linear" | "binary" | "sll_unsorted" | "srchsl_descending">("linear");

  const [quickSort, setQuickSort] = useState<QuickSortPreset>("priority_desc");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [showInlineSteps, setShowInlineSteps] = useState(false);

  const [sortBy, setSortBy] = useState<"seat_code" | "customer_name" | "customer_id" | "row_col" | "priority" | "booked_at">("priority");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [sortAlgo, setSortAlgo] = useState<SortAlgorithm>("selection");

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      onClearSearchSort();
      return;
    }
    setShowInlineSteps(false);
    await onSearch({
      query: query.trim(),
      type: searchField,
      algorithm: searchAlgo,
    });
  };

  const handleQuickSortChange = async (preset: QuickSortPreset) => {
    setQuickSort(preset);
    if (preset === "priority_desc") {
      onClearSearchSort();
      return;
    }
    setShowInlineSteps(false);
    if (preset === "seat_asc") {
      await onSort({ by: "seat_code", order: "asc", algorithm: sortAlgo });
    } else if (preset === "name_asc") {
      await onSort({ by: "customer_name", order: "asc", algorithm: sortAlgo });
    } else if (preset === "newest") {
      await onSort({ by: "booked_at", order: "desc", algorithm: sortAlgo });
    }
  };

  const handleSortRun = async () => {
    setShowInlineSteps(false);
    await onSort({
      by: sortBy,
      order: sortOrder,
      algorithm: sortAlgo,
    });
  };

  const displayedRows: BookingRecord[] =
    tableViewMode === "search" && activeSearchResult
      ? activeSearchResult.matches || (activeSearchResult.record ? [activeSearchResult.record] : [])
      : tableViewMode === "sort" && activeSortResult
      ? activeSortResult.sorted
      : sortRecordsByPriority(bookings);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Bookings ({bookings.length})
          </h2>
          <p className="text-xs text-slate-500">
            Higher priority appears first by default (P3 · VIP → P2 · Priority → P1 · Standard).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {tableViewMode !== "all" && (
            <button
              type="button"
              onClick={() => {
                setQuery("");
                setQuickSort("priority_desc");
                onClearSearchSort();
              }}
              className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
            >
              Reset View
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium transition cursor-pointer ${
              showAdvanced
                ? "border-indigo-300 bg-indigo-50 text-indigo-700"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            {showAdvanced ? "Hide DSA Options" : "Search / Sort Algorithms"}
          </button>
        </div>
      </div>

      {/* Simple Search & Sort Bar */}
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
        <form onSubmit={handleSearchSubmit} className="flex flex-1 flex-wrap items-end gap-2 min-w-[260px]">
          <div className="flex-1 min-w-[160px]">
            <label className="mb-1 block text-[11px] font-medium text-slate-600">
              Find a booking
            </label>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, ID, or seat (e.g. A1)"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-600">By</label>
            <select
              value={searchField}
              onChange={(e) => setSearchField(e.target.value as typeof searchField)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800"
            >
              <option value="customer_name">Name</option>
              <option value="seat_code">Seat Code</option>
              <option value="customer_id">Customer ID</option>
            </select>
          </div>
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
          >
            Search
          </button>
        </form>

        <div>
          <label className="mb-1 block text-[11px] font-medium text-slate-600">Sort list</label>
          <select
            value={tableViewMode === "sort" ? quickSort : "priority_desc"}
            disabled={busy}
            onChange={(e) => handleQuickSortChange(e.target.value as QuickSortPreset)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-800"
          >
            <option value="priority_desc">Priority (High to Low)</option>
            <option value="seat_asc">Seat (A to Z)</option>
            <option value="name_asc">Name (A to Z)</option>
            <option value="newest">Newest Booked</option>
          </select>
        </div>
      </div>

      {/* Expandable DSA Algorithm Controls */}
      {showAdvanced && (
        <div className="mb-4 grid grid-cols-1 gap-3 rounded-xl border border-indigo-200 bg-indigo-50/40 p-3 lg:grid-cols-2">
          <div className="flex flex-wrap items-end gap-2">
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-700">
                Search Algorithm
              </label>
              <select
                value={searchAlgo}
                onChange={(e) => setSearchAlgo(e.target.value as typeof searchAlgo)}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800"
              >
                <option value="linear">Linear Search</option>
                <option value="binary">Binary Search</option>
                <option value="sll_unsorted">Unsorted SLL Search</option>
                <option value="srchsl_descending">SRCHSL (Descending Seat)</option>
              </select>
            </div>
            <button
              type="button"
              disabled={busy || !query.trim()}
              onClick={() => {
                setShowInlineSteps(false);
                onSearch({ query: query.trim(), type: searchField, algorithm: searchAlgo });
              }}
              className="rounded-lg border border-indigo-300 bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50 disabled:opacity-50 cursor-pointer"
            >
              Run Search Trace
            </button>
          </div>

          <div className="flex flex-wrap items-end gap-2">
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-700">Field</label>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
                className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
              >
                <option value="priority">Priority</option>
                <option value="seat_code">Seat Code</option>
                <option value="customer_name">Name</option>
                <option value="customer_id">Customer ID</option>
                <option value="row_col">Row / Col</option>
                <option value="booked_at">Timestamp</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-700">Order</label>
              <select
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as typeof sortOrder)}
                className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
              >
                <option value="desc">Desc</option>
                <option value="asc">Asc</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-700">Algorithm</label>
              <select
                value={sortAlgo}
                onChange={(e) => setSortAlgo(e.target.value as typeof sortAlgo)}
                className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
              >
                <option value="selection">Selection Sort</option>
                <option value="insertion">Insertion Sort</option>
                <option value="bubble">Bubble Sort</option>
                <option value="merge">Merge Sort</option>
                <option value="quick">Quick Sort</option>
              </select>
            </div>
            <button
              type="button"
              disabled={busy}
              onClick={handleSortRun}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
            >
              Run Sort
            </button>
          </div>
        </div>
      )}

      {/* Result Banner + Inline Step Breakdown */}
      {tableViewMode === "search" && activeSearchResult && (
        <div className="mb-3 rounded-xl border border-indigo-200 bg-indigo-50 p-3 text-xs text-indigo-900">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>
              <span className="font-semibold">{activeSearchResult.algorithm}:</span>{" "}
              {activeSearchResult.found
                ? `Found (${activeSearchResult.comparisons ?? activeSearchResult.steps.length} check(s)).`
                : "No matching booking found."}
            </span>
            <div className="flex items-center gap-3">
              {activeSearchResult.steps.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowInlineSteps((v) => !v)}
                  className="font-semibold text-indigo-800 hover:underline cursor-pointer"
                >
                  {showInlineSteps ? "Hide steps" : `Show ${activeSearchResult.steps.length} step(s)`}
                </button>
              )}
              {onInspectDryRun && (
                <button
                  type="button"
                  onClick={onInspectDryRun}
                  className="font-semibold text-indigo-700 hover:underline cursor-pointer"
                >
                  DSA Dry Run →
                </button>
              )}
            </div>
          </div>

          {showInlineSteps && activeSearchResult.steps.length > 0 && (
            <div className="mt-2.5 space-y-1 border-t border-indigo-200/70 pt-2.5 font-mono text-[11px]">
              {activeSearchResult.steps.map((step, i) => (
                <div
                  key={i}
                  className="flex flex-wrap items-center gap-2 rounded-md border border-indigo-100 bg-white px-2.5 py-1.5 text-slate-700"
                >
                  <span className="font-bold text-indigo-700">Step {i + 1}:</span>
                  {Object.entries(step).map(([k, v]) => (
                    <span key={k} className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px]">
                      {k}={typeof v === "boolean" ? (v ? "TRUE" : "FALSE") : String(v)}
                    </span>
                  ))}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tableViewMode === "sort" && activeSortResult && (
        <div className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>
              Sorted by <span className="font-semibold">{activeSortResult.field}</span> ({activeSortResult.order}) using{" "}
              <span className="font-semibold">{activeSortResult.algorithm}</span> · {activeSortResult.total_comparisons} comparisons.
            </span>
            <div className="flex items-center gap-3">
              {activeSortResult.passes.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowInlineSteps((v) => !v)}
                  className="font-semibold text-emerald-900 hover:underline cursor-pointer"
                >
                  {showInlineSteps ? "Hide passes" : `Show ${activeSortResult.passes.length} pass(es)`}
                </button>
              )}
              {onInspectDryRun && (
                <button
                  type="button"
                  onClick={onInspectDryRun}
                  className="font-semibold text-emerald-800 hover:underline cursor-pointer"
                >
                  DSA Dry Run →
                </button>
              )}
            </div>
          </div>

          {showInlineSteps && activeSortResult.passes.length > 0 && (
            <div className="mt-2.5 space-y-1 border-t border-emerald-200/70 pt-2.5 font-mono text-[11px]">
              {activeSortResult.passes.map((p) => (
                <div
                  key={p.pass}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-emerald-100 bg-white px-2.5 py-1.5 text-slate-700"
                >
                  <span className="font-bold text-emerald-800">Pass {p.pass}</span>
                  <span>[{p.state.join(", ")}]</span>
                  <span className="text-slate-500">{p.detail}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Records Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <th className="px-3 py-2.5">Seat</th>
              <th className="px-3 py-2.5">Person</th>
              <th className="px-3 py-2.5">Priority</th>
              <th className="px-3 py-2.5">Booked At</th>
              <th className="px-3 py-2.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {displayedRows.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-3 py-6 text-center text-slate-400">
                  {tableViewMode === "search"
                    ? "No bookings matched your search."
                    : "No active bookings yet. Click an available green seat on the map above."}
                </td>
              </tr>
            ) : (
              displayedRows.map((b) => (
                <tr key={b.booking_id} className="hover:bg-slate-50">
                  <td className="px-3 py-2.5">
                    <div className="font-mono font-semibold text-indigo-700">{b.seat_code}</div>
                    <div className="text-[11px] text-slate-400">
                      Row {b.display_row} · Seat {b.display_col}
                    </div>
                  </td>
                  <td className="px-3 py-2.5">
                    <div className="font-medium text-slate-900">{b.customer_name}</div>
                    <div className="font-mono text-[11px] text-slate-500">{b.customer_id}</div>
                  </td>
                  <td className="px-3 py-2.5 font-mono">
                    <span
                      className={`inline-block rounded px-2 py-0.5 text-[11px] font-semibold ${getPriorityBadgeClass(
                        b.priority
                      )}`}
                    >
                      {getPriorityLabel(b.priority)}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 font-mono text-[11px] text-slate-500">
                    {new Date(b.booked_at).toLocaleTimeString()}
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onCancelBooking(b.booking_id)}
                      className="rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50 cursor-pointer"
                    >
                      Cancel
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
