# PR128 production release acceptance — December 16, 2026 MST

[PR128](https://github.com/TOOTRJ/TheDashboard/pull/128) is merged and released
on [the canonical Dashboard](https://the-dashboard-chi.vercel.app).
The reviewed head `046ac8d369736a90bb7b4b2cfad9d88beb17e436` passed all eight
jobs in [workflow run 49972235026](https://github.com/TOOTRJ/TheDashboard/actions/runs/49972235026).
Normal merge `a18f131d00a26d9f7a5552e7dd252af19065ce33`, completed at
2026-12-17 04:43:29 UTC / December 16 21:43:29 MST, has the identical reviewed
tree. No direct push to main or preview deployment was used.

This release contains the compatible semver advisory repair and the preserved
negative recovery resource evidence. The [security review](SECURITY-SEMVER-2026-12-16.md)
records the four existing lockfile nodes moved to patched semver 6.3.2/7.8.6,
with parent ranges, manifests, overrides and advisory policy unchanged. Exact-head
CI passed after that repair. This does not claim exploitation of the application.

## Verified production boundary

Fresh Vercel metadata matched project `the-dashboard`,
`prj_wFUe9k9USVreOQcmQKNWRAVsx5fH`, and owner team
`team_8iNNxiNjrOseD4gdSCHkQEzF` / `orderoftheredjester`. The Git integration
matched `TOOTRJ/TheDashboard`, immutable repository ID `1141090963`, and main.
Deployment `dpl_JAtDwBvoDBHLXAUngFoDrsdbxHvS` is READY in production from the
exact merge on main, under those same project/team identities. The canonical
`the-dashboard-chi.vercel.app` alias resolves to the verified deployment.

Four read-only boundary checks passed:

| Request | Observed result |
| --- | --- |
| GET `/login` | 200 |
| GET `/` | 307 to the same-origin login |
| GET `/probes` | 307 to the same-origin login |
| GET `/api/v1/test?limit=1` | 401 JSON |

An earlier GET to the sentiment route returned 405 because that check used the
wrong method. It is not evidence of an application defect. These anonymous
boundary checks do not repeat the signed-in, full owner archive acceptance
recorded for [PR127](RELEASE-PR127-ACCEPTANCE-2026-12-14.md).

## Worker state and remaining resource gate

Railway remains on deployment `60748965-98e6-45c2-80b0-d87f3718b8ba` with
the verified existing source fingerprint, 142 runtime files / 2,113,754 bytes,
UID 10001, and one 0.5-CPU / 500,000,000-byte replica. The paper run remains
terminal and stopped. This release did not deploy or restart the worker,
apply a database migration, call a provider, submit Start, or perform a wallet
or live trading operation. The single production Vercel/Supabase arrangement
is unchanged.

The [fresh-probe resource receipt](supabase/audits/2026-12-16-paper-worker-recovery-fresh-probe.json)
remains a failed gate: the local emulated-image run took 975.105 seconds against
the unchanged 900-second recovery budget, reconstructed no economic entries,
and reached a maximum observed event-loop lag of 155.995 seconds. It recorded
114 validated health responses, no OOM, and a 311,484,416-byte cgroup peak.
HTTPX's 60-second timeout is a phase/inactivity timeout, so a long total request
alone is not a violation of a 60-second wall-clock deadline. The whole recovery
deadline and responsiveness result still failed.

That local emulated result does not establish native Railway throughput.
The separately prepared hosted resource trial has not been performed as part
of this acceptance. Its source/privacy/isolation review, explicit transfer
approval and actual measured outcome remain separate gates. No collection,
freshness, replay, retention or memory limit was raised to obtain this release.
The two EMA genes and the existing finite-session contract remain unchanged;
checkpoint and unattended-continuity work remains unshipped.

[Safe derived release receipt](supabase/audits/2026-12-16-resource-release.json).
