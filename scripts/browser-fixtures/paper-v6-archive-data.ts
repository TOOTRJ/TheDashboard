/** Synthetic display DTOs only. No database, provider or financial authority. */
export const ARCHIVE_ALICE = '11111111-1111-4111-8111-111111111111';
export const ARCHIVE_BOB = '22222222-2222-4222-8222-222222222222';
export const ARCHIVE_OLD_RUN = '33333333-3333-4333-8333-333333333331';
export const ARCHIVE_NEW_RUN = '33333333-3333-4333-8333-333333333332';
export const ARCHIVE_BOB_RUN = '44444444-4444-4444-8444-444444444444';
export const archiveHash = (value: number) => value.toString(16).padStart(64, '0');
const integer = (value: number) => ({ $integer: String(value) });
const identity = (index: number) => `55555555-5555-4555-8555-${String(index).padStart(12, '0')}`;
const command = (index: number) => `66666666-6666-4666-8666-${String(index).padStart(12, '0')}`;
const cash = '75.00000000000000001277675';
const entry = { quantity: '0.248630666603680231', fill_price: '100.3', fee: '0.06234413965087281792325', cash_debit: '24.99999999999999998722325' };
const exit = { quantity: entry.quantity, fill_price: '101.3', fee: '0.06296571631738201850075', cash_credit: '25.123' };
export function archiveClosing(run: string) {
  return run === ARCHIVE_OLD_RUN ? { phase: 'applied', reason: 'capacity', request_id: command(99) }
    : { phase: 'open', reason: null, request_id: null };
}
function common(owner: string) { return { version: 1, format: 'dashboard-paper-owner-archive-v1', owner_id: owner }; }
export function archiveDirectoryFixture(owner = ARCHIVE_ALICE) {
  const runs = owner === ARCHIVE_BOB ? [ARCHIVE_BOB_RUN] : [ARCHIVE_OLD_RUN, ARCHIVE_NEW_RUN];
  return { ...common(owner), through_run_id: runs.at(-1)!, next_run_id: runs.at(-1)!, has_more: false,
    records: runs.map(run => ({ run_id: run, protocol: 18, sequence: '3', head_sha256: archiveHash(3), closing: archiveClosing(run) })) };
}
export function archiveMemberFixture(index: number, owner = ARCHIVE_ALICE) {
  return { id: identity(index), name: `${owner === ARCHIVE_BOB ? 'BOB' : 'ALICE'}-PRIVATE-${index}`,
    genome: { ema_fast: '0x1.4000000000000p+2', ema_slow: '0x1.3000000000000p+5', generation: integer(1),
      parent_ids: [identity(index + 100)] }, num_trades: integer(2), max_drawdown: { numerator: '1', denominator: '100' } };
}
function provenance(sequence: number) {
  return { sequence: String(sequence), command_id: command(sequence), entry_sha256: archiveHash(sequence),
    candidate_sha256: archiveHash(sequence + 10), previous_sha256: sequence === 1 ? null : archiveHash(sequence - 1),
    accepted_at_us: `180000000${sequence}000000`, kind: sequence === 1 ? 'bootstrap' : sequence === 2 ? 'protective' : 'decision' };
}
export function archivePositionFixture(closed = false) {
  return { id: identity(closed ? 91 : 90), account_id: identity(1), asset: 'SOL/USD', entry: { ...entry },
    closed, exit: closed ? { ...exit } : null };
}
export function archiveSummaryFixture(owner = ARCHIVE_ALICE, run = ARCHIVE_OLD_RUN) {
  return { ...common(owner), run_id: run, protocol: 18, through_sequence: '3', through_sha256: archiveHash(3),
    is_current_head: true, closing: archiveClosing(run), record: provenance(3),
    projection: { status: 'stopped', reserve: '200', generation: integer(1), search_epoch: integer(2),
      accounts: Array.from({ length: 8 }, (_, i) => ({ id: identity(i + 1), cash, initial_cash: '100', retired: false })),
      members: Array.from({ length: 8 }, (_, i) => archiveMemberFixture(i + 1, owner)),
      positions: [archivePositionFixture()], last_quote: { price_decimal: '102.5', counter: integer(3) } } };
}
export function archiveHistoryFixture(owner = ARCHIVE_ALICE, run = ARCHIVE_OLD_RUN, after = '0', count = 25) {
  const end = Math.min(3, Number(after) + count);
  return { ...common(owner), run_id: run, protocol: 18, through_sequence: '3', through_sha256: archiveHash(3),
    is_current_head: true, closing: archiveClosing(run), next_sequence: String(end), has_more: end < 3,
    records: Array.from({ length: Math.max(0, end - Number(after)) }, (_, i) => {
      const seq = Number(after) + i + 1;
      const member = archiveMemberFixture(1, owner);
      const replacement = archiveMemberFixture(2, owner), retired = archiveMemberFixture(201, owner);
      return { ...provenance(seq), data: { owner_id: owner, run_id: run, revision: integer(seq + 1), allocated_ids: [],
        birth_members: seq === 1 ? [member] : seq === 3 ? [replacement] : [],
        retired_accounts: seq === 3 ? [{ member: retired, account: { id: retired.id, cash: '102.123', initial_cash: '100', retired: false } }] : [],
        selection: seq === 3 ? { selection_policy: 'completed-window-generational-ga-v1', iteration_id: 'synthetic-completed-window',
          evaluation_accounts: integer(8), offspring: [{ offspring_index: integer(0), operation: 'clone_mutation', parent_ids: replacement.genome.parent_ids }] } : null,
        closed_positions: seq === 3 ? [archivePositionFixture(true)] : [],
        assessments: seq === 3 ? [{ owner_id: owner, run_id: run, probe_id: member.id, generation: integer(1),
          status: 'completed', selection_eligible: true, reason: 'horizon_complete', roi_float64: '0x1.999999999999ap-4',
          fitness_float64: '0x1.47ae147ae147bp-4', metrics: { cash_balance: cash,
            max_drawdown: { numerator: '1', denominator: '100' }, closed_trade_count: integer(2) } }] : [] },
        operations: seq === 1 ? [{ kind: 'birth', id: member.id, cash: '100', lineage: { child_id: member.id,
          sources: [{ source_id: identity(101), role: 'genetic_parent', ordinal: integer(0) }] } }]
          : seq === 2 ? [{ kind: 'open', id: identity(90), account_id: member.id, execution: { ...entry } }]
            : [{ kind: 'close', id: identity(91), execution: { ...exit } }, { kind: 'retire', id: retired.id },
              { kind: 'birth', id: replacement.id, cash: '100', lineage: { child_id: replacement.id,
                sources: [{ source_id: identity(102), role: 'genetic_parent', ordinal: integer(0) }] } }] };
    }) };
}
