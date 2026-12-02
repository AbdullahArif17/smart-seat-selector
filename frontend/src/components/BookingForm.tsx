"use client";

import React, { useState } from "react";
import { getPriorityBadgeClass, getPriorityLabel } from "@/lib/priority";
import type { SeatCell } from "@/types";

interface BookingFormProps {
  venueId: number;
  isFull: boolean;
  selectedSeat: SeatCell | null;
  seatCodeInput: string;
  onSeatCodeInputChange: (val: string) => void;
  busy: boolean;
  onBook: (payload: {
    customer_id: string;
    customer_name: string;
    row?: number;
    col?: number;
    seat_code?: string;
    priority: number;
  }) => Promise<void>;
  onCancelBooking: (bookingId: number) => Promise<void>;
  onJoinWaitlist: (payload: {
    customer_id: string;
    customer_name: string;
    priority: number;
  }) => Promise<void>;
}

export function BookingForm({
  isFull,
  selectedSeat,
  seatCodeInput,
  onSeatCodeInputChange,
  busy,
  onBook,
  onCancelBooking,
  onJoinWaitlist,
}: BookingFormProps) {
  const [customerId, setCustomerId] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [priority, setPriority] = useState(1);
  const [localError, setLocalError] = useState<string | null>(null);

  const handleBookSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);

    if (!customerId.trim() || !customerName.trim()) {
      setLocalError("Customer ID and Customer Name are required.");
      return;
    }

    if (isFull) {
      await onJoinWaitlist({
        customer_id: customerId.trim(),
        customer_name: customerName.trim(),
        priority,
      });
      setCustomerId("");
      setCustomerName("");
      return;
    }

    if (!seatCodeInput.trim() && !selectedSeat) {
      setLocalError("Click an available seat on the grid or enter a seat code (e.g., A1).");
      return;
    }

    await onBook({
      customer_id: customerId.trim(),
      customer_name: customerName.trim(),
      row: selectedSeat && seatCodeInput.trim().toUpperCase() === selectedSeat.seat_code ? selectedSeat.row : undefined,
      col: selectedSeat && seatCodeInput.trim().toUpperCase() === selectedSeat.seat_code ? selectedSeat.col : undefined,
      seat_code: seatCodeInput.trim().toUpperCase(),
      priority,
    });
    setCustomerId("");
    setCustomerName("");
  };

  const selectedBooked = selectedSeat?.status === "booked";

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-900">
          {isFull ? "Join Priority Waiting Queue" : "Book a Seat"}
        </h2>
        <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
          {isFull ? "Priority Queue: enqueue()" : "Matrix + SLL + DLL + Stack + Heap"}
        </span>
      </div>

      {/* Selected Booked Seat Quick Inspector & Cancellation */}
      {selectedBooked && selectedSeat && (
        <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 p-3.5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wide text-rose-700">
                Seat {selectedSeat.seat_code} is Currently Booked
              </div>
              <div className="mt-1 text-sm font-medium text-slate-900">
                {selectedSeat.customer_name}{" "}
                <span className="font-mono text-xs text-slate-600">
                  ({selectedSeat.customer_id})
                </span>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-1.5 font-mono text-[11px] text-slate-500">
                <span>Booking #{selectedSeat.booking_id} · M[{selectedSeat.row}][{selectedSeat.col}]</span>
                <span
                  className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${getPriorityBadgeClass(
                    selectedSeat.priority
                  )}`}
                >
                  {getPriorityLabel(selectedSeat.priority)}
                </span>
              </div>
            </div>
            {selectedSeat.booking_id && (
              <button
                type="button"
                disabled={busy}
                onClick={() => onCancelBooking(selectedSeat.booking_id!)}
                className="shrink-0 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-rose-700 disabled:opacity-50 cursor-pointer"
              >
                Cancel Seat
              </button>
            )}
          </div>
        </div>
      )}

      <form onSubmit={handleBookSubmit} className="space-y-3">
        {!isFull && (
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Seat Code (or select from 2-D Grid)
            </label>
            <input
              type="text"
              value={seatCodeInput}
              onChange={(e) => onSeatCodeInputChange(e.target.value.toUpperCase())}
              placeholder="e.g., A1"
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:bg-white focus:outline-none"
            />
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Customer / Student ID
            </label>
            <input
              type="text"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              placeholder="e.g., CSC-25F-045"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Customer Name
            </label>
            <input
              type="text"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              placeholder="e.g., Abdullah Qureshi"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">
            Priority Level
          </label>
          <select
            value={priority}
            onChange={(e) => setPriority(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
          >
            <option value={1}>1: Standard</option>
            <option value={2}>2: Priority / Senior</option>
            <option value={3}>3: Faculty / VIP</option>
          </select>
        </div>

        {localError && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {localError}
          </div>
        )}

        <button
          type="submit"
          disabled={busy || (!isFull && selectedBooked)}
          className={`w-full rounded-lg px-4 py-2.5 text-sm font-semibold text-white transition disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer ${
            isFull
              ? "bg-amber-600 hover:bg-amber-700"
              : "bg-indigo-600 hover:bg-indigo-700"
          }`}
        >
          {busy
            ? "Processing..."
            : isFull
            ? "Join Waiting List (Hall Full)"
            : selectedBooked
            ? "Selected Seat Already Booked (Pick Green Seat)"
            : `Confirm Booking${seatCodeInput ? ` (${seatCodeInput})` : ""}`}
        </button>

        <p className="text-[11px] text-slate-500">
          Duplicate seats and duplicate active Customer IDs in the same hall are blocked.
        </p>
      </form>
    </section>
  );
}
