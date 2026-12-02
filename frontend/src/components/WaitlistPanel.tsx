"use client";

import React from "react";
import { getPriorityBadgeClass, getPriorityLabel } from "@/lib/priority";
import type { WaitlistVisual } from "@/types";

interface WaitlistPanelProps {
  waitlist: WaitlistVisual;
  isFull: boolean;
  showTechnical?: boolean;
}

export function WaitlistPanel({
  waitlist,
  isFull,
  showTechnical = false,
}: WaitlistPanelProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            {showTechnical ? "Priority Waiting Queue" : `Waiting List (${waitlist.size})`}
          </h2>
          <p className="text-xs text-slate-500">
            {showTechnical
              ? "Higher priority moves toward FRONT (ties stay FIFO) and gets the next freed seat."
              : "Higher priority requests go first when a seat opens up."}
          </p>
        </div>
        {showTechnical ? (
          <div className="flex items-center gap-2 font-mono text-[11px]">
            <span className="rounded bg-amber-50 px-2 py-0.5 text-amber-800 border border-amber-200">
              COUNT={waitlist.count ?? waitlist.size}/{waitlist.maxsize ?? waitlist.max_size}
            </span>
            <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-600">
              front={waitlist.front_index}, rear={waitlist.rear_index}
            </span>
          </div>
        ) : (
          !waitlist.is_empty && (
            <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800">
              {waitlist.size} waiting
            </span>
          )
        )}
      </div>

      {waitlist.is_empty ? (
        <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-4 py-5 text-center text-xs text-slate-500">
          {isFull
            ? "No one is on the waiting list yet. Use the form above to add someone."
            : "Seats are still open. The waiting list becomes active when the hall is full."}
        </div>
      ) : (
        <div className="overflow-x-auto pb-1">
          <div className="flex items-center gap-2.5">
            {waitlist.items.map((item, idx) => (
              <React.Fragment key={item.waitlist_id}>
                <div
                  className={`min-w-[185px] rounded-xl border p-3 text-xs ${
                    item.is_front
                      ? "border-amber-400 bg-amber-50"
                      : "border-slate-200 bg-slate-50"
                  }`}
                >
                  <div className="mb-1.5 flex items-center justify-between gap-2 font-mono text-[10px]">
                    <span className="font-bold text-amber-800">
                      {showTechnical
                        ? item.is_front
                          ? "FRONT"
                          : item.is_rear
                          ? "REAR"
                          : `#${item.position}`
                        : item.is_front
                        ? "#1 · Next in line"
                        : `#${item.position}`}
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
                  {showTechnical && (
                    <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-slate-400">
                      <span>Pos {item.position} · NEXT→{item.next_address}</span>
                      <span>{item.address}</span>
                    </div>
                  )}
                </div>
                {idx < waitlist.items.length - 1 && (
                  <span className="font-mono text-sm font-bold text-slate-300">→</span>
                )}
              </React.Fragment>
            ))}
            {showTechnical && <span className="font-mono text-xs text-slate-400">→ NULL</span>}
          </div>
        </div>
      )}
    </section>
  );
}
