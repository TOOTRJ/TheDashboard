import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';
import * as durable from '../../src/lib/probes/durable-read-model.ts';

function load(file, modules = {}, globals = {}) {
  const exports = {};
  vm.runInNewContext(ts.transpileModule(fs.readFileSync(file, 'utf8'), { compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
  } }).outputText, { exports, require: name => modules[name], AbortController, URL, TextDecoder, TextEncoder,
    setTimeout, clearTimeout, ...globals });
  return exports;
}
const data = load('scripts/browser-fixtures/paper-v6-archive-data.ts');
const api = globals => load('src/lib/probes/paper-v6-archive-api.ts', { './durable-read-model': durable }, globals);
const owner = data.ARCHIVE_ALICE, run = data.ARCHIVE_OLD_RUN, hash = data.archiveHash;
const pin = { sequence: '3', sha256: hash(3) };
const clone = value => JSON.parse(JSON.stringify(value));
const response = value => new Response(JSON.stringify(value), { headers: { 'content-type': 'application/json' } });

test('archive directory validates owner/protocol and retains decimal-string heads above binary64 precision', () => {
  const raw = data.archiveDirectoryFixture(); raw.records[0].sequence = '9007199254740993';
  const parsed = api().parsePaperV6Directory(raw, owner, null, null);
  assert.equal(parsed.runs[0].cutoff.sequence, '9007199254740993');
  assert.equal(parsed.next, data.ARCHIVE_NEW_RUN);
  for (const mutate of [v => v.owner_id = data.ARCHIVE_BOB, v => v.version = 2, v => v.format = 'other',
    v => v.records[0].protocol = 19, v => v.records[0].sequence = 1, v => v.records[0].sequence = '01',
    v => v.records[0].sequence = '9223372036854775808', v => v.records.reverse(),
    v => v.next_run_id = run, v => v.has_more = true]) {
    const bad = clone(raw); mutate(bad); assert.throws(() => api().parsePaperV6Directory(bad, owner, null, null));
  }
});

test('directory paging accepts byte-shortened pages and refuses no-progress or changed cutoff', () => {
  const raw = data.archiveDirectoryFixture(); raw.records.pop(); raw.next_run_id = run; raw.has_more = true;
  assert.equal(api().parsePaperV6Directory(raw, owner, null, null).hasMore, true);
  const last = data.archiveDirectoryFixture(); last.records.shift();
  assert.equal(api().parsePaperV6Directory(last, owner, run, data.ARCHIVE_NEW_RUN).runs.length, 1);
  assert.throws(() => api().parsePaperV6Directory(last, owner, run, run));
  assert.throws(() => api().parsePaperV6Directory({ ...raw, records: [], next_run_id: null }, owner, null, null));
  const empty = { ...raw, records: [], next_run_id: null, through_run_id: null, has_more: false };
  assert.equal(api().parsePaperV6Directory(empty, owner, null, null).runs.length, 0);
});

test('summary exposes exact cash, original numeric tags, held positions, generation and parents', () => {
  const raw = data.archiveSummaryFixture(); raw.projection.generation = { $integer: '9007199254740993' };
  const result = api().parsePaperV6Summary(raw, owner, run);
  assert.equal(result.projection.accounts[0].cash, '75.00000000000000001277675');
  assert.equal(result.projection.generation, '9007199254740993');
  assert.equal(result.projection.members[0].fast, 5); assert.equal(result.projection.members[0].slow, 38);
  assert.equal(result.projection.members[0].parents.length, 1);
  assert.equal(result.projection.positions[0].quantity, '0.248630666603680231');
  assert.equal(result.projection.positions[0].entryDebit, '24.99999999999999998722325');
  assert.equal(result.closing.phase, 'applied'); assert.equal(result.projection.status, 'stopped');
});

test('summary accepts head zero and historical cutoffs but refuses mismatched scope/provenance', () => {
  const raw = data.archiveSummaryFixture(); raw.is_current_head = false;
  assert.equal(api().parsePaperV6Summary(raw, owner, run, pin).isCurrent, false);
  const zero = { ...raw, through_sequence: '0', through_sha256: null, record: null, projection: null };
  assert.equal(api().parsePaperV6Summary(zero, owner, run).projection, null);
  for (const mutate of [v => v.run_id = data.ARCHIVE_NEW_RUN, v => v.owner_id = data.ARCHIVE_BOB,
    v => v.record.entry_sha256 = hash(9), v => v.record.sequence = '2', v => v.through_sha256 = null,
    v => v.projection = null, v => v.closing.phase = 'stopped']) {
    const bad = clone(raw); mutate(bad); assert.throws(() => api().parsePaperV6Summary(bad, owner, run, pin));
  }
});

test('numeric evidence rejects untagged numbers, tag collisions, malformed floats and unsafe economics', () => {
  for (const mutate of [v => v.projection.generation = 1, v => v.projection.generation = { $integer: '01' },
    v => v.projection.generation = { $integer: '1', extra: true }, v => v.projection.generation = { $integer: '9'.repeat(79) },
    v => v.projection.last_quote.counter = { $float64: 'nan' }, v => v.projection.last_quote.counter = { $float64: '0x1.0000000000000p+1024' },
    v => v.projection.members[0].genome.ema_fast = '0x1.4p+2', v => v.projection.accounts[0].cash = 75,
    v => v.projection.accounts[0].cash = '-1', v => v.projection.accounts[0].cash = '1e3',
    v => v.projection.accounts[0].cash = '0.' + '1'.repeat(37), v => v.projection.accounts[1].id = v.projection.accounts[0].id,
    v => v.projection.positions[0].closed = true, v => v.projection.members[0].genome.parent_ids = [v.projection.members[0].id]]) {
    const raw = data.archiveSummaryFixture(); mutate(raw); assert.throws(() => api().parsePaperV6Summary(raw, owner, run));
  }
  const raw = data.archiveSummaryFixture();
  raw.projection.last_quote.counter = { $float64: '0x0.0000000000001p-1022' };
  assert.doesNotThrow(() => api().parsePaperV6Summary(raw, owner, run));
});

test('history renders original complete/aborted assessments, births and exact open/close economics', () => {
  const raw = data.archiveHistoryFixture();
  const result = api().parsePaperV6ArchiveHistory(raw, owner, run, pin, '0');
  assert.equal(result.records[0].births[0].parents.length, 1);
  assert.equal(result.records[1].operations[0].cash, '24.99999999999999998722325');
  assert.equal(result.records[2].closedPositions[0].exitCredit, '25.123');
  assert.equal(result.records[2].retirements[0].cash, '102.123');
  assert.equal(result.records[2].selection.evaluationAccounts, '8');
  assert.equal(result.records[2].assessments[0].roi, 0.1);
  const assessment = raw.records[2].data.assessments[0];
  Object.assign(assessment, { status: 'aborted', selection_eligible: false, roi_float64: null, fitness_float64: null });
  assert.equal(api().parsePaperV6ArchiveHistory(raw, owner, run, pin, '0').records[2].assessments[0].fitness, null);
  assessment.selection_eligible = true;
  assert.throws(() => api().parsePaperV6ArchiveHistory(raw, owner, run, pin, '0'));
});

test('history refuses orphan births, retired balances, parent maps and selection slots', () => {
  for (const mutate of [v => v.records[0].operations[0].id = data.ARCHIVE_BOB,
    v => v.records[2].data.retired_accounts[0].account.id = data.ARCHIVE_BOB,
    v => v.records[2].data.retired_accounts[0].account.retired = true,
    v => v.records[2].data.retired_accounts[0].account.cash = 102,
    v => v.records[2].data.selection.offspring[0].offspring_index = { $integer: '1' },
    v => v.records[2].data.selection.offspring[0].parent_ids = [data.ARCHIVE_BOB],
    v => v.records[0].data.birth_members[0].genome.parent_ids = [data.ARCHIVE_BOB],
    v => v.closing.request_id = null]) {
    const bad = data.archiveHistoryFixture(); mutate(bad);
    assert.throws(() => api().parsePaperV6ArchiveHistory(bad, owner, run, pin, '0'));
  }
});

test('history pages follow returned cursors under the pinned cutoff and validate chains/progress', () => {
  const first = data.archiveHistoryFixture(owner, run, '0', 1);
  const parsed = api().parsePaperV6ArchiveHistory(first, owner, run, pin, '0');
  assert.equal(parsed.next, '1'); assert.equal(parsed.hasMore, true);
  assert.equal(api().parsePaperV6ArchiveHistory(data.archiveHistoryFixture(owner, run, '1'), owner, run, pin, parsed.next).next, '3');
  for (const mutate of [v => v.through_sha256 = hash(7), v => v.records[1].previous_sha256 = hash(9),
    v => v.records[0].sequence = '2', v => v.next_sequence = '2', v => v.records[1].data.owner_id = data.ARCHIVE_BOB,
    v => v.records[1].operations[0].execution.fee = 0.1, v => v.has_more = true,
    v => v.records = [], v => v.records[2].entry_sha256 = hash(4)]) {
    const bad = data.archiveHistoryFixture(); mutate(bad); assert.throws(() => api().parsePaperV6ArchiveHistory(bad, owner, run, pin, '0'));
  }
});

test('direct transport pins project/profile, captured JWT, publishable key and exact byte/row limits', async () => {
  const calls = [];
  const m = api({ fetch: async (url, init) => {
    calls.push({ url, init });
    return response(url.endsWith('directory') ? data.archiveDirectoryFixture() : url.endsWith('summary')
      ? data.archiveSummaryFixture() : data.archiveHistoryFixture());
  } });
  const client = m.paperV6ArchiveAPI(owner, 'synthetic-owner-jwt', 'synthetic-publishable');
  await client.directory(null, null); const summary = await client.summary(run); await client.history(run, summary.cutoff, '0');
  assert.equal(calls.length, 3);
  for (const { url, init } of calls) {
    assert.match(url, /^https:\/\/fxpxsciltakyypunglzr\.supabase\.co\/rest\/v1\/rpc\/paper_v6_/);
    assert.equal(init.method, 'POST'); assert.equal(init.headers.Authorization, 'Bearer synthetic-owner-jwt');
    assert.equal(init.headers.apikey, 'synthetic-publishable'); assert.equal(init.headers['Content-Profile'], 'vn_read');
    assert.equal(init.credentials, 'omit'); assert.equal(init.redirect, 'error'); assert.equal(init.cache, 'no-store');
    assert.equal(JSON.parse(init.body).max_bytes, 262144); assert.equal(init.signal.aborted, true);
  }
  assert.equal(JSON.parse(calls[2].init.body).through_sequence, '3');
  assert.equal(JSON.parse(calls[2].init.body).through_sha256, hash(3));
  assert.equal(JSON.parse(calls[2].init.body).max_rows, 25);
  assert.throws(() => m.paperV6ArchiveAPI(owner, 'x', 'key', 'https://other.supabase.co'));
});

test('transport refuses oversized, invalid UTF-8, wrong media and server errors without leaking private detail', async () => {
  for (const make of [() => new Response('x'.repeat(262145), { headers: { 'content-type': 'application/json' } }),
    () => new Response('{}', { headers: { 'content-type': 'application/json', 'content-length': '262145' } }),
    () => new Response(new Uint8Array([255]), { headers: { 'content-type': 'application/json' } }),
    () => new Response('{}', { headers: { 'content-type': 'text/html' } }),
    () => new Response('private-secret-detail', { status: 500, headers: { 'content-type': 'application/json' } })]) {
    await assert.rejects(api({ fetch: async () => make() }).paperV6ArchiveAPI(owner, 'jwt', 'key').summary(run),
      error => error.message === 'Saved paper history is unavailable or returned incompatible data.');
  }
});

test('caller cancellation aborts in-flight transport and pre-aborted calls never fetch', async () => {
  let fetched = 0, requestSignal;
  const m = api({ fetch: async (_url, init) => { fetched++; requestSignal = init.signal;
    return new Promise((_resolve, reject) => init.signal.addEventListener('abort', () => reject(Error('private abort detail')))); } });
  const client = m.paperV6ArchiveAPI(owner, 'jwt', 'key'), controller = new AbortController();
  const pending = client.summary(run, controller.signal); controller.abort(); await assert.rejects(pending);
  assert.equal(requestSignal.aborted, true); assert.equal(fetched, 1);
  await assert.rejects(client.summary(run, controller.signal)); assert.equal(fetched, 1);
});

test('bounded transport aborts the original request on deadline without an automatic retry', async () => {
  let timeout, fetched = 0, cleared = 0;
  const m = api({ setTimeout: (fn, milliseconds) => { assert.equal(milliseconds, 8000); timeout = fn; return 1; },
    clearTimeout: () => cleared++, fetch: async (_url, init) => { fetched++;
      return new Promise((_resolve, reject) => init.signal.addEventListener('abort', () => reject(Error('deadline')))); } });
  const pending = m.paperV6ArchiveAPI(owner, 'jwt', 'key').summary(run);
  timeout(); await assert.rejects(pending); assert.equal(fetched, 1); assert.equal(cleared, 1);
});

test('numeric traversal refuses deeply nested input and oversized record fanout', () => {
  const raw = data.archiveSummaryFixture(); let nested = null;
  for (let i = 0; i < 66; i++) nested = { next: nested };
  raw.projection.last_quote.extra = nested;
  assert.throws(() => api().parsePaperV6Summary(raw, owner, run));
  const history = data.archiveHistoryFixture(); history.records = Array(26).fill(history.records[0]);
  assert.throws(() => api().parsePaperV6ArchiveHistory(history, owner, run, pin, '0'));
});
