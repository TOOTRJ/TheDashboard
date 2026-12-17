# Prepared fresh-connection probe variants — December 16, 2026

**Source prepared only.** Neither new variant has been executed by this lane.
Root must review each source/operator and separately authorize its attempt.
The narrow six-request case comes first; a pass is a prerequisite for considering
the new full-service resource attempt. There is no automatic progression/retry.

## Evidence and the one intended behavior change

The observed full-service attempt identified health request5 after four validated
200 responses. Its safe chain ended in ConnectionResetError errno104, and failure
occurred about5.033 seconds after the prior response. This is strongly consistent
with a pooled connection reaching the server's default five-second idle-close
boundary. The actual server-close event was not captured, so exclusive causality
is not asserted. It was not a demonstrated60-second timeout or memory exhaustion.
Earlier idle, CPU-loaded and retained-store cases, including observed successful
connection reuse, remain valid evidence rather than being discarded.

Change **only the trial's local health/anonymous-status sampler client** to:

```python
httpx.AsyncClient(
    trust_env=False, follow_redirects=False, timeout=60,
    limits=httpx.Limits(
        max_connections=100, max_keepalive_connections=0, keepalive_expiry=5.0
    ),
)
```

There is still one AsyncClient, and no retry, ignored error, fallback, artificial
clock or new health SLA. HTTPX0.28.1's configured pool has no retained idle
connections and default transport retries0. Each successful request releases its
connection rather than reusing it later. The provider transports, maintained
worker, native protocol, mathematical model and trading policy are unchanged.

## Gate1: six actual-recipe health requests

NEW recipe_fresh_http_diagnostic.py is a forward copy of periodic source
`073ba7d60af2b480f4379f9085a2807ebe262fd17e7c2c0a1d4bc2122e9e6624`.
Differences are six fixed requests, the explicit Limits above, fresh-stream
proof and truthful filename/provenance/policy metadata. Do not edit/import the
old source as a replacement or overwrite any old attempt.

Keep the same five-file integrity setup, actual frozen905 artifact inventory,
maintained SourceRecipeStore, app(None), page/lag observations, original
pre-request five-second schedule, sixty-second request timeout and fatal error
handling. No feed, configuration selection, economic getter/replay, source
restamp, provider or mutation is introduced. The six GETs are fixed samples,
not six attempts to replace a failed request; stop on the first error.

Retain at most six non-None response network_stream objects. Refuse a reply if
its stream is any previously retained object, including a non-adjacent one.
Report same-stream-as-last and distinct-from-all-prior booleans. This proves
the installed client returned distinct observed stream objects on successful
responses; it does not by itself prove why an earlier connection reset.

Same150-second diagnostic body /200-second host bounds, with bounded cleanup;
no production900-second policy change. Normal output has15 JSON events, so the
NEW operator must allow at least15 (suggest16 or20) while retaining byte limits.
Its literal mounts remain three read-only leaves:

- `/trial-code`: the old exact adapter.py905, trial.pyc52 and manifest815;
- `/diagnostic`: NEW recipe_fresh_http_diagnostic.py and the held10,056-byte
  http_diagnostic.py reference2b264c47…;
- `/trial-input`: the existing five sealed copied files, manifest SHA
  `e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293`.

Only source/plan is currently prepared. A narrow pass requires all six validated
200 replies with distinct stream objects, zero forbidden operations/errors,
and correct cleanup. The separate active-restoration/progress flag must remain
truthful; no inactive reply can be labelled active-load proof.

## Gate2: separately reviewed full-service resource attempt

NEW trial_fresh_probe.py is a forward copy of observed source
`b291d4bebf3ed712bc0ea9c383c54d6a0f1c316753de49746793952d6cc52c32`.
All existing function bodies are identical after removing the one new Limits
keyword, apart from the public observations metadata describing provenance and
connection policy. The new source filename/public basename and code-leaf
allowlist are explicit; the old trial_observed.py remains untouched.

The NEW full code leaf contains exactly adapter.py905, trial_fresh_probe.py and
runtime-manifest.json815. Entrypoint imports trial_fresh_probe and calls main;
no parent source is substituted under an old basename. Root owns a new guarded
operator and attempt, reusing the existing sealed input leaf without recuration.
It must validate exact mount identities, source/image/input pins and ownership
before dispatch, with exclusive one-attempt originals and exact-ID cleanup.

Keep the unchanged142-file runtime, immutable reviewed image, production lock,
canonical configuration/source/kernel/service/API graph, final423-entry/model424
equality and all retained economic/terminal assertions. The original client
scope also includes the final anonymous-status probe, so that GET receives the
same explicit Limits; its401 acceptance predicate remains unchanged.

The resource policy remains first-input-through-settled900 seconds,128MiB,
4,096 pages and1,024 entries; host1050 seconds. Same .5CPU, requested500,000,000
bytes / actual499,998,720 after page rounding, swap0, UID10001, networknone,
read-only root,128PIDs, no ports, cap-drop/no-new-privileges. No idle-connection
cache is added to a second client; no error is retried or ignored. The existing
last-eight health/read rings, safe cause chain, phase counts, .25lag sampler and
64KiB final-event reserve remain in place. Bookkeeping overhead is charged to
the measurement. Nothing is installed into the production worker or database.

A successful resource result would qualify this bounded **local stopped-run
offline recovery case** with the sampler mitigation. It would not prove live
provider/native TLS performance, open-run continuity, owner browser acceptance,
cold filesystem cache or indefinite operation. A failure remains immutable and
requires a new evidence-based decision, not an automatic next attempt.

## Offline tests and limits of those tests

NEW test_fresh_probe.py runs12 public tests on pinned isolated CPython3.12.14:

- exact function-body comparison with b291 after normalizing only Limits/public
  metadata, preserving every original economic/resource acceptance predicate;
- one client and literal100/0/5.0 limits with unchanged60s/trust_env/redirects;
- six fixed samples, exact old scheduling predicate/pre-request timestamp, and
  refusal of missing or reused/non-adjacent stream identity;
- installed HTTPX0.28.1 pool configuration and transport retries0, with no
  request or connection opened;
- the prior eight metadata-only bookkeeping tests against the new unchanged
  helpers, including safe output, bounded rings and reserved final result.

These tests do not execute an HTTP request, Docker, the private handoff, source
provenance or model replay. Their old helper-test dependency is explicitly
SHA-pinned; no portability/CI-discovery claim is made for this local research.
Root/peer source review and the narrow actual-data measurement remain separate
gates before any full resource run.
