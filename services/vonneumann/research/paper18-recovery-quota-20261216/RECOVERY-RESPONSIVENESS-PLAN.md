# Recovery responsiveness: failed gate and next slice

## Current state — December 19, 2026

The separately authorized actual-host replacement attempt 02 **failed the
unchanged 900-second child deadline** on the existing closed Railway deployment
`6de5c84c-e346-4fd8-bbc4-9cb766cc166e`. Its verified durable parent verdict is
negative at 900.162417 seconds. All eight output originals are stable and match
downloads; the owned child was forcibly killed/reaped and its group is absent.
The maximum validated sequence is **352/423**, with **101 events and no complete
result**. All **38 health requests** completed with validated HTTP 200; maximum
request duration is **95.445035 seconds** and maximum loop lag **71.129418
seconds**.
[Authoritative deadline receipt](../../../../supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json).

The 45 in-trial parent samples record cumulative whole-cgroup peak
**470,597,632 bytes**, maximum sampled current 466,415,616 bytes and sampled
`oom_kill` delta zero. A **separate post-settlement observation** records current
302,731,264 bytes, the same cumulative peak and `oom_kill=0`, with unchanged
limits and the expected application identity/listener/cgroup correlation. There
is no child-final resource snapshot, complete read-budget or terminal/held-state
proof. These measurements establish neither memory exhaustion nor recovery
acceptance, and no complete-prefix completion time is extrapolated.

The first hosted attempt remains preserved as an **operator interruption at
293.551 seconds with 46/423 validated entries**. Its seven originals and partial
scope are distinct from attempt 02's completed deadline measurement.
[First-interruption receipt](../../../../supabase/audits/2026-12-19-paper-hosted-trial-interrupted.json).

[PR129 production acceptance](../../../../RELEASE-PR129-ACCEPTANCE-2026-12-19.md)
records merge `82b34f4db9ab032d3e2243aaf8b378b05683fc17` and the READY production
web deployment. Railway remains closed. The new cooperative source/model/service
candidate is **local only**; offline tests and source review provide no
full-resource acceptance. **No new trial is authorized**, and none runs
automatically.

The current implementation work keeps the same cumulative recovery budget,
types, wires, hashes, clocks, native proofs, overlap/held-state checks and two EMA
genes. Shared cooperative proof steps and the exact runtime-held scoped resolver
address scheduling and redundant reconstruction. Local equivalence, mutation,
cancellation, Stop and publication checks must finish before review/CI and any
separately authorized target-resource measurement. No bare thread offload,
checkpoint import, resource increase, fresh authority or Start is implied.

## Preserved December 16 source review

The sections below preserve the original failed-local-run analysis and proposed
sequence. Source line references describe frozen runtime `50f01a12…`, not the
unreleased cooperative candidate. The original profiling/preparation wording is
historical; it does not supersede the actual-host outcome or authorize a replay.

December 16, 2026. Source review only at that time; preserve all original sources
and receipts.

The public fresh-probe receipt (SHA `103905bff0a881022b2b74f348e05f1d60b149dbfb827e809ed9aec76971bc28`) FAILED: 975.105s versus the unchanged 900s gate, 155.995s maximum loop lag, 114 validated health responses, zero economic entries, no OOM, 311,484,416B peak and verified cleanup. HTTP request 114 took 140.125s; request 115 ended in TimeoutError. HTTPX timeout=60 specifies connect/read/write/pool phase or inactivity limits, not a 60s total request deadline: 140s alone does not prove a timeout violation. The independent loop lag demonstrates starvation; asyncio deadlines cannot fire during synchronous work, so 975s cannot count as passing 900s.

## Historical source localization

Service `_recover` (prospective_service.py:304–339) awaits feed restoration before economic replay. All 2,178 recipes and 90 source-inventory adapter calls completed, but no get_source/seal read or economic scan occurred. Artifact paging took 1.704s wall/.874CPU, max98ms; SQLite offload is not the supported next fix. Returned35.91MB was below128MiB.

Feed restore (prospective_source_feed.py:243–310) verifies marks/native packets, synchronously sorts, then calls synchronous `reader('history', digest)` at300; budget/yield checks surround the whole call. `_marks=marks` occurs only323, so zero published rolling marks does not prove no local progress. Exact mark-versus-history attribution needs profiling.

SourceRecipeReader (prospective_artifacts.py:110–148) recursively resolves predecessors/marks and calls history_recipe143. history_recipe68–76 freezes marks; derive_sampled_history independently freezes again (prospective_source_v3.py:504). Each freeze calls record_set_digest311 and twice `_mark_value`346; anchors389 validate again: at least seven full mark validations per initial history. Extensions also validate the full915-minute predecessor through derive_close_series513/retained anchors609. Publication313–321 derives series again without yielding. This is a strong source-backed candidate, not a proven attribution of the155s interval.

Feed's local reader254 differs from store.reader166 held by runtime (service70–71). A feed-only fix can leave economic replay rebuilding history cold. Reassigning store.reader cannot update runtime's held object; transferring private `_cache` is not proof. Preserve separate provenance verification's live-pending isolation330–346.

## Original ordered work sequence

1. Separate public profiler directory `research/paper18-source-profile-20261216/`: archive agent owns preparation. Use reviewed930 literal capsule recipes, actual915/61 history and30-minute overlap extension. Synthetic clocks/receipts confer no native authority. One parent-owned child, hard180s including setup, pinned isolated native-arm64 CPython3.12.14/minimal environment/deny_network; no private inputs, HTTP or Docker. Fixed once-only stages: freeze/history/series, warm reader and cold store-reader. Bounded timers/call tables/synthetic hashes only; no locals/bodies/pstats dumps. Source/tests/bounds review before any execution; timeout preserves partial evidence, no repeat or policy shrink.
2. Separate source-correction PR after attribution: bounded cooperative record/anchor/byte proof steps with the SAME cumulative budget. Keep sync constructors through shared steps; sleep outside the current whole reader cannot solve its long unit. Preserve exact types/bytes/hashes/order, clocks/pins, native packets/seals and predecessor/overlap checks. No type-only authority, opaque casts, partial cache/publication/model projection, bare to_thread or limit increase. Check cancellation/Stop/time and final atomic parse/encode/hash.
3. Deliberately share a scoped canonical resolver or publicly prewarm the exact runtime-held reader, with immutable-wire/mutation checks; never copy `_cache` as proof. Optimize redundant decoding only after equivalence review. Cancellability and completion within900s are separate gates; native protocol and two EMA genes remain unchanged.
4. Tests: exact915/extension/series bytes cold/warm, sequence gaps/order/epochs, hostile original/native/seal/clock/overlap/missing-minute refusal, real-work heartbeat/cancellation, exact/one-over cumulative budgets, joined bootstrap/held recovery and existing Stop/rescue/lost-reply behavior. Existing artifacts:94, feed:574/598/605/631/642, service:334 and service_v18:195/310/543 cover safety, not measured quota responsiveness.
5. Only then a separately reviewed public quota check and one new retained423 trial under unchanged900s/128MiB/.5CPU/500M. No automatic replay, cap increase or deployment. Likely future files: prospective_source_v3.py proof steps, prospective_artifacts.py resolver, prospective_source_feed.py stages, then necessary service handoff.
