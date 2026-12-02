"use client";

import React, { useState } from "react";
import { getPriorityBadgeClass, getPriorityLabel } from "@/lib/priority";
import type { SeatCell } from "@/types";

interface BookingFormProps {
  venueId: number;
  isFull: boolean;
  hasWaitlist?: boolean;
  selectedSeat: SeatCell | null;
  seatCodeInput: string;
  onSeatCodeInputChange: (val: string) => void;
  onClearSelection?: () => void;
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
  hasWaitlist = false,
  selectedSeat,
  seatCodeInput,
  onSeatCodeInputChange,
  onClearSelection,
  busy,
  onBook,
  onCancelBooking,
  onJoinWaitlist,
}: BookingFormProps) {
  const [customerId, setCustomerId] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [priority, setPriority] = useState(1);
  const [localError, setLocalError] = useState<string | null>(null);

  const selectedBooked = selectedSeat?.status === "booked";

  const handleBookSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);

    if (!customerId.trim() || !customerName.trim()) {
      setLocalError("Please enter both a Customer ID and Name.");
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
      setLocalError("Pick a green seat on the map or type a seat code (e.g. A1).");
      return;
    }

    await onBook({
      customer_id: customerId.trim(),
      customer_name: customerName.trim(),
      row:
        selectedSeat && seatCodeInput.trim().toUpperCase() === selectedSeat.seat_code
          ? selectedSeat.row
          : undefined,
      col:
        selectedSeat && seatCodeInput.trim().toUpperCase() === selectedSeat.seat_code
          ? selectedSeat.col
          : undefined,
      seat_code: seatCodeInput.trim().toUpperCase(),
      priority,
    });
    setCustomerId("");
    setCustomerName("");
  };

  if (selectedBooked && selectedSeat) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-slate-900">
            Seat {selectedSeat.seat_code} Details
          </h2>
          {onClearSelection && (
            <button
              type="button"
              onClick={onClearSelection}
              className="text-xs font-medium text-indigo-600 hover:text-indigo-800 cursor-pointer"
            >
              {isFull ? "Join waiting list instead" : "Book another seat"}
            </button>
          )}
        </div>

        <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wide text-rose-700">
                Currently Booked
              </div>
              <div className="mt-1 text-base font-semibold text-slate-900">
                {selectedSeat.customer_name}
              </div>
              <div className="mt-0.5 font-mono text-xs text-slate-600">
                {selectedSeat.customer_id} · Row {selectedSeat.display_row}, Seat{" "}
                {selectedSeat.display_col}
              </div>
            </div>
            <span
              className={`shrink-0 rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold ${getPriorityBadgeClass(
                selectedSeat.priority
              )}`}
            >
              {getPriorityLabel(selectedSeat.priority)}
            </span>
          </div>

          {selectedSeat.booking_id && (
            <button
              type="button"
              disabled={busy}
              onClick={() => onCancelBooking(selectedSeat.booking_id!)}
              className="mt-4 w-full rounded-lg bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-rose-700 disabled:opacity-50 cursor-pointer"
            >
              {busy ? "Canceling..." : `Cancel Seat ${selectedSeat.seat_code}`}
            </button>
          )}

          <p className="mt-2.5 text-[11px] text-slate-600">
            {hasWaitlist
              ? "Canceling will automatically give this seat to the first person in the waiting list."
              : "Canceling makes this seat available for anyone to book."}
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            {isFull
              ? "Join Waiting List"
              : seatCodeInput
              ? `Book Seat ${seatCodeInput}`
              : "Book a Seat"}
          </h2>
          <p className="text-xs text-slate-500">
            {isFull
              ? "Hall is full. Higher priority requests move toward the front."
              : "Enter person details and choose a priority level."}
          </p>
        </div>
        {isFull && (
          <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
            Hall Full
          </span>
        )}
      </div>

      <form onSubmit={handleBookSubmit} className="space-y-3">
        {!isFull && (
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Seat Code
            </label>
            <input
              type="text"
              value={seatCodeInput}
              onChange={(e) => onSeatCodeInputChange(e.target.value.toUpperCase())}
              placeholder="Click a green seat or type e.g. A1"
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:bg-white focus:outline-none"
            />
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Student / Customer ID
            </label>
            <input
              type="text"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              placeholder="e.g. CSC-25F-045"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Full Name
            </label>
            <input
              type="text"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              placeholder="e.g. Abdullah Qureshi"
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
          disabled={busy}
          className={`w-full rounded-lg px-4 py-2.5 text-sm font-semibold text-white transition disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer ${
            isFull
              ? "bg-amber-600 hover:bg-amber-700"
              : "bg-indigo-600 hover:bg-indigo-700"
          }`}
        >
          {busy
            ? "Saving..."
            : isFull
            ? "Join Waiting List (Hall Full)"
            : `Confirm Booking${seatCodeInput ? ` (${seatCodeInput})` : ""}`}
        </button>

        <p className="text-[11px] text-slate-500">
          One active seat per Customer ID in each hall. Higher priority appears first.
        </p>
      </form>
    </section>
  );
}
