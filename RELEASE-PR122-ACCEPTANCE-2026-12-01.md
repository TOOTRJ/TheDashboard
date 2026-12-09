# PR122 paper closing and capacity release — December 1, 2026

**Later acceptance, December 9:** full replay of the subsequent production run
verifies a complete first evaluation/replacement and a following-generation
decision. The run is now terminal with expired authority. See the
[postmortem](PAPER-PILOT-POSTMORTEM-2026-12-09.md) for current evidence and remaining
operating gates; this document retains the original release chronology.

This records the production release of the maintained protocol-18 paper path.
It distinguishes deployment acceptance from the owner-control canary, actual
qualifying collection, and the separately unshipped checkpoint experiments.
No wallet funding, signing, transaction broadcast or live trading is included.

## Reviewed source and CI

[PR122](https://github.com/TOOTRJ/TheDashboard/pull/122) merged at
07:06:29 UTC as `cb7a56e4a1a17ca7b80e2853e283e77a6b7c0750`.
Its reviewed head is `080b113c03a00b398af3316a8323f7c7f7ab6e71`;
both have Git tree `a324f8902653c653e971ba303ce18917b0d6285a`.
The repository identity was verified as `TOOTRJ/TheDashboard`, immutable
repository ID `1141090963`, before merge. No direct push to main was used.

All eight jobs of [exact-head CI run 46591208132](https://github.com/TOOTRJ/TheDashboard/actions/runs/46591208132)
completed successfully. Ordinary suites executed 2,284 cases. Native suites
executed 754 of 764 reported cases; the ten unexecuted cases are the explicit
optional measurements, with zero unexpected or required-opt-in skips. All
19 native closing cases and eight native renewal cases executed and passed.
All original native test repetitions and current job deadlines were preserved.
The complete-module shard balancing changes scheduling, not acceptance criteria.

The obsolete withdrawn-advisory exception is removed. The development
`cross-spawn` lock entry is upgraded to 7.1.2. Final full and production advisory
gates report zero findings and no accepted exceptions. The historical policy
fixtures remain available for regression coverage.

## Exact production targets

| Provider | Authorized target | Immutable identity |
| --- | --- | --- |
| Vercel | `the-dashboard`, owner `orderoftheredjester` | project `prj_wFUe9k9USVreOQcmQKNWRAVsx5fH`; team `team_8iNNxiNjrOseD4gdSCHkQEzF` |
| Supabase | `The Dashboard`, organization `Valentine Jester` | project `fxpxsciltakyypunglzr`; organization `cqfnnaunmupdyobkyqfo` |
| Railway | `The Dashboard Worker`, workspace `Red Jester's Projects` | project `38facb49-4de9-4d66-85aa-2861e0306dcf`; workspace `f3fcd4b2-e424-4c6b-ac33-91196ccc96e1` |
| Railway runtime | `production` / `dashboard-paper-worker` | environment `9bbe52c6-2305-467a-bf39-8d5e1a98e4e4`; service `8e78ad4b-1d8f-43e7-898a-3882ac5053d7` |

These identities were checked before their corresponding remote operations.
Shared logins, other projects, account billing and organization-wide settings
were not changed. The personal production-only process remains in force:
reviewed PR, exact-head checks, merge, production verification; branch previews
remain disabled.

## Frontend accepted

At the PR122 release checkpoint, Vercel production deployment
`dpl_AXYfH4vTUS4fpnsffJy5o6Ut81g8` was READY on the exact merge commit above.
The canonical [Dashboard](https://the-dashboard-chi.vercel.app) alias resolved
to that deployment.
At that release checkpoint, anonymous `/login` returned 200 HTML, `/probes`
redirected to the same-origin login, and `/api/v1/test?limit=1` refused with
401 JSON. These anonymous checks do not establish signed-in owner controls or
economic correctness.

The subsequent documentation-only [PR123](https://github.com/TOOTRJ/TheDashboard/pull/123)
merged as `5c8a0a46a7752131ab721aa047bea034b5926609`. Its Vercel deployment
`dpl_EUg84fEoXdnxUy4MKi1QvTWZ2RY9` is READY and resolved through the canonical
alias; the same three anonymous checks passed at 07:56:25 UTC on December 1.
This follow-up changes nine Markdown files and does not change the PR122 worker,
protocol or application code. PR123's new-head SQL3 job failed while preparing
the pinned PostgREST fixture image, before running SQL tests; its merge record
retains that failure and Markdown-only validation. No all-eight new-head CI pass
is claimed for PR123. PR122's implementation CI above remains its accepted evidence.

## Forward database migration accepted

Migration `20261130010000_vonneumann_paper_v6_closing.sql` is installed and
verified as protocol 18. Its 34,709-byte migration has SHA256
`3fd7e5de2a79b518be273bc06a482f78dc10c5c920d6b410eea7197d0cc6cd1c`.
The installed RPC body SHA256 is
`68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a`;
RPC OID `86128` is preserved. Source migrations 16 and 17 remain unchanged.

Independent read-only before/after captures matched all retained-original
counts and digests: 1,983 artifacts, 2,019 sources, six controls, two entries,
zero rejections, three bindings and two run heads. Only intended accounting
and protocol/cache fields are excluded from that comparison. New pilot binding
issuance occurs after this preservation check and is a separate authorized
change. No original history was deleted or assigned to another account.

The old expired November-20 pilot login is closed, password-cleared and
session-free. Its run `f917c736-8687-46bc-9756-8e353346cb04` remains retained.
A superseded, uninstalled migration draft was retained byte for byte as a
private historical preparation; only the final migration hash above was applied.

## Worker release and finite pilot

The immutable worker export has 144 files / 2,114,945 bytes and manifest SHA256
`ede1dfdf6a5a6357f003324afb3002230e7b34bf96da23e9142c67735cee545c`.
The public runtime observation covers 142 files / 2,113,754 bytes with SHA256
`50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb`.
This is a source observation, not remote image attestation.

The new compatible closed rollback deployment
`39dfbb1e-5876-4661-a1e2-05a7e0ec2cbb` was accepted as SUCCESS and the sole
active deployment before the paper upload. Its exact snapshot contains eight
public configuration values and no database/provider credentials. Nine
anonymous public HTTPS checks passed, including health source/UID/Python,
401 owner-route refusals, 403 foreign-origin refusal, disabled documentation
and legacy routes, and `Cache-Control: no-store` throughout.

The service limits are verified as 0.5 vCPU and 500,000,000 bytes RAM. The first
CPU-only API update unexpectedly reset memory to the platform default; release
stopped on readback. A separately recorded compensation explicitly supplied
both approved limits and verified that no other service settings changed.
Future limit changes must specify both fields. The $20/month pilot ceiling is
a design budget; these resource limits are not an account-wide spending cap.

The fresh finite pilot is owner-bound to `theorderoftheredjester@gmail.com`,
owner UUID `51406818-2224-4300-91ff-83fe73af40bd`, run
`730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5`, role OID `90273`. Its initial deadline
is **December 8, 2026 at 07:22:01.062721 UTC**. Exact owner/run binding, role OID,
deadline, two-connection limit, restricted attributes, no memberships, RPC-only
access and absence of direct table/column permissions passed. No password or
private original is included in this receipt.

The paper configuration has 27 values. Exactly the five fresh run/login/password/
market-epoch/principal-binding values differ from the previous paper snapshot;
the other 22 values are byte-identical. Its deployment
`60748965-98e6-45c2-80b0-d87f3718b8ba` was accepted at **07:29:43 UTC** as
SUCCESS, the sole active deployment, with the exact 27-value snapshot and the
closed rollback still available. The distinct paper process instance is
`f27aec5a-10ee-4baa-ad6a-c5922b6d8617`; source, UID and Python match the accepted
closed stage. The new run has zero sources, artifacts, entries, rejections or
controls, head zero and no closing/rescue state. The owner canary baseline is
saved. The worker is idle; owner controls and qualifying collection are not
established by this deployment acceptance.

At 07:30:11 UTC, the paper deployment also passed all nine anonymous HTTPS
boundary checks with its exact runtime instance/source, UID and Python. The
same source was deployed in the closed and paper stages; credentials enter only
through the reviewed service variables.

A bounded resource read identified the exact new paper deployment as latest
SUCCESS and obtained both CPU/RAM usage and their matching limit series. Two
60-second-average samples at 07:28/07:29 UTC had maximum CPU usage
0.0335615167 vCPU against 0.5 (6.7123%) and memory 0.067596288 GB against the
reported 0.49999872-GB limit (13.5193%). These are startup/idle samples, not
active collection, evolution, replay, peak RSS or full-month cost acceptance.

## Owner canary and stopped pre-seed recovery — December 2, 2026

The actual native owner controls are Start
`90b91c33-b3b3-487e-b32e-f045e5606621` at sequence 7, accepted December 2 at
04:11:51.741806 UTC, and Stop `6b832049-c3a2-48a5-a6ba-bd7dcc2b87c5` at sequence 8,
accepted at 04:12:55.675638 UTC. These were December 1 at 21:11/21:12 MST.
The settled same-run prefix contains **3 complete sources, 3 marks, 2 controls,
head 0 and 47,874 accounted bytes**, with zero economic entries/rejections.
Independent public-parser/source restoration corroborates **2 observed warmup
minutes out of 915**. The user reported that progress and a stopped view; the
start Worker phase and browser HTTP statuses/request IDs were not captured.
Native original IDs are independently correlated evidence, not observed HTTP 202
responses. No full warmup or economic evaluation was completed.

A deliberate restart retained deployment
`60748965-98e6-45c2-80b0-d87f3718b8ba` and produced process instance
`b7633c3a-56d2-4f05-b81d-7c8b7db0cfa2`. Fresh readback at **20:52:59 UTC on
December 2** verified the same source/runtime identity, unchanged native prefix
and all 27 service variables. The user explicitly confirmed the refreshed
same-run Dashboard showed stopped, 2 of 915, with no error or verification banner
reported. This owner-status evidence is **user-reported UI**, with HTTP status
and request ID retained as null. A separate stopped pre-seed recovery receipt
was accepted at **20:55:03 UTC** (13:55 MST).

The actual qualifying-pilot baseline was saved at **20:55:11 UTC**, retaining
2 controls, 3 sources, 3 marks and economic head 0. **At this checkpoint the
worker is stopped awaiting a new original supervised Start.** The acceptance
scope is head-zero source/control preservation; it does not establish seeded or
held-state recovery, sustained collection, uninterrupted qualifying minutes,
replacement or checkpoint continuity. The earlier two-minute canary is not
uninterrupted qualifying progress across the intervening gap. Protocol 18,
finite role expiry and the NEVER automatic restart policy are unchanged.

## Supervised active warmup checkpoint — December 2, 2026

After the saved stopped baseline, native Start
`1bdd36ad-a5c7-41de-927d-10d98ef68abf` was accepted at control sequence 9 on
**December 2 at 21:59:35.141955 UTC (14:59:35 MST)**. The owner/run, deployment
and maintained protocol 18 are unchanged. The user explicitly reported
**Worker: warming up, 6 of 915**. That phase and counter are user-reported UI
evidence; HTTP status and browser request ID were not captured. The reported
six-minute counter is retained separately from the known-phase evidence record.

The first full original-prefix replay at **22:04:58 UTC** found 14 total sources
and 14 artifacts, including the three canary originals, 11 rolling marks and
6 observed minutes; head 0/open accounted for 218,284 bytes with zero entries or
rejections. Later UI-correlated full replay at **22:11:25 UTC** found **27 sources,
27 mark recipes, 24 rolling marks and 13 observed minutes**, with no history gap.
Totals include the three retained canary sources/recipes. There are **3 controls,
head 0/open, 419,074 accounted bytes, no new Stop, zero entries/rejections and no
first-generation qualification**. No provider recollection or worker control was
needed for these observer replays. These are dated early warmup snapshots, not
a completed qualifying window or production-density resource acceptance.

The user explicitly requested an hourly read-only heartbeat; it is created with
a maximum of 20 checks, stays quiet during normal warmup, and stops on
qualification or a problem. It does not issue worker controls. The 975-minute
elapsed lower bound from the new Start is **December 3 at 14:14:35 UTC / 07:14:35
MST**, before alignment, gaps or scheduling; it is not a completion forecast.
The earlier stopped canary does not fill the intervening gap.

## PR124 documentation deployment verification — December 2, 2026

The documentation-only PR124 merge is
`3c40f44e1c13c7f0129880bc9076f8d18c4d7ad2`. At **22:10:32 UTC**, exact Vercel
team/project/repository metadata identified production
`dpl_2dJtYQ8nqffxFqTnZQqLG2fjqAzz` as READY from that main source, and the
canonical Dashboard alias resolved to the same immutable deployment ID.
At **22:10:57 UTC**, anonymous login200 HTML, probes307 to same-origin login,
and API401 JSON all passed without cookies or authorization. The dedicated
Dashboard auth file was verified owned/regular/0600 with one hard link; each CLI
child used file storage, the reviewed Keychain-blocking guard and disabled
telemetry/debug. The configuration hash was unchanged during the successful
reads. This documentation release does not change worker source/protocol or
replace PR122's accepted implementation CI with a new all-eight test claim.

## Remaining acceptance gates

1. Supervise the active warmup and its original source/clock progress, native
   control prefix, finite authority and operating limits. Preserve the exact
   run/source and original evidence; user-reported UI is not captured HTTP proof.
2. Complete the qualifying run. Require 915 genuine
   qualifying warmup minutes, the full 60-minute common evaluation, first
   replacement and following generation. Verify assessments, holdings, costs,
   lineage and dashboard history. Gaps/alignment can lengthen the minimum 975
   minutes. Synthetic fixture time does not count.
3. Measure actual current-deployment CPU/RAM, provider/native latency, source
   continuity, logical and physical storage, replay behavior and cost. The
   maintained 900-second / 128-MiB / 1,024-entry / 4,096-page full-recovery limits
   remain safety bounds rather than a checkpoint or a success guarantee.
4. Finish reviewed checkpoint/source-cache continuity separately. Existing
   experiments are not in the maintained runtime or installed protocol. The
   one-sample/minute checkpoint size measurement does not prove the production
   two-samples/minute profile fits; held-position, risk/Stop, key-loss and
   uncertain-install composition plus actual hosted restart remain open.

The 1,024-entry limit counts economic journal entries, not source observations.
Warmup can retain roughly 1,830 observations at the intended 30-second cadence
before creating an economic model. The 120-observation economic measurement
spans only 59 minutes 30 seconds; it must neither be called a complete hour nor
be projected across warmup. Existing source and economic measurements suggest
the first qualification may fit the current budget, but a composed production-
density trace has not established that result. Following-generation acceptance
also does not imply indefinite operation. Checkpoints improve recovery cost;
they do not reduce retained-original storage or remove the need for a reviewed
retention/succession policy.

The worker retains its NEVER restart policy. Two EMA genes remain the search
space. Neither this release nor the experiments authorize unattended operation,
profit claims or live trading. See [current backlog](TODO.md),
[maintained mechanism](PAPER-V18-CLOSING-AND-RECOVERY-2026-11-30.md) and
[capacity evidence](services/vonneumann/PAPER-CAPACITY-BOUNDS-2026-11-30.md).
