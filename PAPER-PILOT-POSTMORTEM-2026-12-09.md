# Paper pilot postmortem — December 9, 2026

**The first production evolution qualification passed.** A network-denied
forensic replay independently reproduced all 423 economic originals, verified
their native head/hash, and applied the exact retained terminal Stop. Generation
0 completed its common 60-minute evaluation, all eight eligible assessments
selected eight offspring, and generation 1 committed a subsequent evaluating
decision. The run is now closed; continuous unattended operation and profitability
are not established. [Safe derived acceptance receipt](supabase/audits/2026-12-09-paper-pilot-replay.json).

## What happened

The Dashboard's protocol 18 paper run `730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5`
retained observations and journal originals before reaching a terminal native
state on December 3. The retained closing reason is `recovery`. Its finite database
binding and role authorization expired on **December 8 at 07:22:01.062721 UTC**.
The December 9 snapshot is `applied`, with 423 journal originals and no rejections.
The two EMA genes, eight-candidate population and source-age safety limits remain
unchanged.

A running server or successful health response establishes process availability.
It does not establish an open paper run, current source collection or active
evolution. Owner-scoped native run/control state and committed originals are the
relevant evidence. An expired terminal run must remain closed; another pilot
requires separately reviewed configuration and finite authority.

## Verified source timeline

The source analysis was network-denied and used retained packet clocks, native
receipts and original recipes. It independently rebuilt 2,162 marks from 2,199 packet
originals: 2,198 completed captures, 36 rejected for old estimated source time, and
one retained incomplete provider failure. Eight source seals were retained.
All 2,162 rebuilt marks matched their original packets. None of the usable marks'
independent readback clocks crossed its accepted minute boundary.

The only missing eligible pilot minutes were **December 2, 22:45 through 23:01 UTC,
inclusive: 17 consecutive minutes**. A 46-minute source streak ended at 22:44 UTC;
the first subsequent eligible minute was 23:02 UTC. Later coverage reached
**1037 consecutive eligible minutes**, ending December 3 at 16:18 UTC.
This source coverage alone does not prove a complete evaluated generation.

The displayed counter measures the latest uninterrupted sequence of eligible
one-minute source records. A gap restarts that sequence while earlier records
remain retained. During initial warmup, a gap delays the first complete history;
it does not mean a seeded model or previously stored data was erased. The
specific earlier 13-to-2 UI observation lacks a matching archived UI timestamp;
the retained gap demonstrates the underlying reset behavior without proving
that exact screen observation's time.

## Verified evolution and retained economics

All times below are December 3, 2026, America/Denver (MST). Native journal
sequence and model revision are different counters; they were mapped explicitly.

| Milestone | Original evidence |
| --- | --- |
| Bootstrap | Native entry 1 committed at 07:31:31.998097; its genuine preparation clock is 07:30:39.204838. |
| Common evaluation | 07:31:43.689034 through 08:31:43.689034: exactly 3,600 seconds. |
| First selection/replacement | Native entry 240 / model revision 241 committed at 08:32:23.204804, with eight completed, selection-eligible assessments and eight new members. |
| Following-generation decision | Native entry 242 committed at 08:32:51.459781, with generation 1 actively evaluating. |
| Terminal Stop | Native entry 423 committed at 09:18:48.857009, using the retained conditional Stop original. |

Every first-window candidate had the same initial paper capital of USD100 and
the same explicit fill scenario: 25 fee bps, 10 half-spread bps and 20 slippage bps.
Each of the eight offspring retained two parent IDs. Reproduction was genuine
selection, not a restart clone. The model still uses only the fast/slow integer
EMA genes over the existing 460-pair domain.

The terminal Stop preserved all eight accounts, both remaining open paper
positions and reserve exactly. The eight generation 1 assessments were aborted
and ineligible for selection; a second complete generation is **not** claimed.
Reference-mark scenario fills are uncalibrated and are not executable quotes or
evidence of profitability.

## Why the source packets were rejected

The 36 rejected completed captures repeated the same Jupiter-associated block
reference. Across 37 completed responses carrying that block, its RPC block time
was unchanged over approximately 18 minutes. The rejected packets' estimated
source ages ranged from **36.559149 to 1,086.778746 seconds** at original derivation.
Their receipt ages were only **0.572314 to 1.023965 seconds**. Native acceptance
followed the final receipt by **0.190813 to 0.373870 seconds** for those packets.

The source-time failure therefore already existed before native readback;
slow native retention is not an explanation for those 36 original rejections.
The timestamp is the RPC `getBlockTime` estimate for the exact block ID carried
by Jupiter, **not a verified Jupiter price-publication timestamp**. These
originals do not distinguish an old selected reference from indexing/cache
behavior or contemporaneous chain/provider conditions. A provider-specific
root cause remains unproved.

The separate incomplete capture on December 3 at 14:57:48 UTC retained the safe
`invalid_or_unavailable_record` diagnostic for Jupiter and no valid capsules.
It does not establish an HTTP 429, quota exhaustion or a particular outage.

Keep both existing limits: **receipt age strictly below 5 seconds** and
**estimated source-age upper bound at most 30 seconds**. Do not widen either
limit to turn these samples into eligible observations. No missing minute,
first-read clock or observation timestamp was fabricated during analysis.

Current official Jupiter documentation says Price V3 updates follow swap activity
rather than a fixed cadence. Its block reference indicates where a price was
computed; `createdAt` is token creation time. Our30-second gate is a conservative
source-reference policy, not a Jupiter freshness SLA. The documented endpoint
remains `GET https://api.jup.ag/price/v3`; it has no historical-range parameter.
Add bounded gateway-request-ID and nullable/missing-result diagnostics before
changing providers. A historical warmup profile requires separate point-in-time,
bar/revision and availability research; it must not backfill this pilot's gaps.
[Price V3 FAQ](https://developers.jup.ag/docs/price/index.md) ·
[Current OpenAPI](https://developers.jup.ag/docs/openapi-spec/price/v3/price.yaml) ·
[Gateway diagnostics](https://developers.jup.ag/docs/portal/responses.md).

## Why the terminal stop is consistent with the operating policy

The maintained service checks recovery headroom before each collection:

| Accounted-byte allowance | Bytes |
| --- | ---: |
| Full-replay policy | 134,217,728 |
| Reserved maximum next iteration | 28,839,936 |
| Reserved terminal allocation | 3,145,728 |
| Maximum pre-collection accounted total | **102,232,064** |

The closed run has 103,028,955 accounted bytes. Subtracting its exact closing
control/fence allocation (1,536), prepared terminal allocation (316,141), and
final journal-entry allocation (236,988) gives **102,474,290 bytes before closing**.
That is **242,226 bytes above the 102,232,064-byte collection cutoff**.
The frozen head is 422; the final cached Stop is original 423. Its 236,476-byte
wire hash matches the retained rescue hash. The 315,629-byte prepared bundle and
rescue originals were exported with unchanged terminal snapshot checks.

The planned byte-headroom guard condition was therefore met. This explains a
safe terminal stop without requiring an application crash or a failed cold
replay. However, several code paths share the `recovery` reason; accounting alone
does not prove the exclusive call site or exclude a coincident operational error.
Full original replay now resolves the economic questions above. The 1GiB native cap, 1,024-entry replay bound and
December 8 credential expiry are separate from this earlier byte-headroom limit.

## Forensic collection is separate from worker operation

The initial bounded read-only export retained all source/artifact originals and
only the first 14 economic originals before an unidentified suppressed failure.
Its original partial database and failure receipt were preserved. A separately
recorded resume fetched 6,947,973 bytes, retaining 43 additional complete entries
(6,816,901 bytes) before encountering **HTTP 429 from
the Supabase Management control plane**. Those forensic export attempts remain
incomplete; their receipts are not qualification evidence.

The next revision paces request starts and fetches each remaining sub-256-KiB
journal original in one request. Supabase documents Management API limits per
user, project/organization scope and endpoint; those control-plane limits are
separate from the app's Data API and the trading providers.
[Official Management API rate-limit documentation](https://supabase.com/docs/reference/api/introduction#rate-limits).

That December 9 control-plane429 is distinct from the bot's December 2–3 provider
observations and must not be reported as a Jupiter/Helius trading-provider429.
Subsequent export/replay phases must retain their own limits and completion
receipts rather than rewriting either earlier result.

The paced attempt completed with all **100,010,546 raw original bytes** verified
against unchanged metadata/wire roots. It reused 40,567,036 cached bytes and
retrieved 59,443,510 new bytes in 406 total remote requests. Both partial databases
and failure receipts remain preserved. A late unlaunched pacing preflight edit
was recorded separately; the actual executed 2b527305 source is frozen by hash.

The complete offline replay passed the unchanged shared 900-second/128-MiB/
1,024-entry/4,096-page policy: **423 entries, 210 pages,100,564,091 charged wire
bytes, 348.462 seconds and 139,788,288 bytes peak host RSS**, with no exhausted
limit. Charged bytes include separate terminal/rescue reads and repeated seals.
Peer review identified one additional 7,287-byte binding-selection packet read
before the budgeted restoration. The conservative total is therefore 100,571,378
original-wire bytes, still below 128 MiB. This addendum preserves the executed
receipt and its reported counter rather than rewriting its measurements.
This is an uncapped macOSarm64 forensic process using archived authenticated
originals; it does not prove Railway Linux0.5-vCPU/500-MB restart latency,
transport buffers, uninterrupted collection or a hosted memory quota result.

The source timeline and packet-age analysis completed from the complete
source tables while economic export/replay was still incomplete. A separate
terminal export read 552,105 bytes in 13 SELECT queries and confirmed the closed
snapshot remained unchanged. The isolated Python 3.12.14 audit runtime passed
hash-required dependency installation/import checks under network denial;
this is tooling evidence, not worker CPU/memory or recovery acceptance.

## Corrections and next verification

The prepared dashboard change labels **consecutive minutes with accepted source
data**, explains the 915-minute complete-history requirement, distinguishes
already-seeded candidates from a recent streak, and describes recovery-time
verification. It explains that missing/late minutes restart the streak without
deleting saved records. Recovery-close wording is neutral about which safety
check fired. The scoped dashboard/API tests passed 25 cases locally, with
TypeScript and targeted lint checks passing; release acceptance is separate.

All 501 frontend tests now pass. Four new actual-service admission regressions
cover102,232,064-byte equality versus one byte above, the economic-entry boundary,
idempotent original Stop retention and native-capacity/expiry precedence. The
25 focused Python checks and14 discovery/sharding guards pass; actual discovery
retains all prior occurrences/skips and adds exactly four ordinary cases. New-head
CI and exact Vercel release verification are tracked separately in the PR.

A fresh release advisory scan also required updating the existing scoped
TypeScript-ESTree development override from minimatch 11.0.5 to 11.0.10. Only one
lock node changed. That patch clears four current maintainer advisory ranges;
full and production guards return zero findings with no accepted exceptions.
Full ESLint passes with zero errors and 39 existing warnings. Worker dependencies,
production behavior and advisory policy are unchanged.

Next priorities are fresh dedicated provider credentials, a bounded continuation
design that outlives the full-prefix cutoff, target-quota seeded/held recovery,
and durable owner history after finite writer expiry. Keep the expired terminal
run closed. Another pilot needs a measured operating duration and retained-data
budget rather than repeated unexamined warmup. An offline memory revision,
historical-data policy research and equal-budget strategy comparisons can proceed
in parallel with that operating design.

The source-only native-client checkpoint remains **unshipped**: its fresh host
cold-client peak was 563,986,432 bytes, above the 500,000,000-byte worker limit,
even after removing the whole-prefix oracle. It does not include the joined
kernel/economic tail. Low-memory codec/client work must preserve native
certification, original clocks, strict bounds and minute continuity; faster
checkpoints alone do not change the current full-prefix operating cutoff.

See [closing/recovery policy](PAPER-V18-CLOSING-AND-RECOVERY-2026-11-30.md) and
[capacity evidence](services/vonneumann/PAPER-CAPACITY-BOUNDS-2026-11-30.md).
Private original payloads, credentials and configuration remain in ignored
owner-scoped evidence files; this report publishes only safe derived metadata.
