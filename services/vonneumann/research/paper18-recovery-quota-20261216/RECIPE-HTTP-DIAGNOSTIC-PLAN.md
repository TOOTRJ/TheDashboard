# Prepared retained-recipe HTTP discriminator — December 16, 2026

**Source prepared; not executed.** Root must independently review and authorize
one new, uniquely owned attempt. This is not a retry of the full recovery trial.
The failed trial and both successful public HTTP diagnostics remain unchanged.

## Question and smallest useful scope

The primary attempt failed on its first health GET while recipe restoration was
still active. An idle app(None) GET and a cooperative public JSON-parser load
both passed. The remaining concrete difference includes frozen adapter
`artifact_inventory`: an async method that synchronously queries SQLite and
hashes/decodes a whole page on the same uvloop. The real PostgreSQL transport
awaits I/O. This is a transport-fidelity gap, **not a proven failure cause**.

Use the actual retained recipe wires and the actual maintained
`SourceRecipeStore.restore` with the unchanged forensic adapter. This avoids
building a large synthetic SQLite corpus whose physical layout and recipe
shapes would only approximate the failure. It isolates the specific stage
observed in the failure without running the feed or mathematical replay.

## Exact read and mount boundary

Three read-only leaf mounts, no parent directory or credential mount:

1. `/trial-code`: exactly adapter.py, trial.py, runtime-manifest.json from the
   existing frozen code copy. SHA-256 respectively:
   `905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0`,
   `c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb`,
   `8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8`.
2. `/diagnostic`: exactly the NEW recipe_http_diagnostic.py and unchanged
   http_diagnostic.py helper. The latter is 10,056 bytes with SHA-256
   `2b264c47e3331004b528559cab6c9017ba052197afe619d7ed1df8851e29f3f1`.
3. `/trial-input`: exactly the already-curated originals.sqlite3,
   descriptor.json, terminal.bin, rescue.bin and INPUT-MANIFEST.json copies.
   The external manifest seal remains
   `e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293`.

The root-owned operator must inspect literal mount source/destination sets,
read-only flags, non-symlink regular-file metadata and held hashes before start.
Only the copied leaves are mounted; no original export path, .env, private
configuration, selector seal, parent ssl directory or shared tool profile.
The manifest hash is public metadata passed as TRIAL_INPUT_MANIFEST_SHA256;
there is no credential environment or secret argv.

**Integrity setup reads the whole five-file handoff.** Frozen open_inputs hashes
the entire SQLite file, validates metadata for all 4,808 rows, reads the
descriptor and parses the terminal/rescue outer JSON wrappers. Those bytes are
not claimed to be recipe-only filesystem reads. Their wall/CPU time and
integrity-file bytes are separately reported. No config_and_binding, economic
scan/get, numeric candidate decode or model transition is called afterward.

## One case and fixed behavior

- Verify the same 142-file runtime/locked dependencies and immutable image
  `sha256:ff65dcc9a8d56f61b82aadc49f1d1b2fb354c7d7579cc16e9fe3d10dd9d15f33`
  with its existing Dashboard ownership label. No new build/fallback image.
- Same network-none, read-only, UID10001, cap-drop/no-new-privileges, 128 PIDs,
  0.5 CPU, requested 500,000,000-byte memory limit with observed page-rounded
  499,998,720-byte cap, swap zero. No ports published.
- Time begins before the first handoff stat/open/hash. Keep the frozen
  adapter's 128 MiB/4,096-page/900-second bounds and the maintained store's
  unchanged RecoveryPolicy. The **diagnostic** has a 150-second first-open
  in-process body bound and a 200-second root-owned host bound. This does not
  revise the production recovery policy. Await deadlines remain cooperative;
  the host deadline/owned cleanup bounds a blocking or unresponsive process.
- Construct actual SourceRecipeStore only, with a small composing journal proxy
  that delegates `await archive.artifact_inventory` unchanged. No added yield,
  query change, executor, thread, monkeypatch or replacement parser. Record
  aggregate/max page wall and process CPU, page count, returned row/wire count
  and last cursor; never log recipe/body/metadata dictionaries.
- Start the actual Uvicorn app(None) and store restoration on the same uvloop.
  Preserve one worker, concurrency32, graceful shutdown20, HttpTools auto
  selection, default server/client keep-alive, HTTPX trust_env=false,
  follow_redirects=false and 60-second request timeout. Use the original
  elapsed-since-input >=5-second first-health scheduling condition, with no
  previous request or connection reuse and no retry.
- Require the store to be active with positive retained progress at first GET.
  Record progress and task activity at response, and a 0.25-second loop-lag
  sampler's aggregate/max lag. No new health SLA is invented. If restoration
  finishes before the first GET, report that fixed inconclusive condition.
- After the first request settles, stop restoration if still active; do not
  continue to feed/source derivation/economic replay. Cancel only owned tasks,
  await their exit, close SQLite only after the store task has stopped, then
  shut down the owned server. Normal output is emitted after cleanup. A
  diagnostic success after >150 seconds is refused. Root still enforces its
  independent 200-second host deadline and exact-ID/ownership cleanup.

The outer body timeout can expire before shutdown. Cleanup has a separate
bounded wait (25 seconds plus a two-second cancellation wait); therefore a
failed diagnostic may report after150 seconds, while a successful result may
not. The host200 bound is the final independent process bound.

## Allowed output and interpretation

One bounded result plus at most four progress JSON events; no raw exception
messages, bodies, row identities, timestamps from records, URLs with keys or
locals. Use allowlisted public traceback sites, exception-type cause chains,
numeric errno, fixed phases, audit destination-denial counts, safe server/loop
error counts, cgroup/RSS counters, setup/page/HTTP durations and recipe counts.

The expected complete recipe inventory is 2,178 rows / 15,583,492 wire bytes /
global cursor4,161. If the diagnostic stops after its request, partial in-memory
recipe count is reported as partial and never published as model or provenance
authority. All mutation/provider counters must remain zero and adapter call
names must be only inventory_metadata/artifact_inventory. A valid HTTP200 that
arrives after restoration ends is distinguishable from a response while active;
the `health_under_active_restore_observed` flag additionally requires positive
retained progress during the request.

A failure would reproduce a narrower storage/recipe/HTTP interaction, not prove
SQLite I/O uniquely caused it. A pass would rule out this one exact narrower
case, not explain the original failure or qualify full-service recovery. Page
wall time includes CPU, scheduling and file reads; it is not an I/O-only metric.
Already-hashed/page-cached input is not a cold-cache experiment. This diagnostic
does not qualify hosted TLS, actual native authorization, full replay, owner
authentication, source provenance or unattended continuity.

## Next action after evidence, not before

Root reviews the NEW source and held plan, preserves its one-attempt original,
then separately authorizes execution. No public filler corpus is needed now.
Only if this evidence supports a transport repair should a NEW async forensic
adapter be designed: one owned worker/connection, serialized reads, tracked and
shielded completion, cancellation/close fence and unchanged budgets, with all
discarded executed reads charged. Bare to_thread or a shared executor is not a
substitute. Neither the measured905 adapter nor canonical classes/clocks/state
may be silently changed.
