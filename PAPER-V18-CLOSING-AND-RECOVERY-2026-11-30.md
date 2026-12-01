# Paper closing, operating bounds and recovery — November 30, 2026

## Candidate scope and release gate

This is the prepared protocol-18 implementation, pending composed CI, reviewed
merge, exact-target migration/deployment and hosted acceptance. It is not a
record of a completed production evaluation or unattended continuity.

The verified production baseline remains PR121. Its November 20 pilot login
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

The planned worker profile is one 0.5-vCPU / 500,000,000-byte replica, within the
approved $20/month pilot design ceiling. At current container prices, full-month
CPU/RAM use at those caps plans at about $15 before egress, taxes and unrelated
account use. This is a project-only resource change, not a subscription,
billing, shared-account or additional-environment change. Actual resource use
and source/SQL latency remain hosted measurements. [Capacity evidence](services/vonneumann/PAPER-CAPACITY-BOUNDS-2026-11-30.md).

## Recovery implementation and remaining continuity work

Recovery verifies original native packets/receipts/seals and replays the actual
kernel. The policy is 900 seconds, 128 MiB of fetched wires, 1,024 entries and
4,096 pages. It yields between owned work, keeps health/status/Stop available,
and exposes operator-required state if a complete verified prefix is unavailable.
It never publishes a partial model as recovered. Advanced remote prefixes also
require a separate read-only provenance check that preserves live pending work.

These limits are bounded operating policy, not proof that all admitted prefixes
recover without a missing minute on Railway. Actual dense-fixture replay of
481 entries used 181.52 CPU seconds before real source/SQL work. A genuine gap
cannot be filled by changing clocks or requesting retrospective prices.

Fast authenticated checkpoint and source-cache continuation remain separate,
uncompleted work. A candidate trusted-issuer/HMAC design needs an exact whitelist
inverse and re-encoding proof for GA/RNG/cohort/ledger/history state, native
head/tail binding, original source authority and safe key-loss behavior. No
checkpoint import, pickle, or state-mirror cast is enabled by this release.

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
  The corrected source still requires all eight actual CI jobs to pass.
- Public health adds a bounded boot-time fingerprint of public runtime source,
  UID, Python version and process nonce. It reads no environment values. This is
  a source observation, not remote attestation or proof of model acceptance.

The production order is:

1. Accept all eight actual CI jobs on the final source, review/merge that tree,
   and verify the exact Vercel, Supabase and Railway targets again.
2. Prepare and apply the forward migration with all old bound roles `NOLOGIN`
   and zero old sessions. Preserve base migrations 16/17, RPC OID/ACL and exact
   source/history receipts. Unknown outcomes reconcile the same original.
3. Accept a **new same-source closed-v6 rollback deployment** on the existing
   Railway service. The historical `04c` deployment is removed and ineligible;
   it cannot serve as the rollback. The new closed profile uses the exact eight
   public service values and no provider/native/admin/management credentials.
4. Issue a distinct, finite owner-bound pilot; deploy the same reviewed source
   with its exact scoped credentials and unchanged provider values. Verify source,
   runtime, configuration, rollback, auth/origin/no-store and actual owner controls.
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
