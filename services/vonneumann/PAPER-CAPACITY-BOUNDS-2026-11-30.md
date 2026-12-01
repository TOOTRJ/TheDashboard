# Paper capacity and recovery bounds — November 30, 2026

The measurements below are local evidence, with their original limits preserved.
The maintained protocol and bounded-recovery policy were subsequently released
through [PR122 production acceptance](../../RELEASE-PR122-ACCEPTANCE-2026-12-01.md).
That release verifies protocol 18 and an idle paper worker at 0.5 CPU / 500 MB;
it does not turn these local measurements into hosted throughput, restart or
continuous-pilot acceptance. No production writes, provider requests, account
settings or billing changes were made by this capacity measurement lane itself.
[Machine-readable evidence](PAPER-CAPACITY-BOUNDS-2026-11-30.json)
separates exact logical policy, representative model measurements and physical
storage. Exact-head composed CI and idle release passed subsequently; actual
owner controls, qualifying collection and current-deployment operating
measurements remain separate gates.

## Logical accounting and terminal reservation

[prospective_capacity.py](vonneumann/core/prospective_capacity.py) independently
reconciles original-row counts/wire sums with native accounted bytes. It counts
one 512-byte run allocation, each entry/rejection/source/artifact/control row at
512 bytes plus its raw wire, 1,024 bytes for a closing fence, and the retained
prepared bundle plus 512 bytes, and one latest-head derived rescue Stop wire
plus 512 bytes. These are logical policy charges. They do not
claim that a PostgreSQL row, index or TOAST value physically occupies 512 bytes.
Version 18's `bytes`/`accounted_bytes` mean the revised accounted total; historical
raw-wire totals remain separate independently derived evidence.

The 1-GiB limit is unchanged. The normal partition is 1,070,596,096 bytes and the
terminal partition is 3,145,728 bytes. The closed protocol must enforce:

| Terminal allocation | Maximum logical bytes |
| --- | ---: |
| Whole canonical prepared bundle, including base64 entry copies | 1,400,000 |
| Prepared metadata | 512 |
| Closing metadata | 1,024 |
| Canonical Stop control | 512 |
| One stored terminal entry, at most 524,288 bytes plus 512 | 524,800 |
| Retained latest-head rescue cache, at most 524,288 bytes plus 512 | 524,800 |
| Derived maximum | **2,451,648** |
| Unallocated slack within 3 MiB | **694,080** |

The one production rescue Stop wire encodes to at most 699,052 base64 bytes;
the whole prepared-bundle cap remains a conservative 1,400,000 bytes. Production
closing admits that exact cached Stop, not a newly prepared rollover pair. The native whole-wire cap
is mandatory even if an encoder later changes. No unlimited new control,
rejection, source or artifact writes are permitted after closing. A read-only
permanent-exclusion proof must distinguish a barred original from generic absence;
unknown results cannot be cleared from `get(None)`.

This proves allocated bytes **if genuine terminal candidates fit the entry and
bundle codecs**. The new route requires a fully prepared, independently replayed
rescue Stop for every newly admitted model head; its exact genuine clocks/wire
are retained atomically with that head. Closing reuses that original rather than
inventing a future clock or relying on an eight-position size heuristic. The
cache remains charged below the normal partition and is retained through applied
closing. Its replacement uses the exact new-minus-old derived-cache delta; only
superseded derived rescue bytes are reclaimed. Economic/source originals are
never deleted. The immutable entry/rescue SHA pair remains on each original
entry after later cache replacement, preventing altered-rescue retries.

The primitive reserve calculation alone does not prove mathematical preparation
for arbitrary model states, lock scheduling, authority after expiry or the new
route's composed correctness; its actual runtime/native regression and release
gates remain separate. The genuine eight-held-position case is useful scope, not
a universal liveness theorem. A favorable average or merely raising the storage
limit does not establish that property.

The maintained collector can retain one seal, history/series recipes, one packet
and its mark recipe: at most 26 MiB plus five row charges. Protective and decision
entries add at most 1 MiB plus two row charges. `MAX_ITERATION_BYTES` is therefore
28,839,936 bytes, including maximum 524,800-byte net rescue-cache growth.
Across protective and decision phases, replacement growth telescopes; both full
economic entries still count, and no source/economic bytes are reclaimed.
`collection_capacity` requires that full normal headroom and a
caller-specified finite authorization window before collection. It validates the
exact protocol/cap/reserve/types; journal scope/body-hash checks and atomic native
admission remain authoritative. Any extra startup rollover must be charged and
followed by another head check. The bound grants no post-closing pipeline ticket.

## Real kernel and replay measurements

[measure_prospective_capacity.py](tools/measure_prospective_capacity.py) uses the
maintained literal original-capsule fixtures and public mathematical kernel,
with network denied. It never imports a database after-state as a sealed model.
It preserves 915 complete warmup minutes, normal evaluation rules and both
protective/decision phases. Source time in the fixture is simulated; these are
not observed production warmup minutes or native provider authenticity proofs.

| Local arm64 CPython 3.12.14 trace | Sparse multi-generation | Dense 120 samples | Dense 240 samples |
| --- | ---: | ---: | ---: |
| Protective / decision checks | 18 / 18 | 120 / 120 | 240 / 240 |
| Journal entries including bootstrap | 38, including final Stop | 241 | 481 |
| Actual journal wire bytes | 6,273,419 | 38,050,620 | 77,062,880 |
| Largest original entry | 255,097 | 171,958 | 254,079 |
| Largest observed held-position count | 8 | 8 | 8 |
| Completed generations | 2 | 0 | 1 |
| Exact state/history replay wall time | 25.607474 s | 99.424621 s | 186.748467 s |
| Replay process CPU time | 24.815833 s | 96.334127 s | 181.519420 s |

The dense 120-sample trace spans 119 intervals, or 3,570 seconds from its first
sample, and does not complete the full common hour. The 240-sample trace spans
7,170 seconds and completes one replacement with a following generation. Sample count times cadence
is not elapsed qualification. The tool supports 121/241-sample endpoints as well
as the 120/240-sample sizing budgets. No warmup or evaluation window is shortened
to make a benchmark pass. Peak RSS for the complete sparse fixture construction
and replay process was 134,725,632 bytes; it is not steady worker memory.

A separate local amd64-emulated run capped at 0.25 CPU/500,000,000 bytes, with no
network and only public source mounts, reached its 600-second external deadline
before returning a whole-fixture result. This includes generation and replay;
it is **not** a measured 600-second replay time or a Railway benchmark. An interim
memory observation was 108.8 MiB. The container was removed on exit.

These measurements predate the new per-head rescue preparation/verification
path and do not include its CPU cost. They therefore cannot be quoted as the
new service's operating envelope. These results already challenge an unmeasured
300-second/1,024-entry recovery promise.
The dense 241-entry prefix used 96.33 CPU seconds; the 481-entry prefix used
181.52 CPU seconds on this host. Neither supports a 300-second full-recovery
promise at an unmeasured 0.25-CPU target. CPU-quota scaling is
only a planning inference; actual target timing must be measured. Explicit
recovery limits can safely withhold projections and stop, but such refusal does
not complete checkpoint/recovery acceptance. A practical first replacement and
following generation require a compatible measured recovery envelope or genuine
versioned checkpoints, not a longer timeout with an unsupported success claim.

The genuine paired-rescue submission path was separately measured at the first
eight-held state. One protective preparation plus submit took 0.799654 seconds
(0.777477 CPU) without a rescue and 1.640669 seconds (1.599267 CPU) with genuine
Stop preparation and independent rescue replay. Economic wire was 166,072 bytes;
rescue wire was 236,010 bytes. This is one phase with in-memory originals, not
a target latency distribution or the decision phase's maximum.

The actual feed history-publication path with 1,830 genuine warm-cache marks
(two per minute) took 7.542969 seconds (7.156167 CPU) for the first 915-minute
publication and 1.327059 seconds (1.268516 CPU) for the next 15-minute extension.
History/series recipe sizes were 123,461/238 and 4,933/238 bytes respectively.
Exact in-memory seal and recipe readbacks exclude database/provider latency.
Publication occurs before fresh collection, preserving receipt freshness, but
an overly slow publication can still cause a real missing minute. The separately capped native-arm64 Linux probe at **0.5 CPU/500,000,000 bytes**
completed: first publication **16.862724 seconds** (8.384574 CPU), next extension
**3.402321 seconds** (1.701595 CPU). It used the current hash-locked dependencies,
public read-only source mounts and no network. This is local virtualized CPU-quota
evidence, not Railway hardware or real database/provider latency. An earlier
amd64-emulated half-CPU whole-fixture run timed out at 300 seconds before timing
output; it cannot be presented as a publication duration. Both owned containers
were removed on exit.

The selected planned pilot policy is **0.5 CPU/500 MB and 900 seconds for full
replay**, retaining hard 128-MiB/1,024-entry/4,096-page bounds. The 181.52-CPU-second
481-entry result informs this choice; it does not prove target acceptance. No
actual Railway CPU change is performed by this lane. Real hosted source/native
latency, safe interruption/restart and minute continuity remain acceptance gates.

Online collection must reserve recovery headroom too: the complete next
iteration and terminal reserve must still fit the chosen replay-byte budget.
Waiting until restart to discover that the retained prefix cannot be replayed
is not an operating policy. The service's explicit full-replay policy is not a
compact checkpoint; a larger time limit alone does not complete that backlog.

## Physical PostgreSQL storage

Two real PostgreSQL 17 cases pass in 34.603 seconds, zero skips, in the owned
network-none fixture. Seventeen genuine entries at the first eight-held-position
prefix contain 2,594,748 raw wire bytes. An admin-only fixture insertion measures
the maintained table layout; it does not claim production RPC admission.

| `entries` measurement | Before | After |
| --- | ---: | ---: |
| Main heap | 0 | 8,192 |
| Table size including TOAST/FSM/VM | 8,192 | 614,400 |
| Attached indexes | 16,384 | 32,768 |
| TOAST total, already included above | 8,192 | 606,208 |
| Total table plus indexes | 24,576 | 647,168 |

The independent control test inserts 2,048 controls and observes physical heap
and index growth despite zero retained wire payload. Compression, page rounding,
indexes and TOAST make physical growth different from logical wire sums. Do not
add TOAST twice: PostgreSQL defines total relation size as table size plus attached
index size; table size already includes TOAST/FSM/VM.
[PostgreSQL 17 object-size definitions](https://www.postgresql.org/docs/17/functions-admin.html#FUNCTIONS-ADMIN-DBOBJECT).

The root's fresh read-only check of the exact Dashboard project reports total
database physical use of 122,293,395 bytes, v6 table physical use of 18,587,648
bytes, and v17 raw-wire sums of 29,123,713 bytes. These are baseline observations,
not a quota, free-space or future-compression guarantee. The exact project disk
API additionally reports allocated size 8 GB, gp3, 3,000 IOPS and 125 MiB/s; this
does not prove plan billing entitlement or actual free space including WAL. The 1-GiB per-run cap
does not bound all retained runs, other Dashboard tables, indexes or WAL. Actual
project disk quota/headroom and aggregate retention must be checked before a
long pilot; there is no implicit paid upgrade or account-wide action.

## Hosting budget and reproducibility

Current official container prices are $20/vCPU-month, $10/GB-month and $0.05/GB
egress. A 0.5-vCPU/500-MB full-month planning envelope is about $15 for CPU/RAM;
0.25 CPU with the same memory is about $10, before egress, tax and other use. The
subscription is a minimum usage commitment, so its included usage is not added
again. A $20 design ceiling leaves limited headroom and requires actual metering;
it is not enforced by the CPU/memory caps alone. Increasing only this project's
CPU may be worth testing if recovery evidence supports it. No billing or resource
setting was changed by this measurement.
[Official container prices](https://docs.railway.com/pricing/plans),
[included usage and invoices](https://docs.railway.com/pricing/understanding-your-bill).

The new isolated macOS arm64 CPython 3.12.14 runtime was downloaded from the
[upstream 2026-09-29 release](https://github.com/astral-sh/python-build-standalone/releases/tag/20260929),
verified against SHA256 `de6b8f94fa765639b423ea353ab340669704c7186f96ee3cab389dcfde770c3c`,
and installed only under an owned private temporary directory. The existing
binary-only hash-required dev lock and `pip check` pass. The 51-wheel Bookworm
x86_64 bundle was independently downloaded with the same hashes and recorded by
the reviewed local `record-existing` path; no hosted CI identity was spoofed.

Twelve capacity unit cases and two required PostgreSQL cases are included in
actual ordinary/native CI discovery and unchanged exhaustive partitioning. The
local checks do not claim a new full composed CI run. The measurement command is:

```text
PYTHONPATH=services/vonneumann /path/to/locked/python -B services/vonneumann/tools/measure_prospective_capacity.py
```

Use `--dense-samples 121` for a full first-to-last one-hour trace; the slower
`--dense-samples 241` covers two hours. Optional physical measurement additionally
requires both `--allow-isolated-postgres` and the documented local fixture opt-in.
Serialize owned native runs. No live credential, dotenv file, provider or existing
database is an input.
