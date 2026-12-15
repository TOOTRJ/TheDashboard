/** Bounded JWT-owner reads of committed paper originals in the Dashboard project. */
import { displayDrawdownPct, displayUSD, taggedFloat64 } from './durable-read-model';

export const PAPER_ARCHIVE_ORIGIN = 'https://fxpxsciltakyypunglzr.supabase.co';
export const PAPER_ARCHIVE_PAGE_BYTES = 262144;
export const PAPER_ARCHIVE_PAGE_ROWS = 25;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const HASH = /^[0-9a-f]{64}$/;
const SEQUENCE = /^(0|[1-9]\d{0,18})$/;
const INTEGER = /^(0|-?[1-9]\d{0,77})$/;
const KINDS = new Set(['bootstrap', 'protective', 'decision', 'control', 'epoch_rollover']);
type ObjectRow = Record<string, unknown>;
function refuse(): never { throw Error('Saved paper history is unavailable or returned incompatible data.'); }
function object(value: unknown): ObjectRow {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return refuse();
  return value as ObjectRow;
}
function text(value: unknown, maximum = 256): string {
  if (typeof value !== 'string' || !value.length || value.length > maximum) return refuse();
  return value;
}
function uuid(value: unknown): string { const result = text(value, 36); return UUID.test(result) ? result : refuse(); }
function hash(value: unknown): string { const result = text(value, 64); return HASH.test(result) ? result : refuse(); }
function bool(value: unknown): boolean { return typeof value === 'boolean' ? value : refuse(); }
function list(value: unknown, maximum: number): unknown[] {
  if (!Array.isArray(value) || value.length > maximum) return refuse();
  return value;
}
function sequence(value: unknown): string {
  if (typeof value !== 'string' || !SEQUENCE.test(value) || BigInt(value) > BigInt('9223372036854775807')) return refuse();
  return value;
}
function nullableHash(value: unknown): string | null { return value === null ? null : hash(value); }
function money(value: unknown): string {
  if (typeof value !== 'string' || !/^(0|[1-9]\d{0,12})(\.\d{1,36})?$/.test(value)) return refuse();
  displayUSD(value); return value;
}
function unique(values: string[]): string[] {
  if (new Set(values).size !== values.length) return refuse();
  return values;
}
function taggedInteger(value: unknown): string {
  const row = object(value), result = row.$integer;
  if (Object.keys(row).length !== 1 || typeof result !== 'string' || !INTEGER.test(result)
    || BigInt(result) < BigInt(0) || BigInt(result) >= BigInt(2) ** BigInt(256)) return refuse();
  return result;
}
function float(value: unknown): number {
  const hex = text(value, 100);
  if (!/^-?(?:0x0\.0p\+0|0x0\.[0-9a-f]{13}p-1022|0x1\.[0-9a-f]{13}p(?:\+0|[+-][1-9]\d{0,3}))$/.test(hex)
    || /^-?0x0\.0000000000000p-1022$/.test(hex)) return refuse();
  return taggedFloat64({ float64: hex });
}
/** Validate tags without coercing original integers or exact monetary strings. */
function numericTree(value: unknown, depth = 0, budget = { nodes: 0 }): void {
  if (depth > 64 || ++budget.nodes > 20000) return refuse();
  if (value === null || typeof value === 'boolean') return;
  if (typeof value === 'string') { if (new TextEncoder().encode(value).length > 16384) return refuse(); return; }
  if (typeof value === 'number') return refuse();
  if (Array.isArray(value)) {
    for (const item of list(value, 4096)) numericTree(item, depth + 1, budget);
    return;
  }
  const row = object(value), keys = Object.keys(row);
  if (keys.length > 4096) return refuse();
  if ('$integer' in row) {
    const n = row.$integer;
    if (keys.length !== 1 || typeof n !== 'string' || !INTEGER.test(n)
      || BigInt(n) <= -(BigInt(2) ** BigInt(256)) || BigInt(n) >= BigInt(2) ** BigInt(256)) return refuse();
  } else if ('$float64' in row) {
    if (keys.length !== 1) return refuse();
    float(row.$float64);
  } else {
    for (const key of keys) {
      if (++budget.nodes > 20000 || new TextEncoder().encode(key).length > 16384) return refuse();
      numericTree(row[key], depth + 1, budget);
    }
  }
}
function common(value: unknown, owner: string): ObjectRow {
  const row = object(value);
  if (row.version !== 1 || row.format !== 'dashboard-paper-owner-archive-v1' || row.owner_id !== uuid(owner)) return refuse();
  return row;
}

export type ArchiveClosing = { phase: string; reason: string | null; request: string | null };
function closing(value: unknown): ArchiveClosing {
  const row = object(value), phase = text(row.phase, 16);
  if (!['open', 'closing', 'prepared', 'applied'].includes(phase)) return refuse();
  const reason = row.reason === null ? null : text(row.reason, 64), request = row.request_id === null ? null : uuid(row.request_id);
  if ((phase === 'open') !== (reason === null && request === null)
    || (phase !== 'open' && (reason === null || request === null))
    || (reason !== null && !['owner_stop', 'capacity', 'credential_deadline', 'history_gap', 'recovery', 'risk_halt'].includes(reason))) return refuse();
  return { phase, reason, request };
}
export type ArchiveCutoff = { sequence: string; sha256: string | null };
function cutoff(seq: unknown, digest: unknown): ArchiveCutoff {
  const result = { sequence: sequence(seq), sha256: nullableHash(digest) };
  if ((result.sequence === '0') !== (result.sha256 === null)) return refuse();
  return result;
}
export type ArchiveRun = { run: string; cutoff: ArchiveCutoff; closing: ArchiveClosing };
export type ArchiveDirectory = { through: string | null; next: string | null; hasMore: boolean; runs: ArchiveRun[] };
export function parsePaperV6Directory(value: unknown, owner: string, after: string | null, through: string | null): ArchiveDirectory {
  const row = common(value, owner), end = row.through_run_id === null ? null : uuid(row.through_run_id);
  if (through !== null && end !== uuid(through)) return refuse();
  if (after !== null && (end === null || uuid(after) > end)) return refuse();
  const runs = list(row.records, PAPER_ARCHIVE_PAGE_ROWS).map(raw => {
    const item = object(raw), run = uuid(item.run_id);
    if (item.protocol !== 18 || end === null || run > end || (after !== null && run <= after)) return refuse();
    return { run, cutoff: cutoff(item.sequence, item.head_sha256), closing: closing(item.closing) };
  });
  unique(runs.map(item => item.run));
  if (runs.some((item, index) => index > 0 && item.run <= runs[index - 1].run)) return refuse();
  const next = row.next_run_id === null ? null : uuid(row.next_run_id), hasMore = bool(row.has_more);
  if (next !== (runs.at(-1)?.run ?? null) || (hasMore && (runs.length === 0 || next === end))) return refuse();
  if (end === null && (runs.length || hasMore)) return refuse();
  return { through: end, next, hasMore, runs };
}
function boundary(value: unknown, owner: string, run: string, pin?: ArchiveCutoff) {
  const row = common(value, owner);
  if (row.protocol !== 18 || row.run_id !== uuid(run)) return refuse();
  const point = cutoff(row.through_sequence, row.through_sha256);
  if (pin && (point.sequence !== pin.sequence || point.sha256 !== pin.sha256)) return refuse();
  return { row, cutoff: point, isCurrent: bool(row.is_current_head), closing: closing(row.closing) };
}
export type ArchiveProvenance = { sequence: string; command: string; entrySha: string; candidateSha: string;
  previousSha: string | null; acceptedAtUs: string; kind: string };
function provenance(value: unknown): ArchiveProvenance {
  const row = object(value), seq = sequence(row.sequence), kind = text(row.kind, 32);
  if (seq === '0' || !KINDS.has(kind)) return refuse();
  const previousSha = nullableHash(row.previous_sha256);
  if ((seq === '1') !== (previousSha === null)) return refuse();
  return { sequence: seq, command: uuid(row.command_id), entrySha: hash(row.entry_sha256), candidateSha: hash(row.candidate_sha256),
    previousSha, acceptedAtUs: sequence(row.accepted_at_us), kind };
}
export type ArchiveMember = { id: string; name: string; generation: string; fast: number; slow: number;
  parents: string[]; closedTrades: string; drawdown: string };
function member(value: unknown): ArchiveMember {
  const row = object(value), genome = object(row.genome), fast = float(genome.ema_fast), slow = float(genome.ema_slow);
  if (!Number.isInteger(fast) || !Number.isInteger(slow) || fast < 1 || fast >= slow || slow > 10000) return refuse();
  const id = uuid(row.id), parents = unique(list(genome.parent_ids, 5).map(uuid));
  if (parents.includes(id)) return refuse();
  return { id, name: text(row.name), generation: taggedInteger(genome.generation), fast, slow, parents,
    closedTrades: taggedInteger(row.num_trades), drawdown: displayDrawdownPct(row.max_drawdown, 4) };
}
export type ArchivePosition = { id: string; account: string; asset: string; closed: boolean;
  quantity: string; entryPrice: string; entryFee: string; entryDebit: string;
  exitPrice: string | null; exitFee: string | null; exitCredit: string | null };
function position(value: unknown): ArchivePosition {
  const row = object(value), entry = object(row.entry), closed = bool(row.closed);
  const exit = row.exit === null ? null : object(row.exit);
  if (closed !== (exit !== null)) return refuse();
  return { id: uuid(row.id), account: uuid(row.account_id), asset: text(row.asset, 32), closed,
    quantity: money(entry.quantity), entryPrice: money(entry.fill_price), entryFee: money(entry.fee), entryDebit: money(entry.cash_debit),
    exitPrice: exit === null ? null : money(exit.fill_price), exitFee: exit === null ? null : money(exit.fee),
    exitCredit: exit === null ? null : money(exit.cash_credit) };
}
export type ArchiveProjection = { status: string; reserve: string; generation: string; epoch: string;
  accounts: { id: string; cash: string; initialCash: string; retired: boolean }[];
  members: ArchiveMember[]; positions: ArchivePosition[]; referencePrice: string | null };
function projection(value: unknown): ArchiveProjection {
  numericTree(value);
  const row = object(value), members = list(row.members, 8).map(member);
  const accounts = list(row.accounts, 8).map(raw => { const account = object(raw); return {
    id: uuid(account.id), cash: money(account.cash), initialCash: money(account.initial_cash), retired: bool(account.retired) }; });
  unique(members.map(item => item.id)); unique(accounts.map(item => item.id));
  if (members.length !== 8 || accounts.length !== members.length || accounts.some(item => !members.some(m => m.id === item.id))) return refuse();
  const positions = list(row.positions, 8).map(position);
  unique(positions.map(item => item.id)); unique(positions.map(item => item.account));
  if (positions.some(item => item.closed || !accounts.some(account => account.id === item.account))) return refuse();
  return { status: text(row.status, 32), reserve: money(row.reserve), generation: taggedInteger(row.generation), epoch: taggedInteger(row.search_epoch),
    accounts, members, positions, referencePrice: row.last_quote === null ? null : money(object(row.last_quote).price_decimal) };
}
export type ArchiveSummary = { run: string; cutoff: ArchiveCutoff; closing: ArchiveClosing; isCurrent: boolean;
  record: ArchiveProvenance | null; projection: ArchiveProjection | null };
export function parsePaperV6Summary(value: unknown, owner: string, run: string, pin?: ArchiveCutoff): ArchiveSummary {
  const { row, cutoff, closing, isCurrent } = boundary(value, owner, run, pin);
  const record = row.record === null ? null : provenance(row.record), state = row.projection === null ? null : projection(row.projection);
  if ((cutoff.sequence === '0') !== (record === null) || (record === null) !== (state === null)
    || (record && (record.sequence !== cutoff.sequence || record.entrySha !== cutoff.sha256))) return refuse();
  return { run, cutoff, closing, isCurrent, record, projection: state };
}
export type ArchiveAssessment = { probe: string; generation: string; status: string; eligible: boolean; reason: string;
  roi: number | null; fitness: number | null; cash: string; drawdown: string; closedTrades: string };
function assessment(value: unknown, owner: string, run: string): ArchiveAssessment {
  const row = object(value), metrics = object(row.metrics), status = text(row.status, 16), eligible = bool(row.selection_eligible);
  if (row.owner_id !== owner || row.run_id !== run || !['completed', 'aborted'].includes(status)) return refuse();
  const roi = row.roi_float64 === null ? null : float(row.roi_float64), fitness = row.fitness_float64 === null ? null : float(row.fitness_float64);
  if ((status === 'aborted' && (eligible || roi !== null || fitness !== null))
    || (status === 'completed' && (!eligible || roi === null || fitness === null))) return refuse();
  return { probe: uuid(row.probe_id), generation: taggedInteger(row.generation), status, eligible, reason: text(row.reason), roi, fitness,
    cash: money(metrics.cash_balance), drawdown: displayDrawdownPct(metrics.max_drawdown, 4), closedTrades: taggedInteger(metrics.closed_trade_count) };
}
export type ArchiveOperation = { kind: string; id: string | null; account: string | null; cash: string | null;
  quantity: string | null; price: string | null; fee: string | null; parents: string[] };
function operation(value: unknown): ArchiveOperation {
  const row = object(value), kind = text(row.kind, 16);
  if (!['birth', 'open', 'close', 'retire', 'lifecycle'].includes(kind)) return refuse();
  const execution = kind === 'open' || kind === 'close' ? object(row.execution) : null;
  let parents: string[] = [];
  if (kind === 'birth') {
    const lineage = object(row.lineage);
    if (lineage.child_id !== row.id) return refuse();
    parents = [...new Set(list(lineage.sources, 16).map(raw => uuid(object(raw).source_id)))];
  }
  return { kind, id: kind === 'lifecycle' ? null : uuid(row.id), account: kind === 'open' ? uuid(row.account_id) : null,
    cash: kind === 'birth' ? money(row.cash) : execution === null ? null : money(execution[kind === 'open' ? 'cash_debit' : 'cash_credit']),
    quantity: execution === null ? null : money(execution.quantity), price: execution === null ? null : money(execution.fill_price),
    fee: execution === null ? null : money(execution.fee), parents };
}
export type ArchiveRetirement = { member: ArchiveMember; cash: string; initialCash: string };
export type ArchiveSelection = { policy: string; iteration: string; evaluationAccounts: string;
  offspring: { index: string; operation: string; parents: string[] }[] };
function selection(value: unknown): ArchiveSelection | null {
  if (value === null) return null;
  const row = object(value), policy = text(row.selection_policy), count = taggedInteger(row.evaluation_accounts);
  if (policy !== 'completed-window-generational-ga-v1' || BigInt(count) < BigInt(1) || BigInt(count) > BigInt(8)) return refuse();
  const offspring = list(row.offspring, 8).map((raw, index) => {
    const child = object(raw), position = taggedInteger(child.offspring_index);
    if (position !== String(index)) return refuse();
    return { index: position, operation: text(child.operation, 64), parents: unique(list(child.parent_ids, 5).map(uuid)) };
  });
  return { policy, iteration: text(row.iteration_id), evaluationAccounts: count, offspring };
}
export type ArchiveHistoryRow = ArchiveProvenance & { assessments: ArchiveAssessment[]; operations: ArchiveOperation[];
  closedPositions: ArchivePosition[]; births: ArchiveMember[]; retirements: ArchiveRetirement[]; selection: ArchiveSelection | null };
export type ArchiveHistory = { cutoff: ArchiveCutoff; closing: ArchiveClosing; isCurrent: boolean;
  next: string; hasMore: boolean; records: ArchiveHistoryRow[] };
export function parsePaperV6ArchiveHistory(value: unknown, owner: string, run: string, pin: ArchiveCutoff, after: string): ArchiveHistory {
  const { row, cutoff, closing, isCurrent } = boundary(value, owner, run, pin);
  sequence(after);
  if (BigInt(after) > BigInt(cutoff.sequence)) return refuse();
  const records = list(row.records, PAPER_ARCHIVE_PAGE_ROWS).map((raw, index) => {
    const entry = object(raw), saved = provenance(entry), data = object(entry.data);
    if (BigInt(saved.sequence) !== BigInt(after) + BigInt(index + 1) || BigInt(saved.sequence) > BigInt(cutoff.sequence)
      || data.owner_id !== owner || data.run_id !== run) return refuse();
    numericTree(data); numericTree(entry.operations);
    taggedInteger(data.revision);
    const births = list(data.birth_members, 8).map(member), operations = list(entry.operations, 33).map(operation);
    const closedPositions = list(data.closed_positions, 8).map(position);
    const retirements = list(data.retired_accounts, 8).map(raw => {
      const retired = object(raw), account = object(retired.account), captured = member(retired.member);
      if (account.id !== captured.id || account.retired !== false) return refuse();
      return { member: captured, cash: money(account.cash), initialCash: money(account.initial_cash) };
    });
    const chosen = selection(data.selection);
    for (const [kind, ids] of [['birth', births.map(item => item.id)], ['retire', retirements.map(item => item.member.id)],
      ['close', closedPositions.map(item => item.id)]] as const) {
      unique([...ids]);
      const actual = unique(operations.filter(item => item.kind === kind).map(item => item.id!));
      if (actual.length !== ids.length || actual.some(id => !ids.includes(id))) return refuse();
    }
    if (closedPositions.some(item => !item.closed)) return refuse();
    for (const born of births) {
      const op = operations.find(item => item.kind === 'birth' && item.id === born.id)!;
      if (op.parents.length !== born.parents.length || op.parents.some(id => !born.parents.includes(id))) return refuse();
    }
    if (chosen && (chosen.offspring.length !== births.length || chosen.offspring.some((item, i) =>
      item.parents.length !== births[i].parents.length || item.parents.some(id => !births[i].parents.includes(id))))) return refuse();
    return { ...saved, assessments: list(data.assessments, 8).map(item => assessment(item, owner, run)),
      operations, closedPositions, births, retirements, selection: chosen };
  });
  for (let i = 1; i < records.length; i++) if (records[i].previousSha !== records[i - 1].entrySha) return refuse();
  const next = sequence(row.next_sequence), hasMore = bool(row.has_more);
  if (next !== (records.at(-1)?.sequence ?? after) || hasMore !== (BigInt(next) < BigInt(cutoff.sequence))
    || (hasMore && records.length === 0) || (!hasMore && records.length && records.at(-1)?.entrySha !== cutoff.sha256)) return refuse();
  return { cutoff, closing, isCurrent, next, hasMore, records };
}

async function request(rpc: string, token: string, key: string, args: ObjectRow, signal?: AbortSignal): Promise<unknown> {
  const controller = new AbortController(), abort = () => controller.abort();
  signal?.addEventListener('abort', abort, { once: true });
  if (signal?.aborted) abort();
  const timer = setTimeout(abort, 8000);
  try {
    if (controller.signal.aborted) return refuse();
    const response = await fetch(`${PAPER_ARCHIVE_ORIGIN}/rest/v1/rpc/${rpc}`, {
      method: 'POST', headers: { apikey: key, Authorization: `Bearer ${token}`, 'Content-Type': 'application/json',
        'Content-Profile': 'vn_read', 'Accept-Profile': 'vn_read', Accept: 'application/json' },
      body: JSON.stringify(args), signal: controller.signal, cache: 'no-store', credentials: 'omit', redirect: 'error',
    });
    if (!response.ok || !response.body || response.headers.get('content-type')?.split(';')[0] !== 'application/json') return refuse();
    const length = response.headers.get('content-length');
    if (length !== null && (!/^\d+$/.test(length) || Number(length) > PAPER_ARCHIVE_PAGE_BYTES)) return refuse();
    const reader = response.body.getReader(), chunks: Uint8Array[] = [];
    let size = 0;
    try {
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        size += chunk.value.byteLength;
        if (controller.signal.aborted || size > PAPER_ARCHIVE_PAGE_BYTES) return refuse();
        chunks.push(chunk.value);
      }
    } finally { await reader.cancel().catch(() => {}); }
    if (controller.signal.aborted) return refuse();
    const bytes = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
    return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
  } catch { return refuse(); }
  finally { clearTimeout(timer); signal?.removeEventListener('abort', abort); controller.abort(); }
}

export function paperV6ArchiveAPI(owner: string, token: string, key: string, origin = PAPER_ARCHIVE_ORIGIN) {
  uuid(owner);
  if (origin !== PAPER_ARCHIVE_ORIGIN || typeof token !== 'string' || !token || /\s/.test(token)
    || typeof key !== 'string' || !key || /\s/.test(key)) return refuse();
  const limits = { max_rows: PAPER_ARCHIVE_PAGE_ROWS, max_bytes: PAPER_ARCHIVE_PAGE_BYTES };
  return {
    async directory(after: string | null, through: string | null, signal?: AbortSignal) {
      if (after !== null) uuid(after); if (through !== null) uuid(through);
      return parsePaperV6Directory(await request('paper_v6_directory', token, key,
        { after_run_id: after, through_run_id: through, ...limits }, signal), owner, after, through);
    },
    async summary(run: string, signal?: AbortSignal) {
      uuid(run);
      return parsePaperV6Summary(await request('paper_v6_summary', token, key,
        { run, through_sequence: null, through_sha256: null, max_bytes: PAPER_ARCHIVE_PAGE_BYTES }, signal), owner, run);
    },
    async history(run: string, pin: ArchiveCutoff, after: string, signal?: AbortSignal) {
      uuid(run); cutoff(pin.sequence, pin.sha256); sequence(after);
      return parsePaperV6ArchiveHistory(await request('paper_v6_history', token, key,
        { run, through_sequence: pin.sequence, through_sha256: pin.sha256, after_sequence: after, ...limits }, signal), owner, run, pin, after);
    },
  };
}
export type PaperV6ArchiveAPI = ReturnType<typeof paperV6ArchiveAPI>;
