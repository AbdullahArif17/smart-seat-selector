"use client";

import React from "react";
import type { AvailableSeatScanResult, DSATrace } from "@/types";

interface OperationStepsPanelProps {
  traces: DSATrace[];
  scanResult?: AvailableSeatScanResult | null;
  lastActionLabel?: string | null;
  collapsible?: boolean;
  expanded?: boolean;
  onToggleExpand?: () => void;
  onOpenInspector?: () => void;
}

function formatOperationName(op?: string): string {
  if (!op) return "step";
  return op.replace(/_/g, " ");
}

export function OperationStepsPanel({
  traces,
  scanResult,
  lastActionLabel,
  collapsible = false,
  expanded = true,
  onToggleExpand,
  onOpenInspector,
}: OperationStepsPanelProps) {
  const hasScan = Boolean(scanResult && scanResult.steps.length > 0);
  const hasTraces = traces.length > 0;

  if (!hasScan && !hasTraces) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-5 text-center text-xs text-slate-500">
        No action steps recorded yet. Book a seat, cancel a booking, join the waitlist, or click{" "}
        <span className="font-semibold text-slate-700">Find Next Free Seat</span> to see every step.
      </div>
    );
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold text-slate-900">
              Step-by-Step Execution
            </h2>
            {lastActionLabel && (
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
                {lastActionLabel}
              </span>
            )}
          </div>
          <p className="mt-0.5 text-xs text-slate-500">
            Exact before/after steps executed for the latest action.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {onOpenInspector && (
            <button
              type="button"
              onClick={onOpenInspector}
              className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 cursor-pointer"
            >
              Open Full DSA Inspector →
            </button>
          )}
          {collapsible && onToggleExpand && (
            <button
              type="button"
              onClick={onToggleExpand}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
            >
              {expanded ? "Hide Steps" : `Show Steps (${traces.length + (hasScan ? 1 : 0)})`}
            </button>
          )}
        </div>
      </div>

      {expanded && (
        <div className="mt-4 space-y-4">
          {/* Linear Scan Steps for Find Next Free Seat */}
          {hasScan && scanResult && (
            <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4 text-xs">
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="font-semibold text-slate-900">
                  Linear Scan: Find Next Free Seat
                </div>
                <span className="rounded bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-700 border border-indigo-200">
                  {scanResult.found && scanResult.seat
                    ? `Found ${scanResult.seat.seat_code} at LOC=${scanResult.LOC} (${scanResult.comparisons} checks)`
                    : `Full (${scanResult.comparisons} checked, LOC=0)`}
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                {scanResult.steps.map((st, i) => (
                  <React.Fragment key={`${st.K}-${st.seat_code}`}>
                    <div
                      className={`rounded-lg border px-2.5 py-1.5 font-mono text-[11px] ${
                        st.match
                          ? "border-emerald-300 bg-emerald-50 font-semibold text-emerald-800"
                          : "border-slate-200 bg-white text-slate-600"
                      }`}
                    >
                      <span className="text-slate-400">#{st.K} </span>
                      <span>{st.seat_code}</span>{" "}
                      <span>{st.match ? "✓ open" : "booked"}</span>
                    </div>
                    {i < scanResult.steps.length - 1 && (
                      <span className="font-mono text-slate-300">→</span>
                    )}
                  </React.Fragment>
                ))}
              </div>
            </div>
          )}

          {/* DSA Mutation Steps (Before -> Steps -> After) */}
          {hasTraces && (
            <div className="space-y-3">
              {traces.map((t, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 text-xs"
                >
                  <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-slate-900 px-1.5 font-mono text-[10px] font-bold text-white">
                        {idx + 1}
                      </span>
                      <span className="font-semibold text-slate-900">
                        {t.structure || "Operation"}
                      </span>
                    </div>
                    <span className="rounded-md bg-indigo-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-800">
                      {formatOperationName(t.operation)}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                    <div className="rounded-lg border border-slate-200 bg-white p-3">
                      <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                        Before
                      </div>
                      <div className="font-mono text-[11px] text-slate-700 break-words">
                        {t.before || "N/A"}
                      </div>
                    </div>

                    <div className="rounded-lg border border-indigo-200 bg-indigo-50/60 p-3">
                      <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-indigo-700">
                        Steps Executed
                      </div>
                      <ol className="list-decimal space-y-1 pl-4 font-mono text-[11px] text-indigo-950">
                        {(t.pointer_changes || []).map((step, i) => (
                          <li key={i}>{step}</li>
                        ))}
                      </ol>
                    </div>

                    <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3">
                      <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-emerald-700">
                        After
                      </div>
                      <div className="font-mono text-[11px] text-emerald-950 break-words">
                        {t.after || "N/A"}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
