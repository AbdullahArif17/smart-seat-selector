"use client";

import React from "react";
import { getPriorityBadgeClass, getPriorityLabel } from "@/lib/priority";
import type { WaitlistVisual } from "@/types";

interface WaitlistPanelProps {
  waitlist: WaitlistVisual;
  isFull: boolean;
  showTechnical?: boolean;
  busy?: boolean;
  onFillHall?: () => Promise<void>;
}

export function WaitlistPanel({
  waitlist,
  isFull,
  showTechnical = false,
  busy = false,
  onFillHall,
}: WaitlistPanelProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold text-slate-900">
              {showTechnical ? "Priority Waiting Queue" : `Waiting List (${waitlist.size})`}
            </h2>
            {!waitlist.is_empty ? (
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                Next seat → {waitlist.items[0]?.customer_name}
              </span>
            ) : isFull ? (
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                Open for Signups
              </span>
            ) : (
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
                Standby
              </span>
            )}
          </div>
          <p className="mt-0.5 text-xs text-slate-500">
            {showTechnical
              ? "Higher priority moves toward FRONT (ties stay FIFO) and gets the next freed seat."
              : "Priority order: P3 · VIP → P2 · Priority → P1 · Standard (earlier arrival breaks ties)."}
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
          !isFull &&
          waitlist.is_empty &&
          onFillHall && (
            <button
              type="button"
              disabled={busy}
              onClick={onFillHall}
              className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-50 cursor-pointer"
            >
              Fill Hall &amp; Test Waitlist
            </button>
          )
        )}
      </div>

      {waitlist.is_empty ? (
        <div
          className={`rounded-xl border border-dashed px-4 py-4 text-xs ${
            isFull
              ? "border-amber-300 bg-amber-50/50 text-amber-900"
              : "border-slate-200 bg-slate-50 text-slate-500"
          }`}
        >
          {isFull
            ? "Hall is full and the waiting list is open. Fill in Student / Customer ID, Name, and Priority in the Join Waiting List form above."
            : "Waiting list activates automatically once all seats in this hall are booked (or click Fill Hall & Test Waitlist to try it right now)."}
        </div>
      ) : (
        <div className="space-y-3">
          <div className="overflow-x-auto pb-1">
            <div className="flex items-center gap-2.5">
              {waitlist.items.map((item, idx) => (
                <React.Fragment key={item.waitlist_id}>
                  <div
                    className={`min-w-[195px] rounded-xl border p-3 text-xs ${
                      item.is_front
                        ? "border-amber-400 bg-amber-50 shadow-2xs"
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
                          ? "#1 · Next Seat"
                          : `#${item.position} in queue`}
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
          {!showTechnical && (
            <p className="text-[11px] text-slate-500">
              Cancel any red seat on the map or click Cancel in Bookings below to automatically assign that seat to{" "}
              <span className="font-semibold text-slate-700">{waitlist.items[0]?.customer_name}</span>.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
