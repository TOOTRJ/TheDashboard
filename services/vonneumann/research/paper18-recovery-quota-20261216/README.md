# Stopped-prefix worker recovery resource trial

The user authorized preparation and bounded recovery resource work on December 16,
2026. This directory implements the next step of PAPER-02/05. Each attempt has
separate reviewed source, an exclusive execution latch and immutable receipts. The December 14
plans and earlier failed image preflights remain unchanged historical evidence.
This is an offline experiment against the retained, terminal protocol18 run;
it does not grant fresh writer authority or change a cloud service.

## Scope and handoff

The measured process uses the existing immutable Linux/amd64 image, its actual
canonical service/feed/store/runtime and FastAPI/Uvicorn/uvloop stack. It reads
the complete retained 423-entry prefix and genuine source/recipe originals
through a read-only forensic adapter. It must independently reconstruct the
state, settle stopped, match the original terminal entry, and attempt no provider
request or mutation. A match with an imported after-state is not acceptance.

The input contract has five files: `originals.sqlite3`, `descriptor.json`,
`terminal.bin`, `rescue.bin`, `INPUT-MANIFEST.json`. The manifest hashes four
payloads; its own final hash is sealed outside the mounted input. No private
environment, variables, credentials, host profile, or arbitrary snapshot map
enters the container. Original evidence is left untouched. The reviewed selector
uses explicit fields and bounds, verifies the public accepted category roots,
and creates a new fixed-schema database.

The handoff uses a host-owned **0700 outer directory under ignored `ssl/`**.
Only its dedicated `code` and `input` leaves are mounted read-only. Those copied
leaves are 0555 and their copied single-link files 0444 so image UID/GID10001 can
read them. Host privacy depends on the outer directory, whose ownership, lack of
ACLs and mode are checked. This explicitly replaces the earlier proposed blanket
0600 copy contract; original files retain their existing 0600 permissions.
No parent `ssl` directory is mounted.

The public dummy-file probe proved this cross-UID layout with the actual image
and resource profile. Two preceding setup refusals are preserved: the first
discarded its Docker error, and the instrumented second established that Colima
does not share `/private/tmp` bind sources. They read no private originals and
created no container. Moving only the new copied handoff beneath this existing
shared `/Users` tree required no Colima configuration or resource change.

## Resource interpretation

Requested limits are 0.5 CPU and 500,000,000 bytes; the measured Linux page-rounded
memory ceiling is **499,998,720 bytes**, with swap disabled. The source recovery
policy stays at 900 seconds, 128 MiB returned wire bytes, 4,096 pages and 1,024
economic entries. The driver additionally bounds first input open through final
settling to 900 seconds. Host orchestration has a separate 1,050-second limit.
There is one exclusive attempt latch and no automatic retry, image pull/build,
cap increase, alternate interpreter, truncated history or clock rewrite.

Use direct cgroup peak/current/stat/events and CPU usage/throttling, plus the
process RSS peak. The in-cgroup monitoring helpers contribute to those charges.
Input was staged and hashed on the host before launch. The result covers all
memory charged to this cgroup; it does **not** establish cold-cache disk latency
or include outside Colima/VM filesystem cache, host orchestration, Docker daemon,
or emulation overhead. The cached image is amd64 on an Apple-silicon host;
throughput is not a Railway throughput or pricing prediction.

## Result boundary

Even a successful result proves this complete **already stopped prefix** with
retained held-position records. It does not prove fresh native TLS/authentication,
active-writer Stop preparation/apply, uncertain commit reconciliation under these
quotas, or resumed sampling. Recovery blocks collection; an actual post-seed
minute gap can close the current cohort. A finite-session contract and continuous
operation remain separate acceptance decisions. Neither local result authorizes
funding, signing, transaction broadcast or live trading.

Private attempt/process/cleanup receipts retain original failures and bounded
diagnostics. The first attempt **failed at an internal health GET**, with
HTTPX `ReadError`,73.306s after input opening and before economic replay. It had
no OOM, write or provider attempt;224,718,848B is a partial cgroup peak. Exact
container cleanup passed. This is not full resource acceptance. See the
[negative receipt](../../../../supabase/audits/2026-12-16-paper-worker-recovery-resource.json)
and [investigation](../../../../PAPER-WORKER-RESOURCE-TRIAL-2026-12-16.md).
The frozen `adapter.py`/`trial.py` and original attempt remain unchanged.
Subsequent diagnostics and separately reviewed attempts are indexed below; no
source is substituted under an earlier basename or old receipt overwritten.


## Current outcome index

The preparation plans are frozen historical records. Their “prepared only” or
“not executed by this lane” wording describes the authoring stage, not the current
execution status below. The operators and drivers are research tools with fixed
local paths and source pins, not maintained deployment commands. Earlier
assert-based operator guards remain byte-exact evidence; do not reuse them
without renewed review or under optimized Python. The latest full operator uses
explicit prerequisite exceptions and has normal and optimized fault coverage.

| Case | Outcome and exact scope | Public receipt |
| --- | --- | --- |
| Original full profile | Failed internal HTTP read at73.306s;0 economic entries; no OOM | [Original negative](../../../../supabase/audits/2026-12-16-paper-worker-recovery-resource.json) |
| Idle HTTP first request | Passed200 with no retained trading input | [Idle](../../../../supabase/audits/2026-12-16-paper-http-first-request.json) |
| Public parser workload | Passed200 during active public-data parsing | [Parser](../../../../supabase/audits/2026-12-16-paper-http-cpu-scheduling.json) |
| Actual recipe first request | Passed200 during partial real store restoration | [Recipe](../../../../supabase/audits/2026-12-16-paper-recipe-http.json) |
| Actual recipe three pooled requests | All200; observed connection reuse; partial store only | [Periodic](../../../../supabase/audits/2026-12-16-paper-recipe-periodic-http.json) |
| Observed full profile | Failed health request5 after four200s; TCP reset errno104;0 economic entries | [Observed negative](../../../../supabase/audits/2026-12-16-paper-worker-recovery-observed.json) |
| Actual recipe six fresh connections | All200 with distinct observed streams and active partial restoration | [Fresh sampler](../../../../supabase/audits/2026-12-16-paper-recipe-fresh-http.json) |
| Fresh-sampler full profile | Failed900s deadline, observed975.105s;114 healthy replies;0 economic entries; no OOM | [Fresh full negative](../../../../supabase/audits/2026-12-16-paper-worker-recovery-fresh-probe.json) |
| Metadata-only original growth | Economic originals account for68.4% of retained raw wire | [Growth](../../../../supabase/audits/2026-12-16-paper-original-growth.json) |

The reset timing strongly supports a five-second idle-connection boundary race;
the failed socket reuse and server close callback were not directly captured.
The forward repair changes only the diagnostic sampler's idle connection
retention. It does not change provider/database transports, service or algorithm
logic, request timeout/retries, recovery admission or resource ceilings.

The focused tests are outside ordinary worker discovery and were run explicitly:
33selector/adapter guards,11observed-driver tests,3cleanup fault tests,14fresh
sampler tests, and11mandatory receipt-gate tests in normal and optimized Python.
These are synthetic source/contract checks, distinct from the actual measured
replays. See [the current investigation](../../../../PAPER-WORKER-RESOURCE-TRIAL-2026-12-16.md)
and [continuation dependencies](CONTINUATION-GATES.md).

The fresh full result records155.995s maximum loop delay and a140.125s successful
health request with60s HTTPX phase/inactivity limits. Those limits are not a
total-request deadline; the late outer900s timeout is the wall-bound failure. Repair source-restoration
responsiveness/cancellation before another quota attempt. The subsequent hosted
slice is specified in [HOSTED-18-ACCEPTANCE-PLAN.md](HOSTED-18-ACCEPTANCE-PLAN.md);
it begins with metadata only and cannot substitute for failed local acceptance.
The allowlisted final publisher has eight additional synthetic privacy/pin/
negative-result tests; it does not rerun or open the retained input data.

[The source-responsiveness repair plan](RECOVERY-RESPONSIVENESS-PLAN.md) records
the localized boundary, distinct resolver hazard and bounded profiling/test order.
