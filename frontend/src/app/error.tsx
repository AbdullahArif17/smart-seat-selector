"use client";

import React from "react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F5F7FA] p-6">
      <div className="w-full max-w-md rounded-xl border border-rose-200 bg-white p-6 shadow-xs">
        <div className="mb-2 font-mono text-xs font-semibold uppercase tracking-wider text-rose-600">
          Application Error
        </div>
        <h2 className="text-lg font-bold text-slate-900">Something went wrong</h2>
        <p className="mt-2 text-xs text-slate-600">{error.message || "Unexpected runtime failure."}</p>
        <button
          type="button"
          onClick={reset}
          className="mt-4 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
        >
          Try Again
        </button>
      </div>
    </div>
  );
}
