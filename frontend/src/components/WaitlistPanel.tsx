"use client";

import React from "react";
import { getPriorityBadgeClass, getPriorityLabel } from "@/lib/priority";
import type { WaitlistVisual } from "@/types";

interface WaitlistPanelProps {
  waitlist: WaitlistVisual;
  isFull: boolean;
}

export function WaitlistPanel({ waitlist, isFull }: WaitlistPanelProps) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Priority Waiting Queue
          </h2>
          <p className="text-xs text-slate-500">
            Higher priority moves closer to <span className="font-mono font-medium">FRONT</span> (ties stay FIFO) and gets the next freed seat.
          </p>
        </div>
        <div className="flex items-center gap-2 font-mono text-[11px]">
          <span className="rounded bg-amber-50 px-2 py-0.5 text-amber-800 border border-amber-200">
            COUNT={waitlist.count ?? waitlist.size}/{waitlist.maxsize ?? waitlist.max_size}
          </span>
          <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-600">
            front={waitlist.front_index}, rear={waitlist.rear_index}
          </span>
        </div>
      </div>

      {waitlist.is_empty ? (
        <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 px-4 py-5 text-center text-xs text-slate-500">
          {isFull
            ? "Queue is empty (FRONT = NULL, REAR = NULL). Use the form above to add waiting customers by priority."
            : "Waiting Queue is empty because seats are still open. Fill the hall or click 'Fill Hall (Test Waitlist)' to test priority queue assignment."}
        </div>
      ) : (
        <div className="overflow-x-auto pb-1">
          <div className="flex items-center gap-2">
            {waitlist.items.map((item, idx) => (
              <React.Fragment key={item.waitlist_id}>
                <div
                  className={`min-w-[180px] rounded-lg border p-3 text-xs ${
                    item.is_front
                      ? "border-amber-400 bg-amber-50"
                      : "border-slate-200 bg-slate-50"
                  }`}
                >
                  <div className="mb-1 flex items-center justify-between gap-2 font-mono text-[10px]">
                    <span className="font-bold text-amber-800">
                      {item.is_front ? "FRONT" : item.is_rear ? "REAR" : `#${item.position}`}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${getPriorityBadgeClass(
                        item.priority
                      )}`}
                    >
                      {getPriorityLabel(item.priority)}
                    </span>
                  </div>
                  <div className="font-semibold text-slate-900 truncate">
                    {item.customer_name}
                  </div>
                  <div className="font-mono text-[11px] text-slate-600">
                    {item.customer_id}
                  </div>
                  <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-slate-400">
                    <span>Pos {item.position} · NEXT→{item.next_address}</span>
                    <span>{item.address}</span>
                  </div>
                </div>
                {idx < waitlist.items.length - 1 && (
                  <span className="font-mono text-sm font-bold text-slate-400">→</span>
                )}
              </React.Fragment>
            ))}
            <span className="font-mono text-xs text-slate-400">→ NULL</span>
          </div>
        </div>
      )}
    </section>
  );
}
