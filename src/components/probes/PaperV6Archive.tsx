"use client";

import * as React from 'react';
import { displayUSD } from '@/lib/probes/durable-read-model';
import { paperV6ArchiveAPI, type ArchiveDirectory, type ArchiveHistory, type ArchiveHistoryRow,
  type ArchiveSummary, type PaperV6ArchiveAPI } from '@/lib/probes/paper-v6-archive-api';

type Props = { owner: string; token: string; apiOverride?: PaperV6ArchiveAPI };
type Credentials = { owner: string; token: string; api: PaperV6ArchiveAPI | null };
type Context = { credentials: Credentials; run: string | null; refresh: number };
type View = { context: Context; summary: ArchiveSummary; history: ArchiveHistory | null; after: string };
const buttonStyle = 'rounded border px-3 py-2 disabled:opacity-50';

function recordedTime(microseconds: string): string {
  const milliseconds = BigInt(microseconds) / BigInt(1000);
  if (milliseconds > BigInt('8640000000000000')) return 'Date unavailable';
  return new Date(Number(milliseconds)).toISOString().replace('T', ' ').replace('Z', ' UTC');
}

function ExactCash({ value }: { value: string }) {
  return <span title={`Exact recorded USD amount ${value}`}>${displayUSD(value)}<span className="sr-only"> (exact {value} USD)</span></span>;
}

function Transition({ row }: { row: ArchiveHistoryRow }) {
  return <details className="border-t py-2 text-sm">
    <summary>Transition {row.sequence} · {row.kind.replaceAll('_', ' ')} · {row.assessments.length} finalized assessments</summary>
    <p>Recorded {recordedTime(row.acceptedAtUs)}.</p>
    <details><summary>Record details</summary>
      <p className="break-all">Command {row.command} · accepted at Unix microsecond {row.acceptedAtUs}.</p>
      <p className="break-all">Original SHA-256 {row.entrySha} · candidate SHA-256 {row.candidateSha}.</p>
      <p className="break-all">Previous original {row.previousSha ?? 'first committed transition'}.</p>
    </details>
    {row.assessments.map(item => <div key={item.probe} className="mt-2 border-l pl-3">
      <p>Candidate {item.probe} · generation {item.generation} · {item.status} · {item.eligible ? 'eligible for selection' : 'withheld from selection'}.</p>
      <p>Recorded ROI {item.roi === null ? 'unavailable' : `${(item.roi * 100).toFixed(4)}%`} · fitness {item.fitness === null ? 'unavailable' : item.fitness.toFixed(6)} · {item.reason.replaceAll('_', ' ')}.</p>
      <p>Cash <ExactCash value={item.cash} /> · observed drawdown {item.drawdown} · closed trades {item.closedTrades}.</p>
    </div>)}
    {row.births.map(item => <p key={item.id} className="mt-2 break-all">Born {item.name} ({item.id}) · generation {item.generation} · EMA {item.fast} / {item.slow} · parents {item.parents.length ? item.parents.join(', ') : 'founding candidate'}.</p>)}
    {row.retirements.map(item => <p key={item.member.id} className="mt-2 break-all">Retired {item.member.name} ({item.member.id}) · generation {item.member.generation} · captured cash transferred to reserve <ExactCash value={item.cash} /> · initial cash <ExactCash value={item.initialCash} />.</p>)}
    {row.selection && <div className="mt-2 border-l pl-3">
      <p>Selection policy {row.selection.policy} · iteration {row.selection.iteration} · {row.selection.evaluationAccounts} evaluation accounts.</p>
      {row.selection.offspring.map(item => <p key={item.index} className="break-all">Offspring slot {item.index} · {item.operation.replaceAll('_', ' ')} · parents {item.parents.join(', ')}.</p>)}
    </div>}
    {row.operations.map((item, index) => <div key={index} className="mt-2 border-l pl-3">
      <p>{item.kind.replaceAll('_', ' ')}{item.id ? ` · ${item.id}` : ''}{item.account ? ` · account ${item.account}` : ''}.</p>
      {item.cash !== null && <p>{item.kind === 'birth' ? 'Seed cash' : item.kind === 'open' ? 'Cash debited' : 'Cash credited'} <ExactCash value={item.cash} />.</p>}
      {item.quantity !== null && <p>Recorded quantity {item.quantity} · fill price <ExactCash value={item.price!} /> · fee <ExactCash value={item.fee!} />.</p>}
      {item.parents.length > 0 && <p className="break-all">Ancestry sources {item.parents.join(', ')}.</p>}
    </div>)}
    {row.closedPositions.map(item => <p key={item.id} className="mt-2 break-all">Closed {item.asset} position {item.id} · account {item.account} · quantity {item.quantity} · entry <ExactCash value={item.entryPrice} /> · exit <ExactCash value={item.exitPrice!} /> · credited <ExactCash value={item.exitCredit!} />.</p>)}
    {row.assessments.length === 0 && row.operations.length === 0 && <p>No finalized assessments or economic operations in this transition.</p>}
  </details>;
}

export function PaperV6Archive(props: Props) {
  return <PaperV6ArchiveSession key={props.owner} {...props} />;
}

export function PaperV6ArchiveSession({ owner, token, apiOverride }: Props) {
  const api = React.useMemo(() => {
    try {
      return apiOverride ?? paperV6ArchiveAPI(owner, token,
        process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || '',
        process.env.NEXT_PUBLIC_SUPABASE_URL || '');
    } catch { return null; }
  }, [owner, token, apiOverride]);
  const credentials = React.useMemo(() => ({ owner, token, api }), [owner, token, api]);
  const [selectedRun, setSelectedRun] = React.useState<string | null>(null);
  const [refresh, setRefresh] = React.useState(0);
  const context = React.useMemo(() => ({ credentials, run: selectedRun, refresh }), [credentials, selectedRun, refresh]);
  const active = React.useRef<Context | null>(null);
  const directoryFlight = React.useRef<{ credentials: Credentials; controller: AbortController } | null>(null);
  const historyFlight = React.useRef<{ context: Context; controller: AbortController } | null>(null);
  const [directory, setDirectory] = React.useState<{ credentials: Credentials; page: ArchiveDirectory } | null>(null);
  const [directoryBusy, setDirectoryBusy] = React.useState<Credentials | null>(null);
  const [directoryError, setDirectoryError] = React.useState<{ credentials: Credentials; message: string } | null>(null);
  const [view, setView] = React.useState<View | null>(null);
  const [viewBusy, setViewBusy] = React.useState<Context | null>(null);
  const [viewError, setViewError] = React.useState<{ context: Context; message: string } | null>(null);

  React.useLayoutEffect(() => {
    active.current = context;
    return () => {
      if (active.current === context) active.current = null;
      if (historyFlight.current?.context === context) historyFlight.current.controller.abort();
    };
  }, [context]);

  React.useLayoutEffect(() => () => {
    if (directoryFlight.current?.credentials === credentials) directoryFlight.current.controller.abort();
  }, [credentials]);

  const readDirectory = React.useCallback(async (after: string | null, through: string | null) => {
    if (!api || active.current?.credentials !== credentials || directoryFlight.current) return;
    const flight = { credentials, controller: new AbortController() };
    directoryFlight.current = flight;
    try {
      const page = await api.directory(after, through, flight.controller.signal);
      if (flight.controller.signal.aborted || active.current?.credentials !== credentials) return;
      setDirectory({ credentials, page }); setDirectoryError(null);
      setSelectedRun(previous => previous ?? page.runs[0]?.run ?? null);
    } catch {
      if (!flight.controller.signal.aborted && active.current?.credentials === credentials) {
        setDirectoryError({ credentials, message: 'Saved runs could not be read. Retry the archive independently of the worker.' });
      }
    } finally {
      if (directoryFlight.current === flight) directoryFlight.current = null;
      if (active.current?.credentials === credentials) setDirectoryBusy(null);
      flight.controller.abort();
    }
  }, [api, credentials]);

  React.useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(() => { if (!cancelled) void readDirectory(null, null); });
    return () => {
      cancelled = true;
      if (directoryFlight.current?.credentials === credentials) {
        directoryFlight.current.controller.abort(); directoryFlight.current = null;
      }
    };
  }, [credentials, readDirectory, refresh]);

  React.useEffect(() => {
    if (!api || context.run === null) return;
    const flight = { context, controller: new AbortController() };
    historyFlight.current = flight;
    const current = () => !flight.controller.signal.aborted && active.current === context;
    async function load() {
      try {
        const summary = await api!.summary(context.run!, flight.controller.signal);
        if (!current()) return;
        // Keep a complete snapshot visible until both parts of its replacement
        // are verified. A different account, token or run never reuses it.
        setView(previous => previous?.context.credentials === credentials && previous.context.run === context.run
          && previous.history !== null ? previous : { context, summary, history: null, after: '0' });
        setViewError(null);
        const history = await api!.history(context.run!, summary.cutoff, '0', flight.controller.signal);
        if (!current()) return;
        setView({ context, summary, history, after: '0' });
      } catch {
        if (current()) setViewError({ context, message: 'The archive could not refresh completely. Any previously verified snapshot remains shown at its original cutoff. Refresh the archive to retry.' });
      } finally {
        if (historyFlight.current === flight) historyFlight.current = null;
        if (current()) setViewBusy(null);
        flight.controller.abort();
      }
    }
    void load();
    return () => { flight.controller.abort(); if (historyFlight.current === flight) historyFlight.current = null; };
  }, [api, context, credentials]);

  const page = directory?.credentials === credentials ? directory.page : null;
  const shown = view?.context.credentials === credentials && view.context.run === selectedRun ? view : null;
  const summary = shown?.summary ?? null;
  const history = shown?.history ?? null;
  const state = summary?.projection ?? null;
  const busy = viewBusy === context || (selectedRun !== null && (shown?.context !== context || shown.history === null)
    && viewError?.context !== context);
  const directoryProblem = directoryError?.credentials === credentials ? directoryError.message : null;
  const viewProblem = viewError?.context === context ? viewError.message : null;
  const loadingDirectory = directoryBusy === credentials || (api !== null && page === null && directoryProblem === null);

  async function historyPage(after: string) {
    if (!api || !shown || !context.run || active.current !== context || historyFlight.current) return;
    const flight = { context, controller: new AbortController() };
    historyFlight.current = flight; setViewBusy(context);
    try {
      const result = await api.history(context.run, shown.summary.cutoff, after, flight.controller.signal);
      if (flight.controller.signal.aborted || active.current !== context) return;
      if (after !== '0' && shown.history?.next === after
        && result.records[0]?.previousSha !== shown.history.records.at(-1)?.entrySha) throw Error();
      setView({ context, summary: shown.summary, history: result, after }); setViewError(null);
    } catch {
      if (!flight.controller.signal.aborted && active.current === context) {
        setViewError({ context, message: 'The next archive page is unavailable. The verified page and its cutoff are retained.' });
      }
    } finally {
      if (historyFlight.current === flight) historyFlight.current = null;
      if (active.current === context) setViewBusy(null);
      flight.controller.abort();
    }
  }

  return <section aria-label="Saved paper run archive" className="space-y-4 rounded-lg border p-4">
    <h2 className="text-xl font-semibold">Saved paper runs</h2>
    <p className="text-sm text-muted-foreground">Committed balances, holdings, ancestry and trade evidence remain readable when the worker is stopped or unavailable. Archive selection does not change the run addressed by worker controls.</p>
    <div className="flex flex-wrap items-end gap-3">
      <label className="flex min-w-0 flex-col gap-1 text-sm">Archived run
        <select aria-label="Archived run" className="max-w-full rounded border bg-background p-2" value={selectedRun ?? ''}
          onChange={event => setSelectedRun(event.target.value || null)}>
          <option value="">Select a saved run</option>
          {selectedRun && !page?.runs.some(item => item.run === selectedRun) && <option value={selectedRun}>{selectedRun} (selected)</option>}
          {page?.runs.map(item => <option key={item.run} value={item.run}>{item.run} · {item.closing.phase} · transition {item.cutoff.sequence}</option>)}
        </select>
      </label>
      <button className={buttonStyle} disabled={!api || loadingDirectory} onClick={() => { setDirectoryBusy(credentials); setRefresh(value => value + 1); }}>Refresh archive</button>
      <button className={buttonStyle} disabled={!api || !page?.hasMore || loadingDirectory}
        onClick={() => { if (page) { setDirectoryBusy(credentials); void readDirectory(page.next, page.through); } }}>Next saved runs</button>
      <button className={buttonStyle} disabled={!api || !page?.runs.length || loadingDirectory}
        onClick={() => { setDirectoryBusy(credentials); void readDirectory(null, null); }}>First saved runs</button>
    </div>
    {!api && <p role="alert">The saved-run reader is unavailable in this deployment.</p>}
    {directoryProblem && <p role="alert">{directoryProblem}</p>}
    {page?.runs.length === 0 && <p>No saved paper runs were found for this account.</p>}
    {busy && <p role="status">Loading the selected archive…</p>}
    {viewProblem && <p role="alert">{viewProblem}</p>}
    {summary && <div className="space-y-3">
      <p className="break-all">Archived run {summary.run} · cutoff transition {summary.cutoff.sequence}.</p>
      <p>{summary.isCurrent ? 'The projection matched the run head when this snapshot was read.' : 'This projection is a historical cutoff.'} Refresh the archive to check for later commits.</p>
      <p>Closing state at read time: {summary.closing.phase}{summary.closing.reason ? ` · ${summary.closing.reason.replaceAll('_', ' ')}` : ''}. This closing state is separate from the projection at the cutoff.</p>
      {summary.record && <p>Snapshot recorded {recordedTime(summary.record.acceptedAtUs)}.</p>}
      <details><summary>Snapshot record details</summary>
        <p className="break-all">Protocol 18 · cutoff original SHA-256 {summary.cutoff.sha256 ?? 'no committed transition'}.</p>
        {summary.record && <p className="break-all">Snapshot command {summary.record.command} · accepted at Unix microsecond {summary.record.acceptedAtUs}.</p>}
        {summary.closing.request && <p className="break-all">Closing request {summary.closing.request}.</p>}
      </details>
      {!state && <p>This run has no committed economic projection yet.</p>}
      {state && <>
        <h3 className="text-lg font-semibold">Balances and held positions at the cutoff</h3>
        <p>Projection status {state.status.replaceAll('_', ' ')} · generation {state.generation} · search epoch {state.epoch} · reserve <ExactCash value={state.reserve} />.</p>
        <p>{state.positions.length} retained open positions. {state.referencePrice === null ? 'A reference mark is unavailable.' : <>Last recorded reference price <ExactCash value={state.referencePrice} />.</>} Cash and quantities retain their original decimal precision. Rounded dollar displays expose the exact amount in their description.</p>
        <div className="overflow-x-auto"><table className="w-full text-sm">
          <caption className="text-left">Candidate cash and ancestry at the selected cutoff</caption>
          <thead><tr><th scope="col">Candidate</th><th scope="col">Generation</th><th scope="col">EMA fast / slow</th><th scope="col">Cash</th><th scope="col">Initial cash</th><th scope="col">Observed drawdown</th><th scope="col">Closed trades</th></tr></thead>
          <tbody>{state.members.map(item => {
            const account = state.accounts.find(row => row.id === item.id)!;
            return <tr key={item.id} className="border-t"><th scope="row" className="py-2 font-normal"><span>{item.name}</span><details><summary>Identity and parents</summary><p className="break-all">{item.id}</p><p className="break-all">{item.parents.length ? item.parents.join(', ') : 'Founding candidate'}</p></details></th>
              <td>{item.generation}</td><td>{item.fast} / {item.slow}</td><td><ExactCash value={account.cash} /></td><td><ExactCash value={account.initialCash} /></td><td>{item.drawdown}</td><td>{item.closedTrades}</td></tr>;
          })}</tbody>
        </table></div>
        {state.positions.map(item => <div key={item.id} className="border-t py-2 text-sm">
          <p className="break-all">Held {item.asset} position {item.id} · account {item.account}.</p>
          <p>Quantity {item.quantity} · entry fill <ExactCash value={item.entryPrice} /> · entry fee <ExactCash value={item.entryFee} /> · original cash debit <ExactCash value={item.entryDebit} />.</p>
        </div>)}
        <p className="text-sm text-muted-foreground">Recorded paper fills use an uncalibrated reference-price cost scenario. These observations do not supply an executable quote or a current market valuation.</p>
      </>}
      <h3 className="text-lg font-semibold">Committed trade history and assessments</h3>
      <p className="text-sm">History pages share the snapshot cutoff and its original hash. Complete common evaluation windows supply selection. Aborted assessments retain their economics and remain withheld from selection.</p>
      {history && <p>Transitions after {shown!.after} through {history.next}, of cutoff {history.cutoff.sequence}. {history.records.length} originals on this page.</p>}
      <div className="flex flex-wrap gap-3">
        <button className={buttonStyle} disabled={!history || busy || shown?.after === '0'} onClick={() => void historyPage('0')}>First transitions</button>
        <button className={buttonStyle} disabled={!history?.hasMore || busy} onClick={() => { if (history) void historyPage(history.next); }}>Next transitions</button>
      </div>
      {history?.records.map(row => <Transition key={row.sequence} row={row} />)}
      {history?.records.length === 0 && <p>No committed transitions exist at this cutoff.</p>}
    </div>}
  </section>;
}
