"use client";

import React, { useState } from "react";
import { getPriorityBadgeClass, getPriorityLabel } from "@/lib/priority";
import { UndoStackPanel } from "@/components/UndoStackPanel";
import { WaitlistPanel } from "@/components/WaitlistPanel";
import type {
  BSTNodeVisual,
  BSTSearchResponse,
  BSTVisual,
  BusiestRowInfo,
  CLLVisual,
  CollisionStrategy,
  DLLVisual,
  DSATrace,
  HashInspectResponse,
  HashTableVisual,
  HeapVisual,
  JosephusResponse,
  SearchResponse,
  SLLVisual,
  SortedSLLVisual,
  SortResponse,
  StackVisual,
  WaitlistVisual,
} from "@/types";

export type InspectorTab =
  | "traces"
  | "stack_queue"
  | "sll"
  | "dll"
  | "cll"
  | "bst"
  | "heap"
  | "hash"
  | "dryrun";

interface DSAInspectorTabsProps {
  traces: DSATrace[];
  sll: SLLVisual;
  sortedSll: SortedSLLVisual;
  dll: DLLVisual;
  cll: CLLVisual;
  bst: BSTVisual;
  priorityHeap: HeapVisual;
  hashTable: HashTableVisual;
  busiestRow: BusiestRowInfo;
  searchResult: SearchResponse | null;
  sortResult: SortResponse | null;
  undoStack?: StackVisual;
  waitlist?: WaitlistVisual;
  isFull?: boolean;
  busy?: boolean;
  onUndo?: () => Promise<void>;
  activeTab?: InspectorTab;
  onTabChange?: (tab: InspectorTab) => void;
  onMoveDllCursor: (direction: "next" | "prev" | "head" | "tail") => Promise<void>;
  onRotateCircular: (action: "rotate" | "reset") => Promise<void>;
  onRunJosephus: (n: number, m: number) => Promise<JosephusResponse | null>;
  onSearchBst: (key: string) => Promise<BSTSearchResponse | null>;
  onInspectHashTable: (
    strategy: CollisionStrategy,
    key?: string
  ) => Promise<HashInspectResponse | null>;
}

function renderBstTree(node: BSTNodeVisual | null, label = "ROOT", depth = 0): React.ReactNode {
  if (!node) return null;
  return (
    <div key={`${node.address}-${label}`} className={depth > 0 ? "ml-4 border-l border-slate-200 pl-3 mt-1.5" : "mt-1"}>
      <div className="inline-flex flex-wrap items-center gap-2 rounded-md border border-slate-300 bg-white px-2.5 py-1 font-mono text-[11px]">
        <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-bold text-indigo-800">
          {label}
        </span>
        <span className="font-semibold text-slate-900">{node.key}</span>
        {node.seat_code && (
          <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] text-emerald-700 border border-emerald-200">
            {node.seat_code}
          </span>
        )}
        <span className="text-[10px] text-slate-400">{node.address}</span>
      </div>
      {(node.left || node.right) && (
        <div>
          {renderBstTree(node.left, "L", depth + 1)}
          {renderBstTree(node.right, "R", depth + 1)}
        </div>
      )}
    </div>
  );
}

export function DSAInspectorTabs({
  traces,
  sll,
  sortedSll,
  dll,
  cll,
  bst,
  priorityHeap,
  hashTable,
  busiestRow,
  searchResult,
  sortResult,
  undoStack,
  waitlist,
  isFull = false,
  busy = false,
  onUndo,
  activeTab: controlledTab,
  onTabChange,
  onMoveDllCursor,
  onRotateCircular,
  onRunJosephus,
  onSearchBst,
  onInspectHashTable,
}: DSAInspectorTabsProps) {
  const [internalTab, setInternalTab] = useState<InspectorTab>("traces");
  const activeTab = controlledTab ?? internalTab;
  const setActiveTab = (tab: InspectorTab) => {
    setInternalTab(tab);
    onTabChange?.(tab);
  };
  const [josN, setJosN] = useState(10);
  const [josM, setJosM] = useState(3);
  const [josResult, setJosResult] = useState<JosephusResponse | null>(null);

  const [bstQuery, setBstQuery] = useState("");
  const [bstSearchRes, setBstSearchRes] = useState<BSTSearchResponse | null>(null);

  const [hashStrategy, setHashStrategy] = useState<CollisionStrategy>("separate_chaining");
  const [hashKey, setHashKey] = useState("");
  const [hashInspectRes, setHashInspectRes] = useState<HashInspectResponse | null>(null);

  const handleJosephus = async () => {
    const res = await onRunJosephus(josN, josM);
    if (res) setJosResult(res);
  };

  const handleBstSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bstQuery.trim()) return;
    const res = await onSearchBst(bstQuery.trim());
    if (res) setBstSearchRes(res);
  };

  const handleHashStrategyChange = async (nextStrat: CollisionStrategy) => {
    setHashStrategy(nextStrat);
    const res = await onInspectHashTable(nextStrat, hashKey.trim() || undefined);
    if (res) setHashInspectRes(res);
  };

  const handleHashLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await onInspectHashTable(hashStrategy, hashKey.trim() || undefined);
    if (res) setHashInspectRes(res);
  };

  const activeHashTable =
    hashInspectRes && hashInspectRes.hash_table.strategy === hashStrategy
      ? hashInspectRes.hash_table
      : hashTable;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            DSA Inspector
          </h2>
          <p className="text-xs text-slate-500">
            Pick a data structure below to see how bookings and pointer updates work behind the scenes.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {(
            [
              ["traces", "Pointer Traces"],
              ["stack_queue", "Stack & Queue"],
              ["sll", "Singly & Sorted LL"],
              ["dll", "Doubly LL"],
              ["cll", "Circular & Josephus"],
              ["bst", "BST"],
              ["heap", "Max-Heap (Priority)"],
              ["hash", "Hash Table"],
              ["dryrun", "Search & Sort Dry Run"],
            ] as Array<[InspectorTab, string]>
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setActiveTab(id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
                activeTab === id
                  ? "bg-slate-900 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* TAB: STACK & QUEUE (LIFO + PRIORITY QUEUE) */}
      {activeTab === "stack_queue" && undoStack && waitlist && onUndo && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <UndoStackPanel stack={undoStack} busy={busy} onUndo={onUndo} />
          <WaitlistPanel waitlist={waitlist} isFull={isFull} showTechnical />
        </div>
      )}

      {/* TAB 1: BEFORE / POINTER CHANGES / AFTER */}
      {activeTab === "traces" && (
        <div className="space-y-3">
          {traces.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-6 text-center text-xs text-slate-500">
              Perform any booking, cancellation, waitlist join, or undo to see live Before / Pointer Changes / After diagrams.
            </div>
          ) : (
            traces.map((t, idx) => (
              <div
                key={idx}
                className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs"
              >
                <div className="mb-2 flex items-center justify-between">
                  <span className="font-semibold text-slate-900">
                    {t.structure || "DSA Operation"}
                  </span>
                  <span className="rounded bg-indigo-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-800">
                    {t.operation || "step"}
                  </span>
                </div>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                  <div className="rounded border border-slate-200 bg-white p-2.5">
                    <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                      1. BEFORE
                    </div>
                    <div className="font-mono text-[11px] text-slate-700 break-all">
                      {t.before || "N/A"}
                    </div>
                  </div>
                  <div className="rounded border border-indigo-200 bg-indigo-50/60 p-2.5">
                    <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-indigo-700">
                      2. POINTER CHANGES
                    </div>
                    <ul className="list-disc space-y-1 pl-4 font-mono text-[11px] text-indigo-950">
                      {(t.pointer_changes || []).map((step, i) => (
                        <li key={i}>{step}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded border border-emerald-200 bg-emerald-50/50 p-2.5">
                    <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-emerald-700">
                      3. AFTER
                    </div>
                    <div className="font-mono text-[11px] text-emerald-950 break-all">
                      {t.after || "N/A"}
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 2: SINGLY LINKED LIST + FINDA ASCENDING */}
      {activeTab === "sll" && (
        <div className="space-y-5">
          <div>
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900">
                Chronological Booking History (Singly Linked List, insert at HEAD)
              </h3>
              <span className="font-mono text-xs text-slate-500">
                HEAD={sll.head_address} · SIZE={sll.size}
              </span>
            </div>
            {sll.nodes.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
                HEAD → NULL (Empty Singly Linked List)
              </div>
            ) : (
              <div className="overflow-x-auto pb-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-900 px-2 py-1 font-mono text-[11px] font-bold text-white">
                    HEAD
                  </span>
                  <span className="font-mono text-slate-400">→</span>
                  {sll.nodes.map((node) => (
                    <React.Fragment key={node.address}>
                      <div className="min-w-[140px] rounded-lg border border-slate-300 bg-white p-2.5 shadow-2xs">
                        <div className="flex justify-between font-mono text-[10px] text-slate-400">
                          <span>INFO/DATA</span>
                          <span>{node.address}</span>
                        </div>
                        <div className="mt-0.5 font-mono text-sm font-bold text-indigo-700">
                          {node.data.seat_code}
                        </div>
                        <div className="truncate text-xs text-slate-700">
                          {node.data.customer_name}
                        </div>
                        <div className="mt-1 border-t border-slate-100 pt-1 font-mono text-[10px] text-slate-500">
                          LINK/NEXT → {node.next_address}
                        </div>
                      </div>
                      <span className="font-mono text-slate-400">→</span>
                    </React.Fragment>
                  ))}
                  <span className="rounded border border-slate-300 bg-slate-100 px-2 py-1 font-mono text-[11px] font-semibold text-slate-600">
                    NULL
                  </span>
                </div>
              </div>
            )}
          </div>

          <div className="border-t border-slate-100 pt-4">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">
                  Sorted Booking Directory (<span className="font-mono text-emerald-700">FINDA</span> ascending)
                </h3>
                <p className="text-[11px] text-slate-500">
                  Lecture Note Rule: FINDA maintains ascending order (<span className="font-mono">A1 → A2 → A10</span>), kept strictly separate from Lecture 2&apos;s descending <span className="font-mono">SRCHSL</span> search rule.
                </p>
              </div>
              <span className="font-mono text-xs text-slate-500">
                HEAD={sortedSll.head_address} · SIZE={sortedSll.size}
              </span>
            </div>
            {sortedSll.nodes.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
                HEAD → NULL
              </div>
            ) : (
              <div className="overflow-x-auto pb-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-emerald-700 px-2 py-1 font-mono text-[11px] font-bold text-white">
                    HEAD
                  </span>
                  <span className="font-mono text-slate-400">→</span>
                  {sortedSll.nodes.map((node) => (
                    <React.Fragment key={node.address}>
                      <div className="min-w-[130px] rounded-lg border border-emerald-300 bg-emerald-50/50 p-2.5">
                        <div className="flex justify-between font-mono text-[10px] text-emerald-700">
                          <span>#{node.position}</span>
                          <span>{node.address}</span>
                        </div>
                        <div className="font-mono text-sm font-bold text-emerald-900">
                          {node.data.seat_code}
                        </div>
                        <div className="truncate text-xs text-slate-700">
                          {node.data.customer_id}
                        </div>
                      </div>
                      <span className="font-mono text-slate-400">→</span>
                    </React.Fragment>
                  ))}
                  <span className="rounded border border-slate-300 bg-slate-100 px-2 py-1 font-mono text-[11px] font-semibold text-slate-600">
                    NULL
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: DOUBLY LINKED LIST */}
      {activeTab === "dll" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Two-Way Seat Inspection Chain <span className="font-mono text-xs text-slate-500">[PREV | DATA | NEXT]</span>
              </h3>
              <p className="text-xs text-slate-500">
                Navigate forward (<span className="font-mono">CUR→NEXT</span>) and backward (<span className="font-mono">CUR→PREV</span>) modeled after Lab 6 Browser History.
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  ["head", "⏮ HEAD"],
                  ["prev", "← CUR→PREV"],
                  ["next", "CUR→NEXT →"],
                  ["tail", "TAIL ⏭"],
                ] as const
              ).map(([dir, label]) => (
                <button
                  key={dir}
                  type="button"
                  onClick={() => onMoveDllCursor(dir)}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1 font-mono text-[11px] font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {dll.nodes.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
              HEAD = NULL, TAIL = NULL (Empty Doubly Linked List)
            </div>
          ) : (
            <div className="overflow-x-auto pb-2">
              <div className="flex items-center gap-2">
                <span className="rounded border border-slate-300 bg-slate-100 px-2 py-1 font-mono text-[11px] text-slate-600">
                  NULL
                </span>
                <span className="font-mono text-slate-400">←</span>
                {dll.nodes.map((node, i) => (
                  <React.Fragment key={node.address}>
                    <div
                      className={`min-w-[165px] rounded-lg border p-2.5 text-xs ${
                        node.is_cursor
                          ? "border-indigo-500 bg-indigo-50 ring-2 ring-indigo-200"
                          : "border-slate-300 bg-white"
                      }`}
                    >
                      <div className="mb-1 flex items-center justify-between font-mono text-[10px]">
                        <span className="font-bold text-indigo-700">
                          {node.is_cursor ? "CUR" : node.is_head ? "HEAD" : node.is_tail ? "TAIL" : `#${node.position}`}
                        </span>
                        <span className="text-slate-400">{node.address}</span>
                      </div>
                      <div className="font-mono text-sm font-bold text-slate-900">
                        {node.data.seat_code}
                      </div>
                      <div className="truncate text-slate-700">{node.data.customer_name}</div>
                      <div className="mt-1.5 flex justify-between border-t border-slate-100 pt-1 font-mono text-[10px] text-slate-500">
                        <span>P:{node.prev_address}</span>
                        <span>N:{node.next_address}</span>
                      </div>
                    </div>
                    {i < dll.nodes.length - 1 && (
                      <span className="font-mono text-sm font-bold text-slate-400">⇄</span>
                    )}
                  </React.Fragment>
                ))}
                <span className="font-mono text-slate-400">→</span>
                <span className="rounded border border-slate-300 bg-slate-100 px-2 py-1 font-mono text-[11px] text-slate-600">
                  NULL
                </span>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 text-xs">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <div className="mb-1 font-semibold text-slate-700">Forward Traversal (HEAD → TAIL)</div>
              <div className="font-mono text-[11px] text-slate-600">
                {dll.forward.length ? dll.forward.map((x) => x.seat_code).join(" → ") : "EMPTY"}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <div className="mb-1 font-semibold text-slate-700">Backward Traversal (TAIL → HEAD)</div>
              <div className="font-mono text-[11px] text-slate-600">
                {dll.backward.length ? dll.backward.map((x) => x.seat_code).join(" → ") : "EMPTY"}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: CIRCULAR LINKED LIST + JOSEPHUS */}
      {activeTab === "cll" && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Circular Venue Row Ring{" "}
                <span className="font-mono text-xs text-indigo-700">
                  (TAIL→NEXT == HEAD: {cll.tail_next_equals_head ? "TRUE" : "FALSE"})
                </span>
              </h3>
              <p className="text-xs text-slate-500">
                Lecture 3 invariant: last node points back to <span className="font-mono">HEAD</span> instead of <span className="font-mono">NULL</span>.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => onRotateCircular("reset")}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
              >
                Reset to HEAD
              </button>
              <button
                type="button"
                onClick={() => onRotateCircular("rotate")}
                className="rounded-md bg-indigo-600 px-3 py-1 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
              >
                Rotate Next (PTR = PTR→NEXT)
              </button>
            </div>
          </div>

          <div className="overflow-x-auto pb-2">
            <div className="flex items-center gap-2">
              {cll.nodes.map((node, idx) => (
                <React.Fragment key={node.address}>
                  <div
                    className={`min-w-[125px] rounded-lg border p-2.5 text-xs ${
                      node.is_current
                        ? "border-indigo-500 bg-indigo-50 ring-2 ring-indigo-200"
                        : "border-slate-300 bg-white"
                    }`}
                  >
                    <div className="flex justify-between font-mono text-[10px]">
                      <span className="font-bold text-indigo-700">
                        {node.is_current ? "CUR" : node.is_head ? "HEAD" : node.is_tail ? "TAIL" : `#${node.position}`}
                      </span>
                      <span className="text-slate-400">{node.address}</span>
                    </div>
                    <div className="mt-0.5 font-semibold text-slate-900">{node.data.label}</div>
                    <div className="font-mono text-[11px] text-slate-600">
                      {node.data.booked}/{node.data.capacity} booked
                    </div>
                    <div className="mt-1 font-mono text-[10px] text-slate-400">
                      NEXT → {node.next_label}
                    </div>
                  </div>
                  {idx < cll.nodes.length - 1 && (
                    <span className="font-mono text-slate-400">→</span>
                  )}
                </React.Fragment>
              ))}
              {cll.nodes.length > 0 && (
                <span className="rounded border border-indigo-200 bg-indigo-50 px-2 py-1 font-mono text-[11px] font-semibold text-indigo-700">
                  ↻ wraps to HEAD ({cll.head_address})
                </span>
              )}
            </div>
          </div>

          {/* Josephus Problem Simulator (Lecture 3 pp. 11-21) */}
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h4 className="text-sm font-semibold text-slate-900">
                  Lecture 3 Josephus Elimination Simulator
                </h4>
                <p className="text-xs text-slate-500">
                  Skip <span className="font-mono">M</span> surviving seats/entries around the circle and remove the <span className="font-mono">(M+1)</span>-th (Lecture default: N=10, M=3 → Survivor 5).
                </p>
              </div>
              <div className="flex items-end gap-2">
                <div>
                  <label className="block text-[10px] font-semibold text-slate-600">N (Count)</label>
                  <input
                    type="number"
                    min={2}
                    max={30}
                    value={josN}
                    onChange={(e) => setJosN(Number(e.target.value))}
                    className="w-16 rounded border border-slate-300 bg-white px-2 py-1 font-mono text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[10px] font-semibold text-slate-600">M (Skip)</label>
                  <input
                    type="number"
                    min={0}
                    max={15}
                    value={josM}
                    onChange={(e) => setJosM(Number(e.target.value))}
                    className="w-16 rounded border border-slate-300 bg-white px-2 py-1 font-mono text-xs"
                  />
                </div>
                <button
                  type="button"
                  onClick={handleJosephus}
                  className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
                >
                  Run Josephus Dry Run
                </button>
              </div>
            </div>

            {josResult && (
              <div className="mt-3 space-y-2 text-xs">
                <div className="flex flex-wrap gap-3 font-mono">
                  <span className="rounded bg-rose-100 px-2 py-1 text-rose-800">
                    Elimination: [{josResult.elimination_order.join(", ")}]
                  </span>
                  <span className="rounded bg-emerald-100 px-2 py-1 font-bold text-emerald-800">
                    Survivor: #{josResult.survivor}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: BST & TRAVERSALS (LECTURES 5-6) */}
      {activeTab === "bst" && (
        <div className="space-y-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Binary Search Tree Index{" "}
                <span className="font-mono text-xs text-indigo-700">
                  (key={bst.key_field}, size={bst.size}, height={bst.height})
                </span>
              </h3>
              <p className="text-xs text-slate-500">
                Lectures 5 &amp; 6: O(h) duplicate detection, Preorder/Inorder/Postorder/Level-Order traversals, and Leaf / 1-Child / 2-Child deletion.
              </p>
            </div>

            <form onSubmit={handleBstSearch} className="flex items-center gap-2">
              <input
                type="text"
                value={bstQuery}
                onChange={(e) => setBstQuery(e.target.value)}
                placeholder="Customer ID (e.g., CSC-25F-045)"
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-800"
              />
              <button
                type="submit"
                className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
              >
                Trace BST Search
              </button>
            </form>
          </div>

          {bstSearchRes && (
            <div className="rounded-lg border border-indigo-200 bg-indigo-50/70 p-3">
              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                <span className={bstSearchRes.found ? "font-bold text-emerald-700" : "font-bold text-rose-700"}>
                  {bstSearchRes.found
                    ? `FOUND ${bstSearchRes.record?.customer_name} (${bstSearchRes.record?.seat_code})`
                    : "NOT FOUND IN BST"}
                </span>
                <span className="text-slate-600">
                  {bstSearchRes.comparisons} comparison(s)
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5 font-mono text-[11px]">
                {bstSearchRes.steps.map((s) => (
                  <span
                    key={s.step}
                    className="rounded border border-indigo-200 bg-white px-2 py-0.5 text-slate-700"
                  >
                    #{s.step} [{s.node}]: {s.action}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                BST Structure (L &lt; Node &lt; R)
              </div>
              {bst.root ? (
                <div className="overflow-x-auto pb-1">{renderBstTree(bst.root)}</div>
              ) : (
                <div className="text-slate-400">BST is empty (ROOT = NULL).</div>
              )}
            </div>

            <div className="space-y-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3.5 font-mono text-[11px]">
              <div>
                <div className="text-[10px] font-bold uppercase text-indigo-700">Inorder (L, N, R - Sorted)</div>
                <div className="mt-0.5 text-slate-800 break-words">
                  [{bst.inorder.join(", ") || "EMPTY"}]
                </div>
              </div>
              <div>
                <div className="text-[10px] font-bold uppercase text-slate-600">Preorder (N, L, R)</div>
                <div className="mt-0.5 text-slate-700 break-words">
                  [{bst.preorder.join(", ") || "EMPTY"}]
                </div>
              </div>
              <div>
                <div className="text-[10px] font-bold uppercase text-slate-600">Postorder (L, R, N)</div>
                <div className="mt-0.5 text-slate-700 break-words">
                  [{bst.postorder.join(", ") || "EMPTY"}]
                </div>
              </div>
              <div>
                <div className="text-[10px] font-bold uppercase text-emerald-700">Level-Order (BFS Queue)</div>
                <div className="mt-0.5 flex flex-wrap gap-1.5">
                  {bst.level_order.length === 0 ? (
                    <span className="text-slate-500">[EMPTY]</span>
                  ) : (
                    bst.level_order.map((lvl, idx) => (
                      <span
                        key={`${lvl.key}-${idx}`}
                        className="rounded border border-slate-200 bg-white px-1.5 py-0.5 text-slate-700"
                      >
                        L{lvl.level}: {lvl.key}
                      </span>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 6: PRIORITY MAX-HEAP (LECTURE 4 & 8) */}
      {activeTab === "heap" && (
        <div className="space-y-4 text-xs">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              {priorityHeap.type}{" "}
              <span className="font-mono text-xs text-indigo-700">(N={priorityHeap.size})</span>
            </h3>
            <p className="text-xs text-slate-500">
              Lecture 4 Priority Queue + Lecture 8 Binary Heap: 1-based array where{" "}
              <span className="font-mono">Parent(i)=i/2</span>,{" "}
              <span className="font-mono">Left(i)=2i</span>,{" "}
              <span className="font-mono">Right(i)=2i+1</span> (P3 VIP ≥ P2 Priority ≥ P1 Standard).
            </p>
          </div>

          {priorityHeap.nodes.length === 0 ? (
            <div className="rounded border border-dashed border-slate-200 bg-slate-50 p-5 text-center text-slate-500">
              Heap array A[1..0] is empty. Book seats with Priority 1–3 to inspect PercolateUp / BuildHeap.
            </div>
          ) : (
            <div className="space-y-4">
              {priorityHeap.priority_order && priorityHeap.priority_order.length > 0 && (
                <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-3">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <div className="text-xs font-semibold text-slate-900">
                      Priority Extraction Order (<span className="font-mono text-indigo-700">deleteMax</span> sequence)
                    </div>
                    <div className="text-[11px] text-slate-500">
                      Highest priority served first (P3 VIP → P2 Priority → P1 Standard)
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {priorityHeap.priority_order.map((entry) => (
                      <div
                        key={`${entry.rank}-${entry.customer_id}`}
                        className="flex items-center justify-between gap-2 rounded-md border border-slate-200 bg-white px-2.5 py-2"
                      >
                        <div className="min-w-0">
                          <div className="font-semibold text-slate-900 truncate">
                            #{entry.rank} · {entry.customer_name}
                          </div>
                          <div className="font-mono text-[10px] text-slate-500">
                            {entry.seat_code} · {entry.customer_id}
                          </div>
                        </div>
                        <span
                          className={`shrink-0 rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold ${getPriorityBadgeClass(
                            entry.priority
                          )}`}
                        >
                          {getPriorityLabel(entry.priority)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <div className="mb-1.5 text-[11px] font-medium text-slate-600">
                  1-Based Complete Binary Heap Array A[1..{priorityHeap.size}] (parent priority ≥ child priority)
                </div>
                <div className="overflow-x-auto rounded-lg border border-slate-200">
                  <table className="w-full border-collapse text-left font-mono text-[11px]">
                    <thead className="bg-slate-100 text-slate-700">
                      <tr>
                        <th className="px-3 py-2">A[i]</th>
                        <th className="px-3 py-2">Priority</th>
                        <th className="px-3 py-2">Seat</th>
                        <th className="px-3 py-2">Customer</th>
                        <th className="px-3 py-2">Parent (i/2)</th>
                        <th className="px-3 py-2">Left (2i)</th>
                        <th className="px-3 py-2">Right (2i+1)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {priorityHeap.nodes.map((node) => (
                        <tr key={node.index} className={node.index === 1 ? "bg-indigo-50/70 font-semibold" : ""}>
                          <td className="px-3 py-1.5 text-indigo-700">
                            A[{node.index}]{node.index === 1 ? " (ROOT)" : ""}
                          </td>
                          <td className="px-3 py-1.5">
                            <span
                              className={`inline-block rounded px-1.5 py-0.5 text-[10px] font-semibold ${getPriorityBadgeClass(
                                node.priority
                              )}`}
                            >
                              {getPriorityLabel(node.priority)}
                            </span>
                          </td>
                          <td className="px-3 py-1.5">{node.seat_code}</td>
                          <td className="px-3 py-1.5 text-slate-700">
                            {node.customer_name} ({node.customer_id})
                          </td>
                          <td className="px-3 py-1.5 text-slate-500">
                            {node.parent_index ? `A[${node.parent_index}]` : "—"}
                          </td>
                          <td className="px-3 py-1.5 text-slate-500">
                            {node.left_index ? `A[${node.left_index}]` : "NULL"}
                          </td>
                          <td className="px-3 py-1.5 text-slate-500">
                            {node.right_index ? `A[${node.right_index}]` : "NULL"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 7: HASH TABLE & COLLISION RESOLUTION (LECTURES 10-11) */}
      {activeTab === "hash" && (
        <div className="space-y-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                O(1) Hash Index{" "}
                <span className="font-mono text-xs text-indigo-700">
                  ({activeHashTable.formula}
                  {activeHashTable.secondary_formula ? `, ${activeHashTable.secondary_formula}` : ""})
                </span>
              </h3>
              <p className="text-xs text-slate-500">
                Lectures 10 &amp; 11: Base-37 alphanumeric encoding, Load Factor{" "}
                <span className="font-mono">λ = {activeHashTable.load_factor}</span>, Collisions:{" "}
                <span className="font-mono">{activeHashTable.collisions}</span>.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                value={hashStrategy}
                onChange={(e) => handleHashStrategyChange(e.target.value as CollisionStrategy)}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800"
              >
                <option value="separate_chaining">Separate Chaining (Open Hashing)</option>
                <option value="linear_probing">Linear Probing + Tombstones</option>
                <option value="quadratic_probing">Quadratic Probing (h + i²)</option>
                <option value="double_hashing">Double Hashing (h + i·h&apos;)</option>
              </select>

              <form onSubmit={handleHashLookup} className="flex items-center gap-1.5">
                <input
                  type="text"
                  value={hashKey}
                  onChange={(e) => setHashKey(e.target.value)}
                  placeholder="Lookup Customer ID..."
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-800"
                />
                <button
                  type="submit"
                  className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
                >
                  Hash Lookup
                </button>
              </form>
            </div>
          </div>

          {hashInspectRes?.lookup && (
            <div className="rounded-lg border border-indigo-200 bg-indigo-50/70 p-3 font-mono text-[11px]">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className={hashInspectRes.lookup.found ? "font-bold text-emerald-700" : "font-bold text-rose-700"}>
                  {hashInspectRes.lookup.found
                    ? `HIT at Bucket[${hashInspectRes.lookup.slot}] -> Seat ${hashInspectRes.lookup.record?.seat_code}`
                    : "MISS (Not in Hash Table)"}
                </span>
                <span className="text-slate-600">
                  k={hashInspectRes.lookup.numeric_key} · home h(k)={hashInspectRes.lookup.home_hash} · probes={hashInspectRes.lookup.probes}
                </span>
              </div>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {hashInspectRes.lookup.steps.map((st, idx) => (
                  <span key={idx} className="rounded border border-indigo-200 bg-white px-2 py-0.5 text-slate-700">
                    Probe #{String(st.step)}: slot={String(st.slot ?? st.bucket)} ({String(st.checked_key ?? st.status)})
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {activeHashTable.slots.map((slot) => (
              <div
                key={slot.index}
                className={`rounded-lg border p-2.5 font-mono text-[11px] ${
                  slot.status === "occupied"
                    ? "border-indigo-300 bg-indigo-50/50"
                    : slot.status === "tombstone"
                    ? "border-amber-300 bg-amber-50"
                    : "border-slate-200 bg-slate-50 text-slate-400"
                }`}
              >
                <div className="flex items-center justify-between text-[10px]">
                  <span className="font-bold text-slate-700">Bucket[{slot.index}]</span>
                  <span className="uppercase">{slot.status}</span>
                </div>
                {slot.chain ? (
                  slot.chain.length === 0 ? (
                    <div className="mt-1 text-slate-400">NULL</div>
                  ) : (
                    <div className="mt-1 space-y-1">
                      {slot.chain.map((entry, idx) => (
                        <div key={`${entry.key}-${idx}`} className="rounded bg-white px-2 py-1 text-slate-800 border border-slate-200">
                          {entry.key} · {entry.seat_code} ({entry.customer_name})
                        </div>
                      ))}
                    </div>
                  )
                ) : slot.entry ? (
                  <div className="mt-1 rounded bg-white px-2 py-1 text-slate-800 border border-slate-200">
                    {slot.entry.key} (home={slot.entry.home_hash}) · {slot.entry.seat_code}
                  </div>
                ) : (
                  <div className="mt-1 text-slate-400">
                    {slot.status === "tombstone" ? "TOMBSTONE" : "EMPTY"}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 8: SEARCH & SORT & MAX/LOC DRY RUN */}
      {activeTab === "dryrun" && (
        <div className="space-y-5 text-xs">
          {/* Search Trace */}
          <div>
            <h3 className="mb-2 text-sm font-semibold text-slate-900">
              Search Algorithm Dry Run
            </h3>
            {!searchResult ? (
              <div className="rounded border border-dashed border-slate-200 bg-slate-50 p-4 text-slate-500">
                Run a Linear Search, Binary Search, or SRCHSL query in the Booking Records section above to inspect its step-by-step dry run.
              </div>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-slate-200">
                <table className="w-full border-collapse text-left font-mono text-[11px]">
                  <thead className="bg-slate-100 text-slate-700">
                    <tr>
                      {Object.keys(searchResult.steps[0] || { Info: "No steps" }).map((col) => (
                        <th key={col} className="border-b border-slate-200 px-3 py-2">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {searchResult.steps.map((step, i) => (
                      <tr key={i}>
                        {Object.values(step).map((val, j) => (
                          <td key={j} className="px-3 py-1.5 text-slate-700">
                            {typeof val === "boolean" ? (val ? "TRUE" : "FALSE") : String(val)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Sort Trace */}
          <div>
            <h3 className="mb-2 text-sm font-semibold text-slate-900">
              Sorting Pass Trace (Lecture 9{sortResult ? `: ${sortResult.algorithm}` : ""})
            </h3>
            {!sortResult ? (
              <div className="rounded border border-dashed border-slate-200 bg-slate-50 p-4 text-slate-500">
                Click &quot;Sort Records&quot; above to view Pass 1..N snapshots.
              </div>
            ) : (
              <div className="space-y-1.5">
                <div className="font-mono text-[11px] text-slate-500">
                  Original: [{sortResult.original.join(", ")}]
                </div>
                {sortResult.passes.map((p) => (
                  <div
                    key={p.pass}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-[11px]"
                  >
                    <span className="font-semibold text-indigo-700">Pass {p.pass}:</span>
                    <span className="text-slate-800">[{p.state.join(", ")}]</span>
                    <span className="text-slate-500">{p.detail}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Matrix Busiest Row (MAX, LOC, K) */}
          <div>
            <h3 className="mb-2 text-sm font-semibold text-slate-900">
              2-D Matrix Row Occupancy Scan (Lecture MAX / LOC / K)
            </h3>
            <div className="overflow-x-auto rounded-lg border border-slate-200">
              <table className="w-full border-collapse text-left font-mono text-[11px]">
                <thead className="bg-slate-100 text-slate-700">
                  <tr>
                    <th className="px-3 py-1.5">K (1-based)</th>
                    <th className="px-3 py-1.5">Row</th>
                    <th className="px-3 py-1.5">DATA[K] (Booked)</th>
                    <th className="px-3 py-1.5">MAX</th>
                    <th className="px-3 py-1.5">LOC</th>
                    <th className="px-3 py-1.5">Trace Note</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {busiestRow.steps.map((s) => (
                    <tr key={s.K}>
                      <td className="px-3 py-1.5">{s.K}</td>
                      <td className="px-3 py-1.5 font-semibold">Row {s.row_label}</td>
                      <td className="px-3 py-1.5">{s["DATA[K]"]}</td>
                      <td className="px-3 py-1.5 text-indigo-700 font-semibold">{s.MAX}</td>
                      <td className="px-3 py-1.5 text-emerald-700 font-semibold">{s.LOC}</td>
                      <td className="px-3 py-1.5 text-slate-500">{s.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
