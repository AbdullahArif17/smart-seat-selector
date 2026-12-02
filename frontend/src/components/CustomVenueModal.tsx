"use client";

import React, { useState } from "react";
import type { VenueType } from "@/types";

interface CustomVenueModalProps {
  open: boolean;
  busy: boolean;
  onClose: () => void;
  onCreate: (payload: {
    name: string;
    venue_type: VenueType;
    total_rows: number;
    total_cols: number;
    description?: string;
  }) => Promise<void>;
}

export function CustomVenueModal({ open, busy, onClose, onCreate }: CustomVenueModalProps) {
  const [name, setName] = useState("");
  const [venueType, setVenueType] = useState<VenueType>("custom");
  const [rows, setRows] = useState(4);
  const [cols, setCols] = useState(6);
  const [description, setDescription] = useState("");
  const [err, setErr] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    if (!name.trim()) {
      setErr("Please enter a hall name.");
      return;
    }
    try {
      await onCreate({
        name: name.trim(),
        venue_type: venueType,
        total_rows: rows,
        total_cols: cols,
        description: description.trim(),
      });
      setName("");
      setDescription("");
      onClose();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not create hall.");
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Add New Hall</h3>
            <p className="text-xs text-slate-500">Set the hall name and seating size.</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-2 py-1 text-xs text-slate-500 hover:bg-slate-100 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
          <div>
            <label className="mb-1 block font-medium text-slate-700">Hall Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., SMIU Auditorium B"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-3 gap-2.5">
            <div>
              <label className="mb-1 block font-medium text-slate-700">Type</label>
              <select
                value={venueType}
                onChange={(e) => setVenueType(e.target.value as VenueType)}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs focus:border-indigo-500 focus:outline-none"
              >
                <option value="cinema">Cinema</option>
                <option value="university">Lecture Hall</option>
                <option value="event_hall">Event Hall</option>
                <option value="custom">Custom</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block font-medium text-slate-700">Rows (1–26)</label>
              <input
                type="number"
                min={1}
                max={26}
                value={rows}
                onChange={(e) => setRows(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 font-mono text-xs focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium text-slate-700">Seats / Row</label>
              <input
                type="number"
                min={1}
                max={30}
                value={cols}
                onChange={(e) => setCols(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 font-mono text-xs focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-medium text-slate-700">Notes (optional)</label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder={`${rows} rows × ${cols} seats (${rows * cols} total)`}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-indigo-500 focus:outline-none"
            />
          </div>

          {err && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-rose-700">
              {err}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-3.5 py-2 font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={busy}
              className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
            >
              {busy ? "Creating..." : `Create Hall (${rows * cols} seats)`}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
