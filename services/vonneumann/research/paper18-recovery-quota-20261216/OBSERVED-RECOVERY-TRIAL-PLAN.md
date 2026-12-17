# Prepared observed full-service recovery trial — December 16, 2026

**New source prepared; no private execution.** Root must review and separately
authorize one fresh, uniquely owned attempt. The original negative attempt and
all narrower diagnostic receipts remain immutable. There is no automatic retry.

## Why this is the next narrow step

The primary full-service trial returned ReadError, but did not preserve health
attempt ordinals or successful-sample count in its negative receipt. Its failure
cannot be established as the first GET, a60-second timeout or a pool-reuse fault.
Idle HTTP, public parser CPU, one actual-recipe health GET and three periodically
scheduled actual-recipe GETs all passed. The latter observed repeated stream
identity and active restoration. Those passes do not explain the full-service
failure; they provide no basis for changing the adapter, CPU/memory allocation,
freshness thresholds or native policy.

The next experiment repeats the full **context**, once, with enough bounded
instrumentation to identify the failing request and recovery stage if it fails.
It is a new diagnostic version rather than a hidden retry or claimed repair.

## Forward-copy contract and code leaf

NEW trial_observed.py is an explicit forward copy of the exact parent trial.py:
`c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb`.
The parent file is not edited or imported. The adapter remains exactly
`905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0`.
The original resource operator182e4af6… is not edited. Root owns a NEW operator.

The new read-only `/trial-code` leaf contains exactly:

- adapter.py — unchanged905eb513…;
- trial_observed.py — this reviewed new source;
- runtime-manifest.json — unchanged
  `8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8`.

The new file's CODE_NAMES and public traceback basename explicitly use
trial_observed.py. Entrypoint is
`python -I -B -c "import sys;sys.path.insert(0,'/trial-code');import trial_observed;trial_observed.main()"`.
This is not a silent replacement of c52 under its old basename. Root's new
operator must validate this literal leaf itself; it must not change the old
operator's globals or source. Only code/helper metadata may be reused.

`/trial-input` is the existing five-file sealed curated leaf. Its external
INPUT-MANIFEST.json SHA remains
`e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293`.
No recuration, original export/body mutation, new source, private configuration,
parent ssl mount, credential/environment mount or current authority is needed.
Use the same readonly-mode, ownership/symlink and exact mount inspections as the
first trial. The new attempt stores its own source/input/image seals before
dispatch. An uncertain create is reconciled by exact original label/ID, never
replaced by a fresh automatic attempt.

## Unchanged behavior and acceptance

- Same immutable reviewed Dashboard image and142-file runtime, interpreter,
  production lock/dependencies, UID10001, .5CPU, networknone, no published ports,
  readonly root, cap-drop/no-new-privileges and128 PIDs. Requested500,000,000-byte
  memory limit remains actual499,998,720 after page rounding, with swap0.
- Same900-second first-input-open-through-settled resource policy,128MiB fetched
  read budget,4,096 pages and1,024 economic entries. No cap increase. Root's
  separate1050-second host bound and owned cleanup remain unchanged. Synchronous
  CPU stages are not preempted by asyncio; the host bound is independent.
- Same exact bootstrap configuration from retained originals, canonical image
  SourceRecipeStore, ProspectiveSourceFeed, ProspectivePaperService and API.
  Service interval5/feed interval30 remain unchanged. No mathematical/state
  import, HMAC checkpoint, source restamp, fresh credential or provider call.
- Same one persistent HTTPX client, trust_env=false, redirectsfalse, timeout60,
  original `elapsed-last_health>=5` schedule and `last_health=elapsed` captured
  BEFORE each successful request. No request retry, ignored HTTP error, fallback
  client, altered pool/keep-alive or alternative-arm matrix.
- Same Uvicorn/uvloop one-worker, concurrency32, graceful shutdown20 and default
  HTTP protocol/keep-alive selection. The log level and network guard stay as
  in c52; no new log formatter, HTTP trace hook or network audit override.
- Same partial-projection guard, fully verified423-entry terminal recovery,
  exact head/after-state equality, model revision424,8 current accounts,
 2 held positions,8 aborted/unscored assessments, stopped terminal state,
  no reconciliation/failure, unchanged expiry and zero mutations/providers.
  All of these existing acceptance predicates must still pass.

## Explicit diagnostic additions

1. **Health bookkeeping before await.** Increment an attempt ordinal before
   every periodic/final health GET and retain the preceding validated success.
   Keep returned responses separate from validated successes: an HTTP500 or
   failed response validation cannot be labelled successful. Record begin/end
   elapsed, pre-request schedule value, request duration/status/size and safe
   recovery context. Capture whether the final anonymous-status GET started and
   which status it returned so that failure cannot be mislabelled a health GET.
2. **Last-eight rings.** Retain at most8 health attempts and8 artifact read
   records in memory; totals continue beyond eight. Update these even after the
   progress-output cap suppresses later events. No per-entry history list or
   unbounded response log is added. A failure preserves its ordinal, earlier
   successful count/last success, type and safe cause chain.
3. **Artifact-page timings.** A composing store journal delegates the exact
   original artifact_inventory await/query/returned rows with no inserted yield
   or thread. It measures page wall/process CPU, row/wire count and aggregate
   maxima. The service/feed journal stays the original archive; get/put artifact
   delegation retains its original denial/count behavior. This is bookkeeping,
   not an async transport repair. Page wall includes CPU/scheduling/I/O and is
   not labelled I/O-only time.
4. **Loop-lag sampler.** One owned .25-second sampler records counts and
   aggregate/max lag, with no new latency SLA. It is cancelled during cleanup;
   no canonical class, clock, task or object graph is monkeypatched.
5. **Safe context and errors.** Context contains only fixed service phase,
   initialized flag, replayed-entry/recipe/rolling-mark counts and aggregate
   timings. Exception output is class names, bounded numeric errno and
   allowlisted public basename/function/line only, with at most8 cause levels.
   No raw messages, args, locals, source lines, bodies, URLs with keys or graph
   dictionaries are logged.

Per-health progress emits only the current attempt to limit added serialization.
The final observation includes both complete last-eight rings and is bounded to
32KiB before being included in the existing **64KiB final event**. The existing
512-event/262,144-byte total cap reserves64KiB/one event for the final result.
Once progress is suppressed, the bounded rings still update. Diagnostic
bookkeeping is charged to this cgroup and900-second elapsed measurement; the
instrumented workload is not claimed timing-identical to an uninstrumented
worker.

## Offline source validation and release boundary

NEW test_trial_observed.py is a public metadata-only helper/source suite. It
does not invoke main, open inputs, import configured app code, run Docker or
make HTTP/provider calls. Eleven cases pass on pinned isolated CPython3.12.14:
exact paging delegation/no extra yield, empty/failure/denial accounting, bounded
rings, before-await vs validated-success semantics, safe exception suppression,
and retained final result after the progress cap. AST comparisons pin the
original client/schedule, feed/service/HTTP configuration,900-second timeout,
and eight existing terminal/economic/resource acceptance guards.

Only a separately reviewed root-owned attempt can produce the next measurement.
A pass may qualify this **offline stopped-run** full-service resource case under
its stated local image/quota/input conditions. It does not prove open-run
collection continuity, native TLS authorization, hosted performance, owner
browser acceptance, a cold filesystem cache or indefinite operation. A failure
is preserved without automatic retry; its new evidence determines the next
specific repair rather than authorizing one in advance.
