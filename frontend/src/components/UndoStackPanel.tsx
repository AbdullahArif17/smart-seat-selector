"use client";

import React from "react";
import type { StackVisual } from "@/types";

interface UndoStackPanelProps {
  stack: StackVisual;
  busy: boolean;
  onUndo: () => Promise<void>;
}

export function UndoStackPanel({ stack, busy, onUndo }: UndoStackPanelProps) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            LIFO Undo Stack
          </h2>
          <p className="text-xs text-slate-500">
            Displayed <span className="font-mono">TOP</span> to bottom (Lab 7 linked stack).
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
            TOS={stack.tos ?? stack.size} / MAXSTK={stack.maxstk ?? stack.max_size}
          </span>
          <button
            type="button"
            disabled={busy}
            onClick={onUndo}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
            title={
              stack.is_empty
                ? "Click to observe Stack Underflow check"
                : "Pop TOP action and revert state"
            }
          >
            Undo Last Action (POP)
          </button>
        </div>
      </div>

      {stack.is_empty ? (
        <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 px-4 py-5 text-center text-xs text-slate-500">
          Stack is empty (<span className="font-mono">TOP = NULL</span>). Clicking POP will trigger{" "}
          <span className="font-mono text-rose-600">Stack Underflow</span> check.
        </div>
      ) : (
        <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
          {stack.items.map((item) => (
            <div
              key={`${item.address}-${item.stack_index}`}
              className={`flex items-center justify-between rounded-lg border px-3 py-2 text-xs ${
                item.is_top
                  ? "border-indigo-300 bg-indigo-50"
                  : "border-slate-200 bg-slate-50"
              }`}
            >
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  {item.is_top && (
                    <span className="rounded bg-indigo-600 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                      TOP
                    </span>
                  )}
                  <span className="font-mono font-semibold text-slate-800 uppercase">
                    {item.action_type}
                  </span>
                  <span className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] text-slate-700 border border-slate-200">
                    {item.seat_code || "-"}
                  </span>
                </div>
                <div className="mt-1 truncate text-slate-600">
                  {item.customer_name} ({item.customer_id})
                </div>
              </div>
              <div className="shrink-0 text-right font-mono text-[10px] text-slate-400">
                <div>{item.address}</div>
                <div>→ {item.next_address}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
