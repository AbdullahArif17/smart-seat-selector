/** Shared helpers for priority labels, badges, and priority-first display ordering. */

export function getPriorityLabel(priority?: number | null): string {
  const level = priority ?? 1;
  if (level >= 3) return `P${level} · VIP`;
  if (level === 2) return "P2 · Priority";
  return `P${level} · Standard`;
}

export function getPriorityBadgeClass(priority?: number | null): string {
  const level = priority ?? 1;
  if (level >= 3) return "border border-purple-200 bg-purple-50 text-purple-800";
  if (level === 2) return "border border-amber-200 bg-amber-50 text-amber-800";
  return "border border-slate-200 bg-slate-100 text-slate-700";
}

export function sortRecordsByPriority<T extends { priority?: number | null }>(records: T[]): T[] {
  return [...records].sort((a, b) => (b.priority ?? 1) - (a.priority ?? 1));
}
