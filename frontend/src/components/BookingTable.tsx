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
}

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
}: BookingTableProps) {
  const [query, setQuery] = useState("");
  const [searchField, setSearchField] = useState<"seat_code" | "customer_name" | "customer_id">("seat_code");
  const [searchAlgo, setSearchAlgo] = useState<"linear" | "binary" | "sll_unsorted" | "srchsl_descending">("linear");

  const [sortBy, setSortBy] = useState<"seat_code" | "customer_name" | "customer_id" | "row_col" | "priority" | "booked_at">("seat_code");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [sortAlgo, setSortAlgo] = useState<SortAlgorithm>("selection");

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      onClearSearchSort();
      return;
    }
    await onSearch({
      query: query.trim(),
      type: searchField,
      algorithm: searchAlgo,
    });
  };

  const handleSortRun = async () => {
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
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Booking Records · Search &amp; Sort
          </h2>
          <p className="text-xs text-slate-500">
            Ordered by priority (P3 VIP first), or run Search &amp; Lecture 9 sorting step by step.
          </p>
        </div>
        {tableViewMode !== "all" && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              onClearSearchSort();
            }}
            className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
          >
            Reset View ({bookings.length} active)
          </button>
        )}
      </div>

      {/* Search & Sort Controls */}
      <div className="mb-4 grid grid-cols-1 gap-3 lg:grid-cols-2">
        {/* Search Bar */}
        <form
          onSubmit={handleSearchSubmit}
          className="flex flex-wrap items-end gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3"
        >
          <div className="flex-1 min-w-[140px]">
            <label className="mb-1 block text-[11px] font-medium text-slate-600">
              Search Query (ITEM / SKEY)
            </label>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., A1 or Abdullah"
              className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-600">Field</label>
            <select
              value={searchField}
              onChange={(e) => setSearchField(e.target.value as typeof searchField)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
            >
              <option value="seat_code">Seat Code</option>
              <option value="customer_name">Customer Name</option>
              <option value="customer_id">Customer ID</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-600">Algorithm</label>
            <select
              value={searchAlgo}
              onChange={(e) => setSearchAlgo(e.target.value as typeof searchAlgo)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
            >
              <option value="linear">Linear Search</option>
              <option value="binary">Binary Search</option>
              <option value="sll_unsorted">Unsorted SLL Search</option>
              <option value="srchsl_descending">SRCHSL (Descending)</option>
            </select>
          </div>
          <button
            type="submit"
            disabled={busy}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
          >
            Search
          </button>
        </form>

        {/* Sort Controls */}
        <div className="flex flex-wrap items-end gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-600">Sort By</label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
            >
              <option value="seat_code">Seat Code</option>
              <option value="customer_name">Customer Name</option>
              <option value="customer_id">Customer ID</option>
              <option value="row_col">Row / Column</option>
              <option value="priority">Priority</option>
              <option value="booked_at">Timestamp</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-600">Order</label>
            <select
              value={sortOrder}
              onChange={(e) => setSortOrder(e.target.value as typeof sortOrder)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
            >
              <option value="asc">Ascending</option>
              <option value="desc">Descending</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-600">Algorithm</label>
            <select
              value={sortAlgo}
              onChange={(e) => setSortAlgo(e.target.value as typeof sortAlgo)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-800"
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
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
          >
            Sort Records
          </button>
        </div>
      </div>

      {/* Result Banner */}
      {tableViewMode === "search" && activeSearchResult && (
        <div className="mb-3 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs text-indigo-900">
          <span className="font-semibold">{activeSearchResult.algorithm}:</span>{" "}
          {activeSearchResult.found
            ? `Found at LOC=${activeSearchResult.LOC} (${activeSearchResult.comparisons ?? activeSearchResult.steps.length} step(s)).`
            : `Not found (LOC=${activeSearchResult.LOC}).`}{" "}
          <span className="text-indigo-700">See &quot;Search &amp; Sort Dry Run&quot; tab below for step-by-step dry run.</span>
        </div>
      )}

      {tableViewMode === "sort" && activeSortResult && (
        <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-900">
          <span className="font-semibold">{activeSortResult.algorithm}</span> ({activeSortResult.field} ·{" "}
          {activeSortResult.order}): {activeSortResult.total_passes} pass(es), {activeSortResult.total_comparisons} comparisons,{" "}
          {activeSortResult.total_swaps} swap(s).{" "}
          <span className="text-emerald-700">See &quot;Search &amp; Sort Dry Run&quot; tab below for pass snapshots.</span>
        </div>
      )}

      {/* Records Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <th className="px-3 py-2">Seat</th>
              <th className="px-3 py-2">Row / Col</th>
              <th className="px-3 py-2">Customer ID</th>
              <th className="px-3 py-2">Customer Name</th>
              <th className="px-3 py-2">Priority</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Booked At</th>
              <th className="px-3 py-2 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {displayedRows.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-3 py-6 text-center text-slate-400">
                  {tableViewMode === "search"
                    ? "No booking records matched your search."
                    : "No active bookings yet. Click an available green seat or 'Load Sample Bookings'."}
                </td>
              </tr>
            ) : (
              displayedRows.map((b) => (
                <tr key={b.booking_id} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-mono font-semibold text-indigo-700">
                    {b.seat_code}
                  </td>
                  <td className="px-3 py-2 font-mono text-slate-600">
                    R{b.display_row}·C{b.display_col}{" "}
                    <span className="text-[10px] text-slate-400">
                      (M[{b.row}][{b.col}])
                    </span>
                  </td>
                  <td className="px-3 py-2 font-mono text-slate-800">{b.customer_id}</td>
                  <td className="px-3 py-2 font-medium text-slate-900">{b.customer_name}</td>
                  <td className="px-3 py-2 font-mono">
                    <span
                      className={`inline-block rounded px-1.5 py-0.5 text-[11px] font-semibold ${getPriorityBadgeClass(
                        b.priority
                      )}`}
                    >
                      {getPriorityLabel(b.priority)}
                    </span>
                  </td>
                  <td className="px-3 py-2">
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                      {b.status}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-mono text-[11px] text-slate-500">
                    {new Date(b.booked_at).toLocaleTimeString()}
                  </td>
                  <td className="px-3 py-2 text-right">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onCancelBooking(b.booking_id)}
                      className="rounded border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50 cursor-pointer"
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
