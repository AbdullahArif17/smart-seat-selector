import Link from "next/link";

export default function NotFound() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F5F7FA] p-6">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 text-center shadow-xs">
        <div className="font-mono text-xs font-semibold text-indigo-600">404 · NOT FOUND</div>
        <h2 className="mt-1 text-lg font-bold text-slate-900">Venue or Page Not Found</h2>
        <p className="mt-2 text-xs text-slate-500">
          Return to the Smart Seat Selector dashboard to pick a venue preset or create a custom hall.
        </p>
        <Link
          href="/"
          className="mt-4 inline-block rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
        >
          Back to Seat Selector
        </Link>
      </div>
    </div>
  );
}
