# Paper closing, operating bounds and recovery — November 30, 2026

**December 9 update:** the first real production evaluation/replacement and a
following-generation decision are verified through full original replay. Native
Stop 423 preserved eight accounts and two held positions. The run is terminal,
with expired authority; its planned byte-headroom condition was met. Hosted
recovery and continuous operation remain open. [Current postmortem](PAPER-PILOT-POSTMORTEM-2026-12-09.md).
Earlier active-pilot descriptions below are dated checkpoints.

## Released protocol 18 and remaining operating acceptance

PR122 is merged as `cb7a56e4a1a17ca7b80e2853e283e77a6b7c0750`, with the same
tree as reviewed `080b113c03a00b398af3316a8323f7c7f7ab6e71`. All eight jobs in
[CI run 46591208132](https://github.com/TOOTRJ/TheDashboard/actions/runs/46591208132)
passed. Vercel production passed for that implementation merge; the later
documentation-only PR124 deployment is verified READY on the canonical alias. Protocol 18 is
installed in the verified Dashboard Supabase project with base 16/forward 17 and
RPC OID/ACL preserved. The service's 0.5-vCPU/500,000,000-byte profile and a new
same-source closed-v6 rollback (`39dfbb1e…`) are accepted.

Railway paper deployment `60748965-98e6-45c2-80b0-d87f3718b8ba` passed idle
acceptance at 07:29:43 UTC on December 1. It is the sole active deployment, with
the exact 27-variable snapshot, reviewed source, UID 10001 and CPython 3.12.14.
Fresh run `730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5` retains head 0 and zero economic,
source, artifact, control and rejection rows at that checkpoint. Its finite
login expires December 8 at 07:22:01 UTC (00:22:01 MST), without automatic renewal.
All nine public HTTPS checks and two 60-second idle resource samples pass.
The subsequent owner canary and stopped pre-seed recovery are accepted on
December 2 MST: 3 sources, 3 marks, 2 controls, head 0, 47,874 accounted bytes,
zero economic entries/rejections, and unchanged native originals/27 variables
after a verified process replacement. Public-parser replay corroborates the
user-reported 2 warmup minutes. The refreshed stopped/no-error view is
user-reported; start Worker phase and HTTP responses were not captured.
The qualifying baseline was saved at 20:55:11 UTC while stopped.

**Active warmup checkpoint — December 2 at 22:11:25 UTC.** New native Start
`1bdd36ad-a5c7-41de-927d-10d98ef68abf` (control sequence 9) was accepted at
21:59:35.141955 UTC / 14:59:35 MST. The user reported warming up, 6 of 915;
HTTP status/browser request ID were not captured. Independent replay found
27 sources/27 mark recipes including three canary originals, 24 rolling marks,
13 observed minutes, no gap, three controls and head 0/open at 419,074 accounted
bytes. No new Stop, entries, rejections or first-generation qualification is
present. Hourly read-only monitoring is limited to 20 checks and issues no worker
controls. Seeded/held-state recovery, sustained operating measurements and
genuine 915+60-minute qualification remain pending. [Current release receipt](RELEASE-PR122-ACCEPTANCE-2026-12-01.md).

The historical PR121 November 20 pilot login
expired on November 27 and was closed on November 30 after exact project,
original role and zero-session checks. Its head 0, two sources, one mark, two
controls, 16,477 raw wire bytes and original Stop remain unchanged. No history
was deleted or transferred. The earlier initialized run remains retained too.

## Native closing and a fitting Stop at every new economic head

Every ordinary economic admission includes a genuine conditional Stop prepared
against that proposed after-state before dispatch. The Stop must fit the native
512-KiB entry bound. If it cannot be prepared or fit, the economic candidate is
not dispatched; closing can use the previous head's retained Stop.

The native transaction atomically stores the ordinary entry, its immutable
rescue SHA and the latest derived rescue bytes. UUIDv4 ordinary identities and
head-bound deterministic UUIDv8 rescue identities are separate. Later cache
replacement can reclaim only the superseded derived cache, never original
economic/source/history rows. An old append retry must still match its original
rescue hash after the current cache has advanced.

Closing is one-way: `open → closing → prepared → applied`. It freezes the CAS
head and bars all new ordinary source, recipe, control and economic writes.
Exact existing originals remain readable. A lost reply permits original-scope
readback, not an automatic replacement request. A negative resolution is valid
only with the authenticated permanent fence, exact original bytes and matching
protocol/body/scope proof. Generic missing readback does not prove exclusion.

Initialized closure uses **one exact cached Stop**. It independently replays that
original against the verified frozen prefix before publishing the applied state.
Original-bearing native inserts require a returned row; the terminal row must
match the exact intended scope, identity, sequence, hash and bytes. The service
also independently fetches every terminal original before publishing `stopped`,
including during cold or remote-prefix recovery. Applied metadata and a matching
head alone cannot substitute for the retained entry. Missing, changed, failed or
cancelled readback preserves the original pending intent, bundle and submission
latches. A stable ahead-head with no original cannot spin into a successful
recovery. Functional journal-fault regressions cover these application outcomes;
no privileged schema-fault experiment is claimed as executed.
Head-zero terminal closure uses an empty bundle. An ordinary pre-seeding owner
Stop remains resumable only when no permanent closing intent is outstanding.
Legacy initialized heads without a rescue remain readable but cannot resume.

The Stop retains cash and open positions. It does not liquidate at an invented
price. Genuine history gaps and risk halts close the run with their actual
reason, preserving risk evidence and aborted, selection-ineligible assessments.

### Conditional preparation time and actual control time

The model Stop is prepared with a genuine process clock **before its economic
head is admitted**. A later owner/capacity/deadline/gap/risk closing intent has
its separate native control/fence timestamp. Closing appends the same prepared
Stop, which can therefore carry an earlier model event time. It does not claim
that the owner requested Stop at that earlier time. A restart does not create a
new source epoch, price, Stop clock or rollover to complete that cached Stop.

## Logical budget and actual operating limits

Native accounting includes payloads, fixed row charges, controls, closing
metadata, prepared terminal bytes and the latest rescue slot. Cache replacement
uses the exact size delta. The 1-GiB logical limit retains a separate 3-MiB
terminal partition. The independently derived maximum closing allocation,
including the latest cache, is 2,451,648 bytes; it fits that partition.

Before provider I/O, the service requires enough normal space for an entire
bounded collection/economic iteration: 28,839,936 bytes. It also closes before
the retained prefix can exceed the selected recovery envelope. Native admission
under the run lock remains authoritative if another operation wins a race.

Logical charges are not a PostgreSQL/WAL/index/TOAST billing guarantee. Fresh
authorized metadata measured the Dashboard database at 122,293,395 bytes and
the paper schema at 18,587,648 physical bytes. Its allocated disk is 8 GB gp3;
that allocation does not establish the organization's database-size entitlement.
Measure aggregate growth and actual headroom during the pilot. Do not add
TOAST twice when reporting table size, and do not infer seven days of capacity
from a seven-day credential.

The accepted worker profile is one 0.5-vCPU / 500,000,000-byte replica, within the
approved $20/month pilot design ceiling. At current container prices, full-month
CPU/RAM use at those caps plans at about $15 before egress, taxes and unrelated
account use. This is a project-only resource change, not a subscription,
billing, shared-account or additional-environment change. Actual resource use
and source/SQL latency remain hosted measurements. [Capacity evidence](services/vonneumann/PAPER-CAPACITY-BOUNDS-2026-11-30.md).

## Recovery implementation and remaining continuity work

Recovery verifies original native packets/receipts/seals and replays the actual
kernel. The policy is 900 seconds, 128 MiB of fetched wires, 1,024 economic
journal entries and 4,096 pages. It yields between owned work, keeps
health/status/Stop available,
and exposes operator-required state if a complete verified prefix is unavailable.
It never publishes a partial model as recovered. Advanced remote prefixes also
require a separate read-only provenance check that preserves live pending work.

These limits are bounded operating policy, not proof that all admitted prefixes
recover without a missing minute on Railway. Actual dense-fixture replay of
481 entries used 181.52 CPU seconds before real source/SQL work. A genuine gap
cannot be filled by changing clocks or requesting retrospective prices.

The 1,024-entry limit applies to economic journal entries, not warmup source
observations. At the intended 30-second cadence, 915 warmup minutes can retain
about 1,830 source observations plus seals/recipes while the economic head stays 0
until bootstrap. Sources still consume the shared byte/page/storage budgets.
The dense post-bootstrap economic growth measurement must not be projected over
warmup. Actual whole-window qualification fit at production cadence is unproved.

Fast authenticated checkpoint and source-cache continuation remain separate,
unshipped research. The isolated native 19/HMAC proposal now has a cash-only
joined source/kernel/tail proof using an explicitly synthetic clock; it is not
canonical production or actual 15-hour collection. Actual production two-samples/
minute fit under 8 MiB, decoded/RSS bounds, held-state joins, cumulative source-tail
budgets, key lifecycle and hosted recovery remain unproved. No checkpoint import,
pickle or state-mirror cast is enabled by this protocol 18 release.

## Local evidence and ordered production acceptance

- The current rescue/native suite passes 27 cases, including actual eight-held
  prefixes, immutable hash pairs, cache-update atomic rollback, one-original
  Stop, both run-lock orders, exact accounting, nullable-row refusal, migration
  OID/ACL/history preservation, finite same-OID renewal and expired-role refusal.
  The earlier 22-case two-entry design was superseded before installation.
- Focused native transport and operator suites pass 17 and 20 cases. The operator
  checks include an actually relocated checkout; native CI fixtures bind only
  their imported test operator to that checkout, preserving the production
  operator's exact macOS project boundary. Capacity
  has 12 unit and two actual PostgreSQL physical-storage cases. Service tests
  cover genuine gaps, risk/restart, unresolved closing and owned cleanup.
- The composed frontend passes 498 cases. Status distinguishes resumable warmup
  Stop from permanent closing, preserves original retries and owner isolation,
  reports the paper data budget, and calls the displayed epoch a search epoch.
- An actual hosted ordinary shard used 1,377 of its 1,500-second phase limit.
  The complete 21-case protocol-18 service module moves to ordinary shard 1;
  every test, original repetition and existing deadline is retained. The real
  discovery Counter and all unrelated assignments are checked independently.
  All eight final-head jobs now pass: 2,284 ordinary and 754 native cases executed,
  with ten allowlisted optional measurements unexecuted and zero required-opt-in
  or unexpected skips. All 19 closing and eight renewal cases passed. The actual
  discovery partition retains 3,048 occurrences and 54 original repeats; 14 focused
  partition guards pass. These checks do not establish long-window operation.
- Public health adds a bounded boot-time fingerprint of public runtime source,
  UID, Python version and process nonce. It reads no environment values. This is
  a source observation, not remote attestation or proof of model acceptance.

The production order is:

1. **Accepted:** all eight exact-head jobs, reviewed merge, exact Vercel release
   and fresh GitHub/Supabase/Railway target identity checks.
2. **Accepted:** forward 18 installed with old bound roles closed/session-free,
   base 16/17 and RPC OID/ACL preserved. Unknown outcomes still reconcile the same
   original; installation is not authority to trade.
3. **Accepted:** a new same-source closed-v6 rollback with exactly eight public
   values on the existing service. Historical removed `04c` remains ineligible.
4. **Idle accepted; canary pending:** the new finite run and paper deployment
   retain the exact scoped variables and reviewed source. Nine public checks and
   early idle resource samples pass. Finish actual owner Start→sample→Stop/native
   originals and same-image recovery before supervised collection. A build,
   health check or idle status is insufficient.
5. Observe at least 915 qualifying warmup minutes plus a full 60-minute common
   evaluation (at least 975 minutes, plus alignment/gaps). Verify the first
   replacement and following generation, cash/holdings, lineage and history.
   Record gaps, latency, bytes, quota, CPU/RAM and physical growth. Stop at the
   admitted limit rather than declaring indefinite operation.
6. Complete and accept the checkpoint/source-cache and unattended continuity
   work separately. No offline fixture substitutes for the real qualifying run.

Rollback closes the worker and its new login and retains all original evidence.
It does not restore an older unsafe writer body against protocol 18. Keep the
two EMA genes. Live funding, signing, swaps and activation remain outside scope.
