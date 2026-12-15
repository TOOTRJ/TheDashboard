"use client";

import * as React from 'react';
import { PaperV6Archive } from '@/components/probes/PaperV6Archive';
import { parsePaperV6Directory, parsePaperV6Summary, parsePaperV6ArchiveHistory,
  type PaperV6ArchiveAPI } from '@/lib/probes/paper-v6-archive-api';
import { ARCHIVE_ALICE, ARCHIVE_BOB, archiveDirectoryFixture, archiveSummaryFixture,
  archiveHistoryFixture } from './paper-v6-archive-data';

export default function PaperArchiveFixture() {
  const [owner, setOwner] = React.useState<string | null>(ARCHIVE_ALICE);
  const [tokenVersion, setTokenVersion] = React.useState(0);
  const [holdArmed, setHoldArmed] = React.useState(false);
  const [held, setHeld] = React.useState(0);
  const [aborted, setAborted] = React.useState(0);
  const [reads, setReads] = React.useState(0);
  const nextHold = React.useRef(false);
  const pending = React.useRef<{ release: () => void }[]>([]);
  // Keep this API object stable during token refresh to exercise credential
  // retirement independently of an incidental API-object replacement.
  const api = React.useMemo<PaperV6ArchiveAPI>(() => {
    const capturedOwner = owner ?? ARCHIVE_ALICE;
    return {
      async directory(after, through) {
        await Promise.resolve(); setReads(value => value + 1);
        return parsePaperV6Directory(archiveDirectoryFixture(capturedOwner), capturedOwner, after, through);
      },
      async summary(run) {
        await Promise.resolve(); setReads(value => value + 1);
        return parsePaperV6Summary(archiveSummaryFixture(capturedOwner, run), capturedOwner, run);
      },
      async history(run, pin, after, signal) {
        const raw = archiveHistoryFixture(capturedOwner, run, after, 1);
        await Promise.resolve(); setReads(value => value + 1);
        if (nextHold.current) {
          nextHold.current = false; setHoldArmed(false);
          const onAbort = () => setAborted(value => value + 1);
          signal?.addEventListener('abort', onAbort, { once: true });
          try {
            await new Promise<void>(resolve => {
              pending.current.push({ release: resolve }); setHeld(value => value + 1);
            });
          } finally { signal?.removeEventListener('abort', onAbort); }
        }
        return parsePaperV6ArchiveHistory(raw, capturedOwner, run, pin, after);
      },
    };
  }, [owner]);

  function release() {
    for (const entry of pending.current.splice(0)) entry.release();
    setHeld(0);
  }

  return <div className="space-y-6">
    <section aria-label="Synthetic archive fixture controls" className="space-y-3 rounded border p-4">
      <h1 className="text-xl font-semibold">Synthetic paper archive acceptance</h1>
      <p>Worker unavailable. This fixture has no worker API, database connection or provider access. All identities and values are synthetic display evidence.</p>
      <p role="status">Account {owner === null ? 'signed out' : owner === ARCHIVE_ALICE ? 'Alice' : 'Bob'} · token version {tokenVersion} · archive reads {reads}.</p>
      <p>Pending held archive replies: {held}. Abort signals observed: {aborted}. Hold armed: {holdArmed ? 'yes' : 'no'}.</p>
      <div className="flex flex-wrap gap-2">
        <button className="rounded border p-2" onClick={() => setOwner(ARCHIVE_ALICE)}>Use Alice</button>
        <button className="rounded border p-2" onClick={() => setOwner(ARCHIVE_BOB)}>Use Bob</button>
        <button className="rounded border p-2" onClick={() => setOwner(null)}>Sign out fixture</button>
        <button className="rounded border p-2" disabled={owner === null} onClick={() => setTokenVersion(value => value + 1)}>Refresh fixture token</button>
        <button className="rounded border p-2" onClick={() => { nextHold.current = true; setHoldArmed(true); }}>Hold next archive history</button>
        <button className="rounded border p-2" disabled={held === 0} onClick={release}>Release held archive replies</button>
      </div>
    </section>
    {owner ? <PaperV6Archive owner={owner} token={`synthetic-${owner}-${tokenVersion}`} apiOverride={api} /> : <p>Signed out of the synthetic fixture.</p>}
  </div>;
}
