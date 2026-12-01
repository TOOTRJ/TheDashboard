# PR121 production reliability acceptance — November 20, 2026

PR121 is released. The replacement paper run passed its bounded owner canary and
same-image stopped-source recovery. **Continuous collection remains stopped**
until a native closing/terminal-capacity protocol is implemented and accepted.
The hosted receipts below were collected after PR121's tested head; this is a
post-release documentation record. This receipt does not establish a production
v6 evaluation or replacement, profitable trading, unattended operation, or real
transaction execution.

## Source, checks and exact production targets

- [PR121](https://github.com/TOOTRJ/TheDashboard/pull/121), reviewed final head
  `eea01c3a078087d474260cdf8f170720f4637048`, merged as
  `4d5afc73b7fa1c7975150fd315303cc3abd392e5`; the merged and tested trees match.
- All eight jobs in [run 44816584737](https://github.com/TOOTRJ/TheDashboard/actions/runs/44816584737)
  passed on that final head: frontend, three ordinary worker shards and four
  native PostgreSQL shards. Superseded head `d29238fe` is not release evidence.
- GitHub target: `TOOTRJ/TheDashboard`, repository ID `1141090963`.
- Vercel: `the-dashboard`, project `prj_wFUe9k9USVreOQcmQKNWRAVsx5fH`, team
  `team_8iNNxiNjrOseD4gdSCHkQEzF` / `orderoftheredjester`. The signed-in browser
  verified [deployment detail wQuLktFJc51vDJQ78UsVT6oQAiZ9](https://vercel.com/orderoftheredjester/the-dashboard/wQuLktFJc51vDJQ78UsVT6oQAiZ9)
  READY from the merge; it serves the
  [canonical Probes page](https://the-dashboard-chi.vercel.app/probes).
- Supabase: `The Dashboard`, reference `fxpxsciltakyypunglzr`, organization
  `cqfnnaunmupdyobkyqfo` / `Valentine Jester`. Immutable base migration 16 and
  secure forward migration 17 remain installed and verified. PR121 applies no
  new migration and performs no credential renewal.
- Railway: `The Dashboard Worker`, project
  `38facb49-4de9-4d66-85aa-2861e0306dcf`, workspace
  `f3fcd4b2-e424-4c6b-ac33-91196ccc96e1` / `Red Jester's Projects`, production
  environment `9bbe52c6-2305-467a-bf39-8d5e1a98e4e4`, service
  `dashboard-paper-worker` / `8e78ad4b-1d8f-43e7-898a-3882ac5053d7`.
  Deployment `51616703-20b1-49c6-88cf-ee0978768299` is SUCCESS/running from the
  reviewed 140-file, 2,045,154-byte export; manifest SHA256
  `b38e2a01d54ed246d449f7fc5e0ccd10b5238fa89792fb39bb0d27b400d78fd4`.
  The 138 actual copied runtime files total 2,043,963 bytes, with manifest
  `5ff4ff27a07867f0fe3a448c40510083697de3573d8c6916e0a22e7dfed47dd2`.
  Application PID 1 runs as UID 10001 with CPython 3.12.14. Native TLS/auth and
  public access boundaries were checked separately from build success.

Vercel acceptance used the signed-in deployment detail/source and canonical
browser, not a private API/CLI result. Missing dedicated CLI authentication does
not invalidate that browser evidence or require another login for this receipt.

Only `main` automatically deploys to Vercel production. Branch previews remain
disabled. The existing Supabase project and separately released Railway worker
are used; no preview/staging projects or account-wide settings were created.
The single 0.25-vCPU/500-MB worker and NEVER restart policy are unchanged.

## Released repair and operator scope

Known stale provider samples can now finish as narrowly typed unavailable
outcomes only after exact original retention/readback and before artifact
uncertainty. Original bytes, clocks and five-/30-second bounds are preserved.
Mixed structural/causal failures still refuse. Unknown native results and
uncertain artifact writes retain the original pending identity for reconciliation.
Transport cleanup must complete before pending work is cleared or a successful
mark is published.

Identity-bound bookkeeping clocks remove repeated full mark parsing from trim
and status work; the parser/native admission boundary is unchanged. A pure
current-mark preflight waits for a fresh observation before economic preparation.
Tests cover stale source/readback, lost acknowledgments, altered originals,
failed/cancelled cleanup, restart, mixed defects and cache identity/eviction.
A hosted equivalent-original bookkeeping benchmark measured the old scan at
4.405741 seconds and cached trim/status at 0.005030 seconds. It denied network
access, used fake HTTP and performed no database writes. This isolates the
bookkeeping improvement; it is not real provider ingestion or a sustained
large-prefix latency distribution. The small hosted canary also does not
establish that later operating envelope.

Finite renewal is released with immutable initial credentials, separate renewal
originals, lifecycle locking, exact role/OID/binding/deadline checks, complete
role/membership/RPC/table/column privilege guards and native concurrency tests.
It has not been invoked for this pilot. An unknown renewal result requires
readback of that same original operation rather than an automatic retry.

## Owner canary and retained originals

The approved app owner is `51406818-2224-4300-91ff-83fe73af40bd`. New run
`f917c736-8687-46bc-9756-8e353346cb04` uses its distinct `pilot-20261120`
credential bundle; old history was not reassigned or overwritten.

Both actual owner HTTP control acknowledgments match the retained native IDs:

- Start: `a03a47d1-a563-4ea1-998a-0ca8a10f14cc`.
- Stop: `4c871ee1-3406-49be-a070-e58b32e595f2`.

The settled receipt at `2026-11-20T21:47:42.246056Z` records **2 sources, 1 mark,
2 controls, head 0, 16,477 retained bytes, zero economic entries and zero
rejections**. The first source retained three HTTP 200 originals of 216/80/44
bytes. Earliest receipt to native acceptance was 0.986792 seconds. Independent
public reconstruction verified the mark and its original receipt ages of
1.268440/0.809809/0.493566 seconds, each below five seconds.

The second source is an incomplete in-flight Stop-cleanup attempt with zero
provider HTTP requests. It is preserved as an unavailable original, not counted
as another accepted mark. The earlier 1-source/14,428-byte snapshot preceded that
cleanup and is not the final native prefix.

One same-image restart was acknowledged against that exact deployment. Fresh
owner-authenticated status restored the same run, original Stop and head 0,
reported one accepted source record, no pending work or reconciliation, and zero
process-local sampling/provider counters. All 27 variables and the settled
native prefix were unchanged. Restart acceptance uses the acknowledgment and
fresh process/status evidence; Railway SUCCESS alone is insufficient.

The retired `owner-20261117` login is now `closed_verified` after a fresh exact
Supabase target check, pinned operator/renewal source and guarded original
OID/binding/deadline transaction. Its password is cleared, login is disabled and
binding expired, with zero sessions before and after. The old run remains head 2
with 2,017 sources and 29,107,236 retained bytes; original Stop
`546c7c25-d3a0-49a8-ab14-ce1f7110fa59` and history are unchanged. The new role was
not modified. Its finite deadline remains **2026-11-27T20:51:42.328016Z**
(November 27 at 13:51 MST), without automatic renewal.

Operational originals, credentials and raw provider bodies remain private and
ignored. This document records safe metadata and accepted scope, not secrets.

## Next gates in dependency order

1. **Native closing and terminal-capacity reservation.** The current 1-GiB
   retained-wire cap has no reserved terminal model/rollover allocation. A durable
   Stop control alone does not prove the following model Stop can fit. Implement
   a versioned native closing fence, complete accounting, immutable prepared
   terminal originals and safe original-ID readback/exclusion. Prove maximum
   payloads, writer/preparation races, atomic rollover-plus-Stop, duplicate IDs,
   crashes, migration compatibility and a closed compatible rollback. A private
   3-MiB reserve proposal is not installed or fully proved.
2. **Bound resources and operating duration.** A representative offline seeded
   scenario projects **58.40 MiB/hour at ideal 20-second intervals**, using
   measured representative economic wires and a mixed old-run source proxy.
   This is not measured sustained hosted throughput or a worst-case bound;
   warmup and seeded growth differ. Physical indexes/TOAST/control storage,
   replay duration, provider tails and CPU/RAM need separate measurements.
   Respect the $20/month pilot design ceiling. A seven-day login does not imply
   seven days of safe storage or recovery time.
3. **Supervised qualifying run.** After those gates, reverify source/schema
   capability, exact finite role and capacity envelope. Reuse the stopped head-0
   run only if the reviewed protocol supports it; otherwise prepare a distinct
   owner-bound run and preserve this canary. Use a new original Start. Require
   915 complete observed warmup minutes plus a full 60-minute evaluation: at
   least 975 qualifying minutes (16h15m), plus alignment/gaps/scheduling. Accept
   the first replacement, following generation, holdings, scores, lineage and
   complete browser history; then prove seeded-model recovery/overlap faults.
4. **Unattended continuity.** Explicit genuine-gap succession, versioned compact
   checkpoints, bounded replay/retention and rehearsed finite renewal remain.
   Never synthesize missing observations or delete required originals.

Empirical controls, representative datasets, execution-cost calibration and
holdouts can proceed in parallel. Keep the two EMA genes until evidence supports
expansion. Fresh November 20 full/production advisory checks return zero findings
and no accepted exceptions after GitHub withdrew `GHSA-fc5q-39xc-vjpf`; remove its
obsolete policy exception and update the dated review in a separate small PR.
The earlier November 17 findings remain historical. Broader Nestegg/dashboard
audit work also remains parallel. Live custody, independent risk, token-atomic
transaction validation, original transaction reconciliation,
wallet/fill/P&L reconciliation and unsigned shadow acceptance follow paper
acceptance. Funding, signing, swaps and live activation require separate explicit
authorization. [Active order](TODO.md#active-production-paper-plan--november-17-2026).
