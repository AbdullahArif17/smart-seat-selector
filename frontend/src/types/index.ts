export type VenueType = "cinema" | "university" | "event_hall" | "custom";

export interface Venue {
  id: number;
  name: string;
  venue_type: VenueType;
  total_rows: number;
  total_cols: number;
  description: string;
  total_seats?: number;
  booked_seats?: number;
  created_at?: string;
}

export interface SeatCell {
  seat_code: string;
  row: number;
  col: number;
  display_row: number;
  display_col: number;
  status: "available" | "booked";
  booking_id: number | null;
  customer_id: string | null;
  customer_name: string | null;
  priority: number | null;
  booked_at: string | null;
}

export interface MatrixSnapshot {
  venue_id: number;
  rows: number;
  cols: number;
  total_seats: number;
  booked_seats: number;
  available_seats: number;
  is_full: boolean;
  grid: SeatCell[][];
}

export interface BookingRecord {
  booking_id: number;
  venue_id: number;
  customer_id: string;
  customer_name: string;
  row: number;
  col: number;
  display_row: number;
  display_col: number;
  seat_code: string;
  status: string;
  priority: number;
  booked_at: string;
  cancelled_at: string | null;
}

export interface BusiestRowStep {
  K: number;
  row_label: string;
  "DATA[K]": number;
  MAX: number;
  LOC: number;
  note: string;
}

export interface BusiestRowInfo {
  MAX: number;
  LOC: number;
  row_label: string | null;
  row_counts: number[];
  steps: BusiestRowStep[];
}

export interface DSATrace {
  structure?: string;
  operation?: string;
  before?: string;
  pointer_changes?: string[];
  after?: string;
  finda_steps?: Array<Record<string, unknown>>;
  [key: string]: unknown;
}

export interface AvailableSeatStep {
  K: number;
  row: number;
  col: number;
  seat_code: string;
  status: string;
  match: boolean;
}

export interface AvailableSeatScanResult {
  found: boolean;
  LOC: number;
  seat: { seat_code: string; row: number; col: number } | null;
  comparisons: number;
  steps: AvailableSeatStep[];
}

export interface SLLNodeVisual {
  index: number;
  position: number;
  address: string;
  data: BookingRecord;
  next_address: string;
  next_label: string;
  is_head: boolean;
  is_tail: boolean;
}

export interface SLLVisual {
  head_address: string;
  size: number;
  chain: string;
  nodes: SLLNodeVisual[];
}

export interface SortedSLLVisual extends SLLVisual {
  sort_field: string;
  ordering: string;
}

export interface DLLNodeVisual {
  index: number;
  position: number;
  address: string;
  data: BookingRecord;
  prev_address: string;
  next_address: string;
  prev_label: string;
  next_label: string;
  is_head: boolean;
  is_tail: boolean;
  is_cursor: boolean;
}

export interface DLLVisual {
  head_address: string;
  tail_address: string;
  cursor_address: string;
  size: number;
  chain: string;
  nodes: DLLNodeVisual[];
  forward: BookingRecord[];
  backward: BookingRecord[];
}

export interface CLLSectionData {
  row_index: number;
  label: string;
  row_letter: string;
  capacity: number;
  booked: number;
  available?: number;
}

export interface CLLNodeVisual {
  index: number;
  position: number;
  address: string;
  data: CLLSectionData;
  next_address: string;
  next_label: string;
  is_head: boolean;
  is_tail: boolean;
  is_current: boolean;
  wraps_to_head: boolean;
}

export interface CLLVisual {
  head_address: string;
  tail_address: string;
  current_address: string;
  tail_next_equals_head: boolean;
  size: number;
  chain: string;
  nodes: CLLNodeVisual[];
}

export interface StackItemVisual {
  stack_index: number;
  is_top: boolean;
  address: string;
  next_address: string;
  action_id?: number;
  action_type: string;
  booking_id?: number;
  customer_id?: string;
  customer_name?: string;
  seat_code?: string;
  performed_at?: string;
}

export interface StackVisual {
  top_address: string;
  tos?: number;
  maxstk?: number;
  size: number;
  max_size: number;
  is_empty: boolean;
  is_full: boolean;
  chain: string;
  items: StackItemVisual[];
}

export interface WaitlistItemVisual {
  position: number;
  is_front: boolean;
  is_rear: boolean;
  address: string;
  next_address: string;
  waitlist_id: number;
  venue_id: number;
  customer_id: string;
  customer_name: string;
  priority: number;
  status: string;
  joined_at: string;
}

export interface WaitlistVisual {
  front_index: number;
  rear_index: number;
  count?: number;
  maxsize?: number;
  front_address: string;
  rear_address: string;
  size: number;
  max_size: number;
  is_empty: boolean;
  is_full: boolean;
  chain: string;
  items: WaitlistItemVisual[];
}

export type SortAlgorithm = "selection" | "insertion" | "bubble" | "merge" | "quick";

export type CollisionStrategy =
  | "separate_chaining"
  | "linear_probing"
  | "quadratic_probing"
  | "double_hashing";

export interface BSTNodeVisual {
  key: string;
  address: string;
  seat_code?: string;
  customer_name?: string;
  left: BSTNodeVisual | null;
  right: BSTNodeVisual | null;
}

export interface BSTVisual {
  key_field: string;
  size: number;
  height: number;
  root: BSTNodeVisual | null;
  preorder: string[];
  inorder: string[];
  postorder: string[];
  level_order: Array<{ key: string; seat_code?: string; level: number }>;
}

export interface BSTSearchResponse {
  found: boolean;
  comparisons: number;
  record: BookingRecord | null;
  steps: Array<{ step: number; node: string; address: string; action: string }>;
  bst: BSTVisual;
}

export interface HeapNodeVisual {
  index: number;
  parent_index: number | null;
  left_index: number | null;
  right_index: number | null;
  priority: number;
  seat_code?: string;
  customer_id?: string;
  customer_name?: string;
}

export interface HeapPriorityOrderItem {
  rank: number;
  priority: number;
  seat_code?: string;
  customer_id?: string;
  customer_name?: string;
}

export interface HeapVisual {
  type: string;
  size: number;
  root: HeapNodeVisual | null;
  nodes: HeapNodeVisual[];
  priority_order?: HeapPriorityOrderItem[];
}

export interface HashSlotChainEntry {
  key: string;
  numeric_key: number;
  seat_code?: string;
  customer_name?: string;
}

export interface HashSlotVisual {
  index: number;
  status: "empty" | "occupied" | "tombstone";
  chain?: HashSlotChainEntry[];
  entry?: {
    key: string;
    home_hash: number;
    seat_code?: string;
    customer_name?: string;
  } | null;
}

export interface HashTableVisual {
  formula: string;
  secondary_formula: string | null;
  strategy: CollisionStrategy;
  table_size: number;
  count: number;
  load_factor: number;
  collisions: number;
  slots: HashSlotVisual[];
}

export interface HashLookupResult {
  found: boolean;
  strategy: CollisionStrategy;
  numeric_key: number;
  home_hash: number;
  slot: number | null;
  probes: number;
  record: BookingRecord | null;
  steps: Array<Record<string, unknown>>;
}

export interface HashInspectResponse {
  hash_table: HashTableVisual;
  lookup: HashLookupResult | null;
}

export interface VenueBundle {
  venue: Venue;
  matrix: MatrixSnapshot;
  busiest_row: BusiestRowInfo;
  bookings: BookingRecord[];
  waitlist: WaitlistVisual;
  undo_stack: StackVisual;
  sll: SLLVisual;
  sorted_sll: SortedSLLVisual;
  dll: DLLVisual;
  cll: CLLVisual;
  bst: BSTVisual;
  priority_heap: HeapVisual;
  hash_table: HashTableVisual;
  last_traces: DSATrace[];
  storage_mode: string;
}

export interface SearchResponse {
  algorithm: string;
  field?: string;
  item?: string;
  skey?: string;
  ordering_rule?: string;
  pre_sorted?: boolean;
  found: boolean;
  LOC: number | string;
  index?: number;
  position?: number;
  record: BookingRecord | null;
  matches?: BookingRecord[];
  comparisons?: number;
  steps: Array<Record<string, unknown>>;
  note?: string;
}

export interface SortResponse {
  algorithm: string;
  field: string;
  order: "ascending" | "descending";
  original: Array<string | number>;
  sorted: BookingRecord[];
  passes: Array<{
    pass: number;
    detail: string;
    state: Array<string | number>;
    seat_codes: string[];
    early_exit?: boolean;
    swaps_in_pass?: number;
  }>;
  total_passes: number;
  total_comparisons: number;
  total_swaps: number;
}
