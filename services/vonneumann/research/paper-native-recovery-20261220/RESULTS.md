# Native Linux paper recovery measurements

**The worker stays closed.** This is an offline comparison for finite, supervised
paper sessions. It uses two fixed public synthetic traces. The last
[hosted result](../paper-cooperative-hosted-quota-20261219/HOSTED-ATTEMPT01-NEGATIVE-2026-12-20.md)
still failed its deadline. The earlier [emulated local result](../paper-recovery-profile-20261220/RESULTS.md)
also remains incomplete. No hosted retry, private evidence access, provider
call, migration, new writer or Start was part of this work.

## What changed

Each model reconstruction now decodes the sealed prior state once. A private
stage keeps that decoded tree and the exact immutable wire for the duration of
one proof. The writable working copy is made cooperatively, with a yield every
64 node visits, bounded depth and node count, and separate mutable containers.
The copy must independently re-encode to the original canonical bytes. Numeric
tags matter even when Python would compare two numbers as equal.

The ledger still re-encodes its current state at each comparison. The checks
before source staging, before model use and immediately before ledger publication
remain. The independent second reconstruction uses its own stage, strategy,
cohort and state. The public API still rejects dictionary state imports. No
change was made to the numeric codec, journal wire, decision rules, source age,
EMA genes, economic model, recovery budget or cancellation policy.

The comparison is against runtime `7ce0dcf9` from commit `b59d4b2`, which already
included the previous seven-decode saving. The new candidate is
`7a824c170b6d6552328073b71d8fe9d81289bacbce9696101e3b1c59fd6b3cfd`
with 143 files and 2,164,880 bytes. The public reference was generated separately
with the earlier `a40ff2fe` runtime. Every non-bootstrap journal entry now avoids
four numeric decodes and six numeric encodes across the two reconstructions.
The bootstrap has no prior state.

## Comparable measurements

Elapsed time fell **15.96%** on 244 entries and **26.54%** on 423 entries.
Process CPU spent on entries fell 15.95% and 26.53% respectively. The memory
peaks increased by 122,880 and 176,128 bytes, both under 0.2%. Treat the
memory result as essentially flat. No run reported an OOM kill. All four
containers exited successfully and their removal was verified.

| Local ARM64 Linux | 244 prior | 244 candidate | 423 prior | 423 candidate |
| --- | ---: | ---: | ---: | ---: |
| Recovery elapsed | 157.000 s | 131.940 s | 300.595 s | 220.814 s |
| Journal entry CPU | 78.425 s | 65.915 s | 150.141 s | 110.314 s |
| Whole cgroup peak, bytes | 135,782,400 | 135,905,280 | 166,313,984 | 166,490,112 |
| Process peak RSS, bytes | 104,493,056 | 104,632,320 | 105,754,624 | 105,635,840 |
| First model | 244 | 244 | 423 | 423 |
| Independent model | 244 | 244 | 423 | 423 |
| Candidate validations | 732 | 732 | 1,269 | 1,269 |
| Exact ledger comparisons | 1,462 | 1,462 | 2,536 | 2,536 |
| Prior and current state decodes | 1,702 | 730 | 2,955 | 1,267 |
| All numeric decodes | 5,446 | 4,474 | 8,131 | 6,443 |
| All numeric encodes | 32,457 | 30,999 | 53,503 | 50,971 |
| Budget checks | 4,862,142 | 4,078,070 | 8,294,408 | 6,934,524 |

The reduction in callback count reflects eliminated traversals. Every retained
cooperative boundary still checks the same cumulative budget. The 423-entry
baseline also spent more CPU in unchanged paths such as journal decoding
(12.00 versus 10.31 seconds). Local variation can contribute to the observed
time savings. The call count reductions are deterministic for these traces.

Both versions matched every state and journal head, the full history, identity
inventory and terminal state. On the longer trace, the independent reference
also confirms eight eligible completions and eight offspring at decision 243,
a generation 1 evaluation at decision 245, and unchanged position bytes from
entry 422 to Stop at 423. Both traces end with eight interrupted assessments
excluded from selection. The shorter trace has no positions at Stop.

The 423-entry candidate spent 110.31 seconds of process CPU on journal entries.
Numeric encoding accounted for 61.55 seconds inclusive and decoding for 49.61
seconds inclusive. The latter includes a canonical re-encode. Candidate checks
took 34.85 seconds inclusive and source resolution 7.66 seconds inclusive.
These costs overlap. Preserve independent validation and profile the real
service and transport before considering further codec changes.

[244 baseline](baseline.json) · [244 candidate](candidate.json) ·
[423 baseline](extended-baseline.json) · [423 candidate](extended.json)

The local tests include cancellation inside the independent copy, stale preimages,
equal-valued integer/float substitutions, absence of mutable aliases, original
state and history equality, Stop, lineage, recovery budgets and service restart.
A combined local command reached its 180-second limit. Rerunning the suites in
smaller groups passed without changing any worker deadlines. Six new state tests
and three receipt tests supplement the existing suites.

## Measurement boundaries

Each run starts its own ARM64 Linux container under Colima with one half CPU,
499,998,720 effective bytes, zero swap, an independent 900-second child alarm
and a 960-second parent guard. Python 3.12.14 and all 51 locked distribution
versions are checked inside the container. The read-only container runs as
10001 with no network, no host mounts and no capabilities. It receives a
fixed public file list and digest-checked synthetic data through standard input.
The fixture is reframed into bounded rows on the host and its ordered root is
checked inside before replay. The temporary filesystem counts toward memory.

The elapsed column measures the single recovery budget, including final
history verification. The alarm also covers staging and fixture validation.
Entry CPU sums per-entry process time. Component timers are inclusive and
overlap. Memory is the observed cgroup high-water mark at the final sample,
including the synthetic staging area. Both versions run the same instrumented
profiler. These are single paired observations with other local activity.
The different order of the two pairs reduces a simple first-run bias.

The cold in-memory reader charges the full recipe inventory once and one logical
page per journal entry. It checks each original entry against its reference
head and state, retains at most three active dependencies and one accepted
ledger memo, then checks terminal history, identities, generation and Stop.
The short and long runs charge 45,790,138 and 75,021,692 bytes respectively.
They use 245 and 424 logical pages within 128 MiB, 4,096 pages and 1,024 entries.
The real retained run has different source records, two holdings at Stop and a
different byte cost. No SQL paging, provider transport, HTTP health sampling,
co-resident closed service, hosted CPU performance or external cache state was
measured here. The local margins cannot be used as Railway headroom or evidence
of trading profitability.

### Evidence and checks

The first local instrumentation attempt incorrectly equated interrupted
assessments with open positions. It exited with code 1, last progress sample
240, and produced no accepted measurement. The corrected check requires eight
aborted, ineligible assessments on both traces and separately verifies zero
or eight retained positions. All four measurements use the corrected runner.
No deadline or cap was raised.

[Native runner](native.py) · [Local image recipe](native.Dockerfile) ·
[Verifier](verify_native.py) · [Receipt rejection tests](../../../../scripts/tests/test_native_recovery_profiles.py) ·
[State fork tests](../../tests/test_prospective_state_fork.py)

Run `verify_native.py` under isolated Python with `-I -B` to check the archived
pairs without Docker. The tests reject mismatched budgets, missing comparisons,
incomplete cleanup and false hosted claims. The verifier reports speed without
using it as a condition for accepting a sample. It checks internal consistency
and source pins. It does not authenticate remote hardware.

For a new measurement, recreate the two public traces using the
[reference procedure](../paper-recovery-profile-20261220/RESULTS.md#reproduction-and-review).
Use separate clean copies of the two worker revisions and the same reviewed
profile scripts. The image was built with only the Dockerfile and the locked
requirements in its context. The official Python multi-platform index
`sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e`
contains both the production AMD64 digest and this local ARM64 sibling.
The production Dockerfile is unchanged. The runner checks the exact local
image ID, ownership label, user, path and architecture. A rebuild requires
a separately reviewed image ID and label in a new copy of the runner.
Invoke that copy with `-I -B native.py PUBLIC_DIRECTORY RUNTIME_SHA OUTPUT`
and both dotenv loaders disabled. Outputs are exclusive-create. Preserve the
archived files and keep generated fixtures and private material out of Git.

## Remaining gate

Review the exact candidate and its CI results. Prepare new, mutually verified
pins for the public runtime, diagnostic reporter, driver, supervisor, receipt
verifier and inventory of the 23 previous outputs. Exercise failure, interruption
and final-receipt handling before requesting a separately approved hosted trial.
Reuse the existing five private inputs in place only if their identity and
availability are verified. Preserve the old staging trees and one-use latches.
A future hosted pass requires all 423 real entries, both retained positions,
complete service health and response evidence, a durable positive parent verdict
and verified cleanup at the unchanged limits. Only then proceed to the finite
session contract and the remaining hosted acceptance gates in the
[production order](../../../../TODO.md).
