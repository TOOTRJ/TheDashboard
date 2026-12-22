# Recovery diagnostics and offline replay · December 20, 2026

**The worker stays closed.** The [last hosted trial](../paper-cooperative-hosted-quota-20261219/HOSTED-ATTEMPT01-NEGATIVE-2026-12-20.md)
hit its 900-second deadline. Its last visible 69 entries were a prefix. The final
count remains unknown. This work uses deterministic synthetic records and the
existing local image. It does not access the pilot originals, Railway, a native
database, real providers or any trading authority. No inference about trading
profitability follows from this engineering test.

## Measured repair

The released runtime spent 80.784 seconds inside numeric decoding on the first
instrumented pass. Of 7,154 decodes, 3,655 re-read identical bytes within an
entry. Some repeated work is necessary for independent verification.

The candidate removes **seven complete decodes per entry**. Each of the three
candidate validations already checks canonical tagged JSON and the exact numeric
round trip. It now independently encodes the after-state subtree and compares its
bytes with the immutable sealed state. The ledger uses one detached, validated
tree for its before/after, operations and history checks. The tree is local to
that proof. No cached decision, cross-entry state or unauthenticated dictionary
can replace the ledger's second model reconstruction. Independent deltas, source
pins, exact original comparisons, final preimage check and atomic publication
remain. The numeric codec, resolution policies, two EMA genes and all budgets
are unchanged.

| Same 244 entries on native arm64 | Released a40ff2fe | Candidate 7ce0dcf9 |
| --- | ---: | ---: |
| Instrumented elapsed | 141.989 s | 96.787 s |
| Elapsed without nested timers | 159.851 s | 113.491 s |
| Sum of instrumented entry CPU time | 102.238 s | 70.263 s |
| First / independent model reconstructions | 244 / 244 | 244 / 244 |
| Candidate validations | 732 | 732 |
| Numeric decodes | 7,154 | 5,446 |
| Repeated decodes inside an entry | 3,655 | 1,947 |
| Numeric decoding, inclusive | 80.784 s | 49.024 s |
| Numeric encoding, inclusive | 82.949 s | 55.023 s |
| Ledger proof, inclusive | 83.986 s | 46.183 s |
| Ledger preimage comparisons | 17.433 s | 17.675 s |
| State forks | 6.370 s | 6.500 s |
| Recipe resolution, inclusive | 10.288 s | 10.324 s |
| Cumulative budget callbacks | 7,312,512 | 4,862,142 |

All four runs matched every journal head and state digest, the complete history,
identity inventory, terminal Stop, eight completed eligible assessments and first
replacement. The shorter trace starts with 915 synthetic minute observations,
then 121 protective and decision pairs at 30-second spacing. Eight positions are
open at the peak and zero at Stop. Both versions charge 45,790,138 bytes and 245
logical pages including a single in-memory recipe inventory. The synthetic reader
retains at most three active dependencies after each entry and one ledger memo.
This accounting differs from native SQL paging and does not include a full feed,
transport or service startup.

The observed elapsed reductions are **31.83%** with nested timers and **29.00%**
without them. Each pair used the same sealed fixture and a fresh interpreter.
The plain comparison ran candidate first and overlapped local CPU activity. Use
the within-pair comparisons only. These are individual observations rather than a
throughput guarantee. Nested inclusive times overlap and must not be summed.
The lower callback count follows from eliminating redundant traversals. Every
remaining cooperative boundary still runs the same cancellation and time checks.

[Instrumented baseline](baseline.json) · [Instrumented repair](repaired.json) ·
[Plain baseline](baseline-plain.json) · [Plain repair](repaired-plain.json)

## Longer synthetic replay with retained holdings

The [423-entry candidate replay](extended.json) on native arm64 matched all
423 reference states and journal heads, the full history, identities and
terminal state in **399.926 seconds**. It charged 75,021,692 bytes and 424
logical pages. The reference was independently generated using the older
`a40ff2fe` runtime. The repaired runtime performed 423 first reconstructions,
423 independent ledger reconstructions and 1,269 candidate validations.

An additional check of the sealed synthetic command bytes verified eight
completed eligible assessments and eight offspring at decision 243, followed
by generation 1 evaluating at decision 245. Protective entry 422 and Stop 423
contained byte-identical positions. All eight held positions remained and all
eight interrupted assessments were aborted and ineligible.

This is a second workload with a different price path and two 60-second
intervals. It has the same entry count as the closed pilot but different
holdings, clocks and sources. The closed pilot had two retained positions.
Do not compare its replacement sequence with this synthetic one. The longer
measurement ran under variable local load. It has no paired speed estimate.
Inclusive time still includes 227.266 seconds of numeric encoding and 73.914
seconds of ledger preimage comparisons. Profile how often the same validated
preimage is rebuilt before considering further changes. Preserve typed bytes,
mutation guards and the independent second proof.

## Local CPU and memory trial

**Incomplete at the original 900-second deadline.** The pinned linux/amd64
image ran under Colima on arm64 with half a CPU, 499,998,720 effective bytes,
zero swap, a read-only root and networking disabled. The child checked the
cgroup before unpacking the synthetic fixture. Its alarm covers setup as well
as replay. The [selected local observations](quota-incomplete.json) record
matched prefixes at entry 1 after 106.097 seconds, 40 after 379.326 seconds
and 80 after 749.905 seconds. The container exited 142 with empty stderr and
no final result. Cleanup was verified. No retry was attempted.

This separate profiler prints the first entry and multiples of 40. Its last
sample cannot give a final count, peak memory, OOM counter or terminal verdict.
The local profiler has different overhead from the prospective hosted reporter.
Emulation, an input tmpfs, full in-memory synthetic wires, and instrumentation
all limit comparability. Do not derive a Railway rate, memory shortage or
qualification from this measurement. Keep the worker closed.

## CI workload

The previous draft [run 50703122110](https://github.com/TOOTRJ/TheDashboard/actions/runs/50703122110)
had seven green jobs. SQL shard 1 hit the existing 2,400-second child deadline.
The log included 115 of 137 case occurrences. SQL shards 2, 3 and 4 completed
in approximately 1,495, 1,680 and 1,717 seconds. Both source-transition
segments move together to shard 2, and the exact-transition contract moves to
shard 4. Discovery checks preserve all 783 occurrences, 54 repeated IDs,
module boundaries, ordering, skip rules and deadlines. The first redistribution
was 98 / 162 / 232 / 291.

[Run 50710435621](https://github.com/TOOTRJ/TheDashboard/actions/runs/50710435621)
passed all three worker suites, the frontend and SQL shards 1 and 3. SQL 2
timed out with 128 of 162 occurrences visible. Its causal-risk segment took
about 1,026 seconds compared with 639 previously. SQL 4 encountered a separate
Docker launch timeout and a cleanup inspection timeout setting up the provider
controller. All six missing cases passed locally against a disposable offline
PostgreSQL instance. Its exact owned container was confirmed absent. That does
not establish hosted success or confirm cleanup on the prior GitHub runner.

The follow-up keeps both source segments together on SQL 3 and puts prospective
closing and lifecycle adversarial tests on SQL 4. The resulting distribution
is 98 / 121 / 243 / 321. SQL 1 and the nine exact-transition cases stay in
their previous positions. The full suite still requires all eight jobs.

Local checks covered 82 focused cases and all 25 protocol 18 service cases.
The additional single local service batch hit its 180-second parent deadline.
The 25 service cases subsequently passed in smaller groups and together in
CI. With the six isolated provider-controller cases, 113 distinct focused
checks passed locally. No missing CI job is counted as passing from a local run.

## Bounded failure diagnostics

The [forward patch](forward.patch) applies to hash-pinned copies of the historical
driver, supervisor and verifier. The [reporter](recovery_progress.py) projects a
closed set of scalars. It retains phase, verified count, recipe and rolling mark
counts, health ordinal, successes, maximum request and loop lag, plus completed,
longest, cumulative and active restore-page timing. The instrumentation wraps
the trial instance's one-entry restore call and forwards the same checks, return,
exceptions and cancellation. It does not change production scheduling.

At most 180 periodic health requests, one final request, two frames per request,
45 status frames, construction and final verification yield **409 progress
frames**. At 448 bytes each, plus the independent 65,536-byte final reserve, the
bound is 248,768 bytes and 410 events within 262,144 bytes and 512 events.
Unexpected excess refuses explicitly. The parent retains the last complete frame
and highest observed count separately in the existing process receipt. A
truncated tail, missing result or forced kill never qualifies. Success requires
the bound progress summary, all 423 proof pages, matching health totals and the
original strict verdict checks. A sample between observations cannot establish
the exact count at termination.

The [diagnostic tests](../../../../scripts/tests/test_recovery_progress.py) cover
the entire schedule with oversized private-context stand-ins, a full-size result,
a real local deadline and process-group cleanup, split output, parent failure
handling, rejected stale pins, proof cancellation and rehashed receipt tampering.
The historical code, package, prior inputs and prior receipts stay unchanged.
The patch is tested offline. A future release needs a new reviewed package,
operator and verifier pins, staging directory, prior-receipt inventory and
explicit approval for its own hosted trial.

[Isolated component controls](component-costs.json) measured 156,195 bytes for
the representative 409-frame progress stream. Median construction took 3.21 ms
and one full parse and snapshot took 2.71 ms. Hashing all 244 entry/candidate
pairs took 24.15 ms. Running 25,000 empty cooperative boundaries took 336.10 ms
without and 351.66 ms with the budget callback. These isolated controls exclude
pipe I/O, networking, service tasks and host contention. They do not justify
relaxing a single proof, yield or budget.

## Reproduction and review

Use the project's isolated Python 3.12.14 with `-I -B` and both dotenv loaders
disabled. The scripts refuse private paths and network operations during replay.
Keep inputs and generated traces outside Git. Outputs are exclusive-create.

1. In a temporary copy of the released worker at commit `5180b758`, add this
   research directory. Run `generate.py` there. Its public fixture manifest
   must match the hash in [the baseline](baseline.json). Use the emitted
   directory and manifest digest in both versions.
2. Run `measure.py DIRECTORY DIGEST OUTPUT --instrument` once per version, and
   repeat without the flag for the wall-clock controls. Keep each output distinct.
   The candidate runtime must match [the repair receipt](repaired.json).
3. Run `component_costs.py DIRECTORY OUTPUT` on the candidate for isolated controls.
   Run `verify_profiles.py` for internal consistency of the archived measurements.
   Receipt consistency alone cannot authenticate a benchmark's execution.
4. Run the diagnostics through the repository's offline helper discovery or
   execute `scripts/tests/test_recovery_progress.py` directly from the repository
   root. [The offline assembler](prepare_diagnostics.py) verifies the hash of
   every input before applying the patch in a new temporary directory. It
   prints a five-file public source inventory when invoked separately.
5. The separate local quota command `local_quota.py DIRECTORY OUTPUT` uses only
   the pinned, cached Dashboard image, no host mounts, no network and no image
   pulls. It sends only the sealed synthetic trace and allowlisted public files
   to a fresh tmpfs. Its own 900-second alarm starts before unpacking. The
   synthetic tmpfs and in-memory fixture contribute to memory use. Never point
   it at the production evidence directory.
6. For the longer workload apply [the trace variation](extended-trace.patch)
   to temporary copies of the generator and profiler in both trees. Generate
   with the older runtime and replay with the candidate and `--instrument`.
   Run the unmodified `verify_profiles.py DIRECTORY` with the extended public
   fixture directory to check the original replacement, following decision,
   aborted cohort and retained position bytes as well as the saved reports.
