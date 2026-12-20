# Cooperative recovery correction — December 19, 2026 MST

This is a local implementation and validation record, separate from hosted
acceptance. The approved replacement Railway resource trial has finished and
failed its independent 900-second child deadline at 352 of 423 originals. Its
eight receipts and the first interrupted attempt remain preserved. No third
private replay, worker deployment, native authority or Start follows from this
correction.

[Actual target result](supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json) ·
[Detailed observations](services/vonneumann/research/paper18-hosted-quota-20261216/HOSTED-ATTEMPT02-NEGATIVE-DIAGNOSTIC.md).

## Resulting behavior

Recovery can schedule health, status and owner controls during actual inner
validation work. Shared generators perform the original JSON/numeric checks,
source record and anchor checks, history reconstruction, candidate construction
and independent economic replay. Existing synchronous constructors drain the
same generators. The asynchronous driver checks the caller's same cumulative
budget before and after work; it does not reset the clock or charge reads twice.
Cancellation closes the owned generator chain. A failed or cancelled recovering
runtime stays unusable, and the service does not publish its partial projection.

Source restoration uses the exact scope-bound reader already held by the
runtime. Completed proofs retain bounded current dependencies rather than every
decoded mark indefinitely. Immutable input wires and detached, validated values
prevent changes during a scheduling pause from poisoning subsequent history or
recipe construction. Native source packets, receipts, seals, timestamps,
predecessors, overlaps and exact hashes remain required. Cache reuse is not
substituted for native source authentication.

Economic replay preserves the two independent model reconstructions and the
operation ledger's cash, positions, reserves, allocations, history and acquisition
epoch checks. Inputs and typed engine/cohort state are detached before yielding;
exact original and owned ledger preimages are checked before commitment. All
fallible artifact-cache maintenance runs before the first economic mutation.
Ledger and runtime state, sequence and head then commit in one tail without a
scheduling point or external callback.

The SQL transport still owns admitted commit and connection cleanup through
caller cancellation. Cooperative journal parsing begins after that cleanup and
pins the returned base64 strings before yielding. A complete valid returned page
is charged once, including its decoded wire bytes, before an expired clock or
parser cancellation can reject it. A malformed page's decoded size is unproved;
it is conservatively charged the 32-MiB transport response cap. Typed test
journals retain the prior service-owned page charge. Recovery entry accounting
counts attempted entries, not an independently verified partial economic head.

The live provider-result encoder and pending-result latch remain a single
synchronous handoff: cancellation must not lose an already returned result and
cause a replacement provider attempt. Bounded C JSON encode/decode, base64,
sorting, hashing and per-mark provider derivation remain atomic units; this
change does not claim every instruction is interruptible.

## Validation and practical limits

Independent source reviews cover parser equivalence, scoped resolver ownership,
mutable-input pinning, cache failures, cancellation, cumulative accounting and
the final ledger/runtime commit. Review found and corrected a provider-result
latch regression, transient mutable-history reuse, returned-page accounting on
interruption and a fallible retain call after ledger mutation.

Focused local evidence on the fresh hash-locked native-arm64 CPython 3.12.14:

| Check | Result |
| --- | --- |
| Parser/numeric and existing provider contracts | 45 passed |
| Existing source/artifact/feed plus new cooperative source cases | 81 passed |
| Combined new service/journal/driver, existing transport and recovery-budget cases | 32 passed in 76.578 seconds; outer 77.570 seconds, unchanged 180-second bound |
| Final cooperative economic/runtime, existing model and runtime families | 10 + 20 + 8 passed; 100.122 / 96.622 / 77.169 seconds, each within the unchanged 180-second parent bound |
| Existing service family, after binding the real checker on old feed stand-ins | 14 passed in 88.478 seconds; original one-error fixture result retained |
| Existing protocol18 service family | All 25 cases remain required in canonical CI; local 180-second batch incomplete during four full applied-head fault/recovery subcases, with one completed risk case |
| Public composed bootstrap probe | Passed once in 42.719 seconds including setup; 11 pure profiler guards also pass |
| Complete CI selection and fixture-boundary guards after balancing the new modules | 15 passed in 1.779 seconds; actual discovery occurrences, aliases, ordering and all deadlines preserved |

The service batch verifies genuine owner Stop with retained holdings, shutdown
while proof is paused, expiration of the original 900-second budget, exact page
charges on success/cancellation/early timeout, conservative malformed-response
accounting, and one charge for the final empty page. The transport regressions
verify exact TLS/auth/host pins, one admitted operation, cleanup ordering, poison
on unconfirmed cleanup and no implicit retry. Public fixtures deny network and
use no native/provider credentials. Source fingerprints were unchanged during
that batch.

The protocol18 batch's separate local parent limit expired after 180.020
seconds. It had completed the genuine risk case and was progressing through
the applied-head test's four full terminal fault/recovery subcases; no complete
module result exists. Neither that partial case nor the whole module is called
passing. Normal full CI still discovers every case and keeps its existing
1500/2400-second child limits; no scenario, input or assertion is removed. The
local test-batch limit is separate from the unchanged production 900-second
recovery policy.

The two new heavy cooperative modules both mapped to ordinary shard 1. Their
measured local runs used 100.122 and 76.578 seconds, while PR129's ordinary job
totals were 802 / 648 / 871 seconds for shards 1 / 2 / 3, including setup. A
separate two-anchor change assigns the complete new model/runtime module to
shard 3 and the complete new service module to shard 2. Source cases stay on
their original assignment. Exhaustive discovery and ordered-subsequence tests
verify that every original case, repeated alias and fixture boundary remains;
all native assignments and the 1500/2400-second child limits are unchanged.
Independent source review passes. These local and prior hosted timings justify
balancing known added work; the fresh complete CI run must establish completion.

The source-bound public probe used the actual source store, feed, shared reader,
raw entry parser and kernel runtime. Source restoration took 30.915 seconds
wall / 16.429 CPU; bootstrap replay took 2.494 wall / 1.592 CPU. The largest
observed scheduling gap across those phases was 0.033715 seconds, including the
initial and final tails. The one default recovery budget recorded 33.415
seconds, 12,669,812 returned wire bytes, 961 pages and one attempted entry.
All eight exact source/entry/head/state/history/cache assertions passed. The
owned child exited normally and was reaped with its group absent; all source
pins stayed unchanged. Runtime bundle a40ff2fe… contains 143 files / 2,162,536
bytes. The setup-inclusive child peak RSS was 115,245,056 bytes.

This probe covers synthetic bootstrap data, eight accounts and zero held
positions on native arm64. Its timings and RSS are not a Railway quota bound,
full-service restart or full retained-423 recovery qualification. The recorded
source restore and bootstrap phases share one budget; their separately timed
8.446-second fixture/reference setup is excluded from that recovery stopwatch
and included in the independent 180-second parent envelope. No code was
monkeypatched for the measurement and no private input was read.
[Selected local evidence](supabase/audits/2026-12-19-cooperative-recovery-validation.json) ·
[Probe method, results and limitations](services/vonneumann/research/paper-cooperative-bootstrap-profile-20261219/RESULTS.md).

Public exact-wire oracles, genuine held-position and multi-generation fixtures
and the composed bootstrap probe pass locally. All eight hosted CI jobs and a
reviewed new source-bound resource trial remain separate gates. Scheduling responsiveness
does not establish completion within 900 seconds or memory headroom below
499,998,720 bytes. No peak is baseline-subtracted, and no external file-cache
coldness, profitability or continuous operation is claimed.

## Remaining order

1. Complete composed regression, public measurement review and all eight normal
   release jobs. A draft pull request can run canonical CI while the separate
   local public probe is prepared; merge remains gated on the complete results.
   Preserve the protected user migration and all private originals.
2. Prepare a source-bound resource measurement using the repaired runtime and
   unchanged 0.5-CPU, effective 499,998,720-byte, zero-swap, 900-second limits.
   Full originals, exact terminal/account/held-state equality, read accounting
   and settled cleanup are required. The prior one-shot approval has been used;
   another private hosted trial requires its own concrete authorization.
3. Qualify the finite protocol18 hosting/authority/owner/recovery contract before
   a successor paper run. Keep the existing seven-day preparation format, exact
   database-clock expiry verification, no extension and reserved terminal Stop.
4. Complete a supervised paper session, then assess broader strategy and live
   execution work. Keep the two EMA genes until equal-budget empirical
   comparisons justify expanding them.

[Current todo](TODO.md) · [Finite operating contract](PAPER-FINITE-SESSION-PLAN-2026-12-19.md).
