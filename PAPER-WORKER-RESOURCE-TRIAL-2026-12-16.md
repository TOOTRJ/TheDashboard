# Worker recovery resource investigation — December 16, 2026

## December 19 replacement attempt: failed 900-second deadline

The separately authorized replacement attempt 02 ran once on the existing
closed Railway deployment `6de5c84c-e346-4fd8-bbc4-9cb766cc166e`, at unchanged
0.5 CPU / effective 499,998,720-byte memory / zero-swap limits. Its verified
durable eighth parent verdict is **`ok=false`, `child_deadline`**, at
900.162417 seconds; the process receipt records 900.067422 seconds. The owned
child was forcibly killed with return code -9, reaped, and its process group is
absent. All eight output originals are stable and match downloads, and the
parent's seven hash bindings and unchanged input/prior-original attestations
are verified.
[Authoritative deadline receipt](supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json).

| Measurement | Recorded partial evidence |
| --- | --- |
| Progress | **352/423** maximum validated economic entries; 101 events, no complete result |
| Health | 38 begun and 38 validated HTTP-200 responses; longest 95.445035 seconds |
| Loop lag | Maximum 71.129418 seconds; 179 samples over one second and 20 over five seconds |
| Artifact pages | 92 completed, zero failures; 2,178 rows / 15,583,492 wire bytes / 0.441584 seconds query wall time |
| Parent resource samples | 45; maximum sampled current 466,415,616 bytes and cumulative peak **470,597,632 bytes** |
| Sampled OOM evidence | `oom_kill` delta zero; no final child resource snapshot |

A separate **post-settlement** metadata observation records current memory
302,731,264 bytes, the same cumulative peak, `oom_kill=0`, unchanged limits and
the expected application identity/PID1 listener/cgroup correlation. It is not a
child-final snapshot and does not fill the in-trial sampling tail. Memory is
whole-cgroup, without baseline subtraction. Child RSS, CPU/anonymous/file memory
breakdowns, complete recovery read totals, final runtime mutation/provider
counters and terminal/account/held-state acceptance are unavailable without a
result event. Memory exhaustion and strategy failure are not established.

The verified outcome is a **recovery deadline failure**, with observed
responsiveness stalls. HTTPX's 60-second phase/inactivity setting is not a
60-second total-request deadline. Neither partial memory values nor progress
352 justify an extrapolated completion time or a full-resource pass.

The cooperative source/model/service candidate is **local only**. Its offline
equivalence, cancellation and fault checks do not qualify the retained prefix
under target resources. No further trial is authorized; there is no automatic
retry, cap increase, collecting deployment, authority or Start.

[PR129 production acceptance](RELEASE-PR129-ACCEPTANCE-2026-12-19.md) records merge
`82b34f4db9ab032d3e2243aaf8b378b05683fc17` and the READY verified production web
deployment. That release is separate from worker recovery acceptance; Railway
remains on its closed maintenance deployment.

## Preserved first actual-host attempt: operator-interrupted

The specifically approved retained copies were staged and sealed on the existing
closed Railway deployment6de5c84c…. The one-shot test ran at the unchanged
0.5CPU/effective499,998,720B/swap-zero profile. An Escape intended to dismiss a
file menu closed the Console at293.551s; its process original records
`operator_interrupted`. The owned child was killed/reaped, its group is absent,
and all seven output originals are stable and match the private downloads.
The first attempt has no complete result or final parent verdict. Its maximum
explicit validated economic count is46/423. Partial whole-cgroup peak468,738,048B
and sampled `oom_kill=0` establish neither full recovery nor a target resource
failure.
[Selected evidence](supabase/audits/2026-12-19-paper-hosted-trial-interrupted.json).

The partial native observations are still useful: one completed private8081 diagnostic health request
took101.692s and the explicit maximum loop lag was75.569s. These measurements
support investigating long synchronous proof work and preserving an independent
parent deadline. They are not a total-request-timeout result or a complete
resource envelope. Artifact-query time and economic recovery are separate; do
not infer that SQL offload alone would repair these stalls. Two later private
health requests took29.818s and28.198s while internal replay sequence advanced
12→28 and30→46. The101.692s request spans source completion and early replay,
so it is not a timer for a single function. The15 parent samples have their own
launch-relative clock; child events use staging-relative time and the process
receipt uses operator-relative time. Do not subtract these as one shared clock.
No final resource snapshot or process-RSS/CPU-stat breakdown was retained in
these seven files. The last health request was in flight when interrupted.

The original operator and seven receipts remain unchanged. The separately
reviewed and explicitly authorized attempt 02 subsequently reused the sealed
inputs and wrote new receipts only in its exclusive subfolder. Its durable
eighth parent verdict establishes the negative outcome above after cleanup,
seven output hashes, unchanged inputs/prior originals and final interruption/
deadline checks. No automatic retry occurred, and no additional trial is
authorized. All original limits, provenance, source/hash/clock and terminal/
held-state checks remain.

The user selected finite supervised sessions first. That choice defers continuous
checkpoint adoption if full protocol18 resource and hosted acceptance pass; it
does not qualify a new run or relax warmup, freshness or retention.
[Finite operating plan](PAPER-FINITE-SESSION-PLAN-2026-12-19.md) · [Current order](TODO.md).

## Preserved December16 local negative results

**The local whole-service recovery resource gate FAILED.** The first two full
attempts failed internal HTTP reads. A minimal forward change to the diagnostic
sampler removed idle connection reuse, allowing114 validated health replies in
the third full attempt. That attempt then exceeded the unchanged900-second
recovery limit before any economic replay. It exposes a responsiveness/deadline
problem in the actual recovery workload, not a passed recovery or demonstrated
memory-capacity failure. Every attempt and exact cleanup remain retained.

[Original negative](supabase/audits/2026-12-16-paper-worker-recovery-resource.json),
[observed TCP-reset negative](supabase/audits/2026-12-16-paper-worker-recovery-observed.json)
and [fresh-sampler full negative](supabase/audits/2026-12-16-paper-worker-recovery-fresh-probe.json)
record distinct measured results. The previous
[complete host forensic replay](PAPER-PILOT-POSTMORTEM-2026-12-09.md) remains valid
for its original scope; it does not substitute for the worker-profile gate.
No cloud deployment, migration, provider request, writer renewal or resource
increase occurred.

## Preparation completed

The fixed selector validated the accepted ordered roots and copied all **4,808
records / 100,010,546 original wire bytes**: 2,207 sources, 2,178 recipes and
423 economic entries. It selected only the documented descriptor, clock,
terminal and rescue fields. Original files stayed unchanged. The exact five-file
handoff has a separately sealed manifest; it contains no credentials or saved
environment maps.

The cross-UID dummy-file probe passed with the real image user. Colima does not
share `/private/tmp` bind sources; two earlier setup refusals are retained. The
corrected handoff uses copied read-only leaves beneath a private 0700 Dashboard
directory, without changing Colima configuration or original permissions.

The frozen adapter/driver use the cached, unchanged Linux/amd64 image, all
142 canonical worker source files and all 51 production dependencies. They
construct the actual service, source feed, store, runtime and
FastAPI/Uvicorn/uvloop stack. The canonical factory uses a five-second service
wakeup and a separately paced 30-second source feed; these are different clocks.
No prebuilt state or research class graph is assigned to the worker.

Independent source reviews and **33 synthetic guards** pass. Those guards cover
seals, exact schema, cursor/root/wire integrity, duplicate and missing records,
private-field refusal, expiry, repeated-read budgets, forbidden writes and
container ownership/cleanup. A test-fixture `/tmp` path alias was corrected;
the production path checks stayed strict. Those earlier fixture failures are
not replay results.

## Measured attempt

| Measurement | Actual result |
| --- | --- |
| CPU | 0.5 CPU, cgroup quota 50,000/100,000 microseconds |
| Requested / effective memory | 500,000,000 / 499,998,720 bytes; page rounding makes the effective cap lower |
| Swap | Disabled |
| Recovery policy | Unchanged 900 seconds / 128 MiB / 4,096 pages / 1,024 economic entries |
| Failure point | `service_recovery`, internal health GET; HTTPX `ReadError` |
| First input open to failure | 73.305737694 seconds |
| Host orchestration through process observation | 88.308062499 seconds |
| Economic entries replayed | **0** |
| Recipe inventory pages returned | 53; the source and economic replay were incomplete |
| Independent returned-read accounting | 12,546,386 bytes, including 2,123,140 metadata bytes; 61 charged pages |
| Physical input-integrity I/O | 105,538,985 bytes, reported separately from returned-read accounting |
| Partial cgroup peak / current at failure | 224,718,848 / 221,315,072 bytes |
| Partial main-process RSS peak | 177,946,624 bytes |
| OOM / write attempts / provider attempts | 0 / 0 / 0 |
| Exit / cleanup | Exit 1; exact owned container removed, absence and empty matching-label inventory verified |

These peaks cover only the partial attempt. All memory charged to the private
cgroup is included, including monitoring helpers; no baseline or inactive-file
subtraction is used. Outside VM/filesystem cache and emulation overhead are
excluded. The input had already been staged and hashed. This is neither a
cold-cache claim nor a Railway throughput or pricing estimate.

`ReadError` identifies a broken/closed stream category; it does not establish
provider failure, a 60-second timeout, insufficient memory or exhaustion of the
900-second recovery allowance. The retained diagnostic contains only fixed
failure fields and public source locations. The service had not reported a
recovery failure when the probe failed. The HTTP harness and actual service
responsiveness need separate diagnosis before another measured replay.
The failed receipt did not retain the health-request ordinal or count of earlier
successful replies. A first connection failure and a later pooled-request failure
cannot be distinguished from that receipt; the elapsed time is insufficient.

## Public-input HTTP and retention follow-up

The separate same-image `create_app(None)` first-request diagnostic **passed**:
HTTP200,289B,1.115296s request time and16.039185s total diagnostic time. It used
the same network guard, uvloop, automatic HttpTools protocol, client pool and
60-second timeout, with no private input mounted. There was no connection reuse,
retry, server error or loop error. Exact cleanup passed. This rules out a
deterministic idle first-request failure in that profile; it leaves behavior
under recovery load unresolved.
[HTTP-only receipt](supabase/audits/2026-12-16-paper-http-first-request.json).

The public parser-load case also passes:1.184476s, with16 parser turns advancing
during the request and load still active at the response. It made no retained
data read and does not establish equivalence to actual recovery.
[CPU scheduling receipt](supabase/audits/2026-12-16-paper-http-cpu-scheduling.json).

The retained-recipe-only case passes its first request in1.092754s while15 real
recipes progress. It performed the whole sealed-handoff integrity scan, then
restored only the actual recipe store beside an empty HTTP app. It stopped with
33 recipes retained after two inventory pages; that partial cache was cancelled
and never published as source or model authority. Maximum measured page wall
time was0.014490s and loop delay0.354483s in that short sample. There was no feed,
economic getter/replay, provider call or write. Exact cleanup passed.
[Recipe-path receipt](supabase/audits/2026-12-16-paper-recipe-http.json).

The three-request retained-recipe case also passes, preserving one persistent
client, the original five-second **pre-request** schedule and default keep-alive
settings. The three requests took0.993138s,0.314868s and0.327208s while the store
continued loading. The second and third responses expose the same observed
network-stream object. This observed reuse window had no server/loop error;
342 recipes were retained before cancellation and exact cleanup passed. It
does not explain the original failure or qualify complete recovery.
[Periodic-recipe receipt](supabase/audits/2026-12-16-paper-recipe-periodic-http.json).

The separately reviewed observed full-profile attempt reproduced the failure
and identified **health request5 after four validated200s**. Its exception chain
ends in `ConnectionResetError`/errno104. The request began4.827s after the prior
response and failed approximately5.033s after it, in0.206s. The default server
and sampler idle expiry are both5s. This strongly supports an idle-connection
boundary race; the server close callback and failed socket reuse were not
directly observed, so that mechanism remains an inference.
[Observed full failure](supabase/audits/2026-12-16-paper-worker-recovery-observed.json).

That attempt stopped at54.412s, with556 recipes retained,0 economic entries,
220,688,384B partial cgroup peak and no OOM. Maximum observed page wall time was
0.101680s. A7.664s startup loop delay occurred before the first healthy response;
all four prior requests subsequently passed. There was no provider or mutation
attempt, and exact cleanup passed. These facts do not establish mathematical
replay failure, a memory shortage or exhaustion of the900-second allowance.

The smallest forward repair changes only the diagnostic client's idle retention:
`Limits(max_connections=100,max_keepalive_connections=0,keepalive_expiry=5.0)`.
It keeps one client, the original polling schedule,60s timeout, fatal errors and
zero retries. A new six-request actual-recipe case **passes**, with six distinct
observed connections and active loading:0.890s,0.491s,0.496s,0.428s,0.495s and
0.495s. It stops at968 partial recipes and performs no economic replay.
[Six-request proof](supabase/audits/2026-12-16-paper-recipe-fresh-http.json).

The full fresh-probe variant preserves canonical behavior, inputs, policy,
resource caps and final acceptance checks. Its separately reviewed execution
requires the actual six-request/code/input/cleanup receipt through a strict
typed gate that also refuses invalid evidence under optimized Python. No source
transport offload or algorithm repair has been made. Both earlier failed
attempts remain immutable evidence.

## Final fresh-sampler full-profile result

The final attempt **failed with `whole_recovery_deadline` / `TimeoutError`**.
The900-second policy was unchanged; synchronous work delayed observation of the
deadline until975.105250s. Host process observation finished at988.790054s,
inside its separate1050-second outer watchdog. These are failed bounds, not an
approved extension of recovery time.

| Measurement | Actual result |
| --- | --- |
| Recovery / final phase | Incomplete source restoration; service pending, uninitialized;0 economic entries |
| Recipes / source inventory / pages | All2178 recipe originals;90 source-inventory calls;190 charged returned reads |
| Returned reads |32,572,796 wire +3,337,351 metadata =35,910,147 bytes |
| Health |114 validated200 replies; request115 cancelled with TimeoutError; final anonymous/status proof not reached |
| Longest successful health request |140.125099s with60s phase/inactivity limits, not a total-request deadline |
| Maximum observed loop delay |155.994658s; five samples exceeded5s |
| Artifact inventory SQL wall time |1.704066s total over92 calls; max page0.098189s |
| Observed cgroup / main-process RSS peak |311,484,416 /279,703,552 bytes; partial workload, no OOM |
| CPU |493,048,929 microseconds charged at0.5CPU; all9860 observed periods throttled |
| Process and cleanup |Exit1, stderr0; already stopped before exact removal; absence and empty label inventory verified |
| Providers / mutations |0 /0 |

The bounded progress log intentionally reserves64KiB for the final event. Its
normal progress output stopped at196,516B; missing later progress lines were
not treated as a stalled process. The final retained ring and counters establish
the114 replies and long delay independently of that progress cap. Maximum memory
combines direct driver and host-sampler readings, with no baseline subtraction;
an unsampled shutdown tail and outside-VM overhead are not claimed.

The loop-delay and outer timeout observations demonstrate that cooperative
cancellation did not enforce the outer900-second wall limit during this workload.
HTTPX60-second settings govern network phases/inactivity, not total request
elapsed time; request114 alone does not prove a violated hard60-second deadline.
Long synchronous source reconstruction is the leading source-level explanation;
the receipt does not identify a single hot function or prove that its entire
155.995s delay came from one function. In contrast, all measured artifact SQL
awaits together occupied only1.704s. Moving that SQLite query to a thread alone
has no evidence as a sufficient repair. More RAM is not justified by this
partial peak, and no economic/GA replay failure was reached or demonstrated.

The next slice must localize the synchronous restore units with bounded phase
and cancellation evidence, then repair responsiveness without weakening exact
source/state/hash validation, budgets, freshness or held-position semantics.
A worker thread cannot be assumed safe: cancellation must not leave an owned
restore mutating staging or accessing a closing journal. Checkpoint adoption
remains a separately reviewed candidate, not a shortcut around this failure.

A separate bounded metadata-only analysis attributes68,408,229B (**68.4%**) of
retained wire to economic originals,16,018,825B to sources and15,583,492B to
recipes. Economic entries2–239 alone contain38,127,967B, and242–422 contain
29,517,096B. Raw wire plus the512B per-row charge already totals102,472,242B;
controls, run/closing metadata, rescue and terminal bundle are additional.
[Metadata growth receipt](supabase/audits/2026-12-16-paper-original-growth.json).

That analysis selects only category/sequence/length and native-ingest clock
metadata. It does not revalidate wire semantics or the full database content
hash, measure physical table/TOAST/WAL usage, infer market-time coverage, or
extrapolate a universal MB/hour rate from this one run. A checkpoint can shorten
recovery but does not itself remove retained originals. Sustainable operation
therefore needs an economic-journal and retention review alongside source-cache
work, with original compatibility and cash/holding semantics preserved.

## Next dependency order

1. Preserve all three full negatives and the five narrower passing cases. The
   sampler-only correction passed its six-request prerequisite and eliminated
   the earlier reset in this attempt; exclusive reset causality is not proved.
2. [Localize the synchronous source-restoration bottleneck](services/vonneumann/research/paper18-recovery-quota-20261216/RECOVERY-RESPONSIVENESS-PLAN.md)
   and repair bounded responsiveness/cancellation. Prove health, Stop and900-second deadline
   behavior with public synthetic fixtures before another separately reviewed
   measured replay. Do not raise limits or count partial recovery as acceptance.
3. Rerun the complete source/feed/kernel/held/terminal case under unchanged
   quotas only after the correction and its focused proof are reviewed. The
   current local gate remains failed.
4. Declare the finite-session or continuous operating contract and its growth
   budget. A finite18 route does not intrinsically need checkpoint/HMAC/native19,
   but the failed existing recovery must first be repaired and accepted. The
   [continuation checklist](services/vonneumann/research/paper18-recovery-quota-20261216/CONTINUATION-GATES.md)
   preserves the distinct continuous-checkpoint/key/receipt requirements.
5. Implement the first closed hosted18 check, initially strict TLS/SCRAM session
   metadata with zero native dispatch. Existing canaries exercise older
   protocols; native18 getters have run-allocation/locking effects. Follow the
   [concrete hosted acceptance plan](services/vonneumann/research/paper18-recovery-quota-20261216/HOSTED-18-ACCEPTANCE-PLAN.md)
   before fresh finite authority, deployment, full hosted recovery and owner Start.
6. Continue sustainable economic-journal/storage research and safe provider
   diagnostics in parallel. Economic originals dominate retained raw wire;
   source checkpoints alone do not remove growth or prove continuous operation.

The exact Railway project, workspace, production environment and worker service
were re-verified read-only. The configured 0.5 CPU/500 MB limits and deployment
`60748965-98e6-45c2-80b0-d87f3718b8ba` remain unchanged. No other project was
accessed or modified by this investigation. No owner Start, funding, signing,
transaction broadcast, live trading or profitability claim follows from it.
