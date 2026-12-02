"use client";

import React from "react";
import { getPriorityLabel } from "@/lib/priority";
import type { BusiestRowInfo, MatrixSnapshot, SeatCell, VenueType } from "@/types";

interface SeatGridProps {
  venueType: VenueType;
  venueName: string;
  matrix: MatrixSnapshot;
  busiestRow: BusiestRowInfo;
  selectedSeat: SeatCell | null;
  onSelectSeat: (seat: SeatCell) => void;
  onFindNextAvailable: () => void;
  showTechnical?: boolean;
}

const STAGE_LABEL: Record<VenueType, string> = {
  cinema: "SCREEN",
  university: "LECTURE PODIUM",
  event_hall: "MAIN STAGE",
  custom: "FRONT STAGE",
};

export function SeatGrid({
  venueType,
  venueName,
  matrix,
  busiestRow,
  selectedSeat,
  onSelectSeat,
  onFindNextAvailable,
  showTechnical = false,
}: SeatGridProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold text-slate-900">
              {showTechnical ? (
                <>
                  2-D Matrix Seat Map{" "}
                  <span className="font-mono text-xs text-slate-500">
                    M[{matrix.rows}][{matrix.cols}]
                  </span>
                </>
              ) : (
                "Select a Seat"
              )}
            </h2>
            {matrix.is_full ? (
              <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-medium text-rose-700">
                Hall Full · Waitlist Open
              </span>
            ) : (
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                {matrix.available_seats} of {matrix.total_seats} Available
              </span>
            )}
          </div>
          <p className="mt-0.5 text-xs text-slate-500">
            Click a green seat to book it, or click a red seat to view details or cancel.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {showTechnical && busiestRow.MAX > 0 && busiestRow.row_label && (
            <div
              className="rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs text-indigo-800"
              title="Lecture L2 Find MAX/LOC algorithm (1-based row position)"
            >
              Busiest Row: <span className="font-mono font-semibold">Row {busiestRow.row_label}</span>{" "}
              <span className="text-indigo-600">(MAX={busiestRow.MAX}, LOC={busiestRow.LOC})</span>
            </div>
          )}
          <button
            type="button"
            disabled={matrix.is_full}
            onClick={onFindNextAvailable}
            className="rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
          >
            {showTechnical ? "Linear Scan: Next Free Seat" : "Find Next Free Seat"}
          </button>
        </div>
      </div>

      {/* Stage / Screen Bar */}
      <div className="mb-5 flex flex-col items-center">
        <div className="w-4/5 max-w-xl rounded-t-full border-t-4 border-slate-700 bg-slate-100 py-1.5 text-center text-[11px] font-semibold tracking-[0.22em] text-slate-600">
          {STAGE_LABEL[venueType] || venueName}
        </div>
      </div>

      {/* Seat Grid */}
      <div className="overflow-x-auto pb-2">
        <div className="inline-block min-w-full">
          {/* Column Index Header */}
          <div
            className="mb-1.5 grid items-center gap-1.5"
            style={{
              gridTemplateColumns: `2.25rem repeat(${matrix.cols}, minmax(2.35rem, 1fr))`,
            }}
          >
            <div className="text-center font-mono text-[10px] font-semibold text-slate-400">
              {showTechnical ? "R\\C" : ""}
            </div>
            {Array.from({ length: matrix.cols }, (_, c) => (
              <div
                key={c}
                className="text-center font-mono text-[11px] font-medium text-slate-400"
              >
                {c + 1}
              </div>
            ))}
          </div>

          {/* Rows */}
          <div className="space-y-1.5">
            {matrix.grid.map((rowCells, rIdx) => {
              const rowLetter = rowCells[0]?.seat_code.replace(/\d+$/, "") || String(rIdx + 1);
              return (
                <div
                  key={rIdx}
                  className="grid items-center gap-1.5"
                  style={{
                    gridTemplateColumns: `2.25rem repeat(${matrix.cols}, minmax(2.35rem, 1fr))`,
                  }}
                >
                  <div className="flex h-9 items-center justify-center rounded-md bg-slate-100 font-mono text-xs font-semibold text-slate-600">
                    {rowLetter}
                  </div>
                  {rowCells.map((cell) => {
                    const isSelected = selectedSeat?.seat_code === cell.seat_code;
                    const isBooked = cell.status === "booked";

                    let styleClasses =
                      "border-emerald-300 bg-emerald-50 text-emerald-900 hover:bg-emerald-100 hover:border-emerald-500";
                    if (isBooked && isSelected) {
                      styleClasses =
                        "border-amber-500 bg-rose-600 text-white ring-2 ring-amber-400";
                    } else if (isBooked) {
                      styleClasses =
                        "border-rose-300 bg-rose-500/90 text-white hover:bg-rose-600";
                    } else if (isSelected) {
                      styleClasses =
                        "border-indigo-600 bg-indigo-600 text-white ring-2 ring-indigo-300";
                    }

                    return (
                      <button
                        key={cell.seat_code}
                        type="button"
                        onClick={() => onSelectSeat(cell)}
                        title={
                          isBooked
                            ? `${cell.seat_code} - Booked by ${cell.customer_name} (${cell.customer_id}, ${getPriorityLabel(cell.priority)})`
                            : `${cell.seat_code} - Available`
                        }
                        className={`flex h-9 items-center justify-center rounded-lg border font-mono text-[11px] font-semibold transition cursor-pointer ${styleClasses}`}
                      >
                        {cell.seat_code}
                      </button>
                    );
                  })}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Legend + Selected Seat */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-4">
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-3 rounded border border-emerald-400 bg-emerald-100" />
            Available
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-3 rounded border border-rose-400 bg-rose-500" />
            Booked
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-3 rounded border border-indigo-700 bg-indigo-600" />
            Selected
          </span>
        </div>

        {selectedSeat ? (
          <div className="text-xs text-slate-700">
            Selected:{" "}
            <span className="font-mono font-semibold text-indigo-700">{selectedSeat.seat_code}</span>{" "}
            <span className="text-slate-500">
              (Row {selectedSeat.display_row}, Seat {selectedSeat.display_col}
              {showTechnical ? ` · M[${selectedSeat.row}][${selectedSeat.col}]` : ""})
            </span>
          </div>
        ) : (
          <div className="text-xs text-slate-400">No seat selected</div>
        )}
      </div>
    </section>
  );
}
