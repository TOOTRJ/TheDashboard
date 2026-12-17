# Prepared three-request retained-recipe diagnostic — December 16, 2026

**Source only; not executed.** Root must review and authorize one separate
attempt. Preserve all prior attempts and source bytes, including the executed
recipe-only diagnostic482212a8…. Do not repair the transport or rerun full
private recovery as part of this case.

The original negative recovery receipt did not record health attempt ordinals
or prior successful samples. Its failure is therefore **not established as a
first-request failure**. The idle first GET, public CPU-loaded first GET and
retained-recipe first GET each passed. The latter returned200 while restoration
was active; this does not support SQLite I/O as the unique failure cause.

The next narrow discriminator preserves the primary trial's **persistent HTTPX
client and original periodic schedule**, making at most three fixed health GETs
and stopping at the first error. It is not a retry of a failed request.

## Exact scope and dependencies

NEW recipe_periodic_http_diagnostic.py is a forward source copy of the held
recipe-only diagnostic, SHA-256
`482212a8285bfae6de4dff5497cf8a2f1ceb10e935c34397f69be21abdf1f58e`.
The old file is never edited or imported by this new case. The underlying
adapter905eb513… and trialc52c11fb… stay unchanged. Runtime verification remains
the exact reviewed142-file image and locked production dependencies.

Use three explicitly inspected read-only leaves only:

- `/trial-code`: the existing adapter.py, trial.py and runtime-manifest.json.
- `/diagnostic`: this NEW source and exact http_diagnostic.py reference,
  SHA-256`2b264c47e3331004b528559cab6c9017ba052197afe619d7ed1df8851e29f3f1`.
- `/trial-input`: the existing five sealed copied files; external manifest seal
  `e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293`.

No parent ssl/original/config/credential mount or provider environment exists.
The constructor's whole-five-file integrity read, all4,808 metadata rows and
terminal/rescue outer-wrapper validation are explicitly timed. After that,
semantic work is solely `SourceRecipeStore.restore` over artifact_inventory.
There is no config_and_binding, feed, numeric candidate decode, economic
getter/scan/replay, provider, remote SQL or mutation. Module imports are not
claimed to avoid importing model-related definitions.

## Schedule and instrumentation

1. Start the timer before the first handoff stat/open. Complete the unchanged
   constructor integrity check; construct actual maintained store/app(None).
2. Launch the server, unchanged store restoration and lag monitor on one uvloop.
   Create ONE HTTPX AsyncClient around the entire polling loop, with
   trust_env=false, follow_redirects=false, timeout60, and default connection
   pool/keep-alive. Keep Uvicorn one-worker, concurrency32, shutdown20, default
   keep-alive5 and actual auto-selected protocol. No added network retry.
3. Set `last_health=0`. On each0.25-second polling turn capture
   `elapsed=monotonic-first_input_start`. If the server has started and
   `elapsed-last_health>=5`, record the ordinal and prior success count BEFORE
   awaiting GET. After a validated successful response, set
   `last_health=elapsed` from BEFORE that request, exactly as the frozen primary
   trial does. Do not replace this with response time or unconditional sleep5.
4. Record begin/end elapsed, previous scheduling value, idle time after the
   previous successful response, HTTP duration/status/size, current progress,
   active task state, loop lag and aggregate/max page wall/CPU. On a successful
   reply, report whether its `network_stream` object is the identical object
   returned with the prior success. At most three held references avoid object
   ID reuse ambiguity; no pool internals/socket operations are changed.
5. Stop on the FIRST exception or invalid response and preserve that attempt's
   ordinal, successes, last successful ordinal/time and safe cause chain.
   If all three succeed, stop the recipe task after request3. If the store
   completes before all three can start, report that explicit condition rather
   than pretending the remaining requests ran under load.
6. Cancel/wait only owned tasks. Close SQLite only after its same-thread store
   task has exited. Independently verify file identities and no forbidden
   adapter call/provider/mutation. Shut down only this server/container.

Timing/page wrappers add no await/yield inside the frozen artifact query and
make no query/parser/thread/executor changes. The0.25-second lag monitor and
bounded JSON event writes are explicit diagnostic instrumentation, not proof
that scheduling exactly duplicates the original full-service workload.

## Bounds and output

Keep the same immutable Dashboard image, .5CPU, requested500,000,000-byte memory
cap / actual499,998,720-byte page-rounded cap, swap0, networknone, UID10001,
read-only root, cap-drop/no-new-privileges and128 PIDs. In-process body150s and
host200s remain the separately reviewed diagnostic bounds, not changes to the
production900s recovery policy. Frozen128MiB/4,096-page read bounds and actual
maintained store RecoveryPolicy are unchanged. Await deadlines are cooperative;
host deadline and exact-ID/label cleanup bound a blocked process.

At most **nine** normal JSON events: whole-handoff, store-start, three begin/end
pairs and final result. The NEW root-owned operator must allow at least nine
(e.g.12), keeping its byte bound. Never reuse/edit the prior operator's8-event
limit. No raw exception message/body/config/locals are emitted. Safe cause
types, public sites, counters, durations and direct cgroup metrics only.

`ok=true` means this narrow case completed its three validated GETs without a
forbidden operation, observed error, deadline or cleanup failure. The separate
`all_health_samples_under_active_restore_observed` flag additionally requires
each response while restoration remained active and positive recipe progress
during every request. Same-stream=false or null is not labelled a failure or
proof that no connection reuse occurred during a failed request.

If a later request fails, the trace tests a narrower periodic-client interaction
but does not uniquely establish pool reuse as the cause. If all pass, this
particular hypothesis remains unconfirmed; it does not qualify full recovery,
hosted TLS, owner acceptance, native authority or unattended continuity. No new
transport repair, private full replay or alternative-arm matrix is authorized
by this preparation.
