# Synthetic source reconstruction profile — December 16, 2026

Preparation only. The 930-record profile has **not run**. This source is separate
from the frozen resource attempts and initially excluded from their release PR.
It imports canonical maintained `vonneumann` classes and literal public test
fixtures, with no production input, native journal, provider, configuration,
credentials, Docker, checkpoint decoder or research type graph.

The question is where synchronous source reconstruction spends CPU and creates
large uninterrupted work units. This is a native macOS arm64 diagnostic, **not**
the Linux/amd64 0.5-CPU/500-MB target, actual forensic acceptance, a service/API
responsiveness test, a cancellation repair, or complete economic recovery.

## Fixed workload and output

`profile.py` imports `tests.test_prospective_artifacts.literal_recipe` only in its
owned child, after installing the fixture's `deny_network`. Importing the file
or running its small guard tests does not generate the 930-record fixture.

The required phases are ordered:

1. Construct 930 literal original-capsule mark recipes with actual maintained
   `mark_recipe`; fixture generation counts against the same process deadline.
2. Construct the first 915-minute history/series with maintained
   `history_recipe`/`series_recipe` and the following 30-minute, one-bar extension.
3. Reconstruct all 930 marks through a cold canonical `SourceRecipeReader`,
   then repeat the same lookups as warm cache hits.
4. Reconstruct both histories using that prewarmed mark reader, matching the
   feed's relevant cache boundary and preserving exact wire comparisons.

If at least 30 seconds remain after those phases, load a distinct canonical
`SourceRecipeStore` from the public in-memory `RecipeJournal` and reconstruct
its first and following histories through its initially cold reader. Otherwise
all three optional phases explicitly report `phase_skip`. This second cache is
separate from the feed's reader, just as maintained economic replay uses the
store's reader. Store inventory uses the helper's one-row pages; no I/O or
native transport timing claim follows from that synthetic load.

Temporary scoped wrappers time only the unchanged maintained
`freeze_records`, `derive_sampled_history`, `derive_close_series` and
`SourceRecipeReader.__call__` bodies. They record call/completion/failure counts,
wall/CPU totals and maxima, and the eight slowest numeric call measurements per
unit/phase. Fixture construction also has aggregate literal-call timing. Nested
timings are **inclusive** and must not be summed as exclusive CPU attribution.
Reference creation, equality checks and instrumentation overhead also appear in
phase wall/CPU totals. A phase-complete event is emitted only after that phase
returns normally; partial/failed/skipped phases cannot be promoted to completion.

The supervisor validates exact event fields, known unit/phase names, bounded
finite numbers, unique call samples, strict lifecycle order, duplicate JSON
keys, canonical framing, and the fixed output limits. Events contain no wires,
mark dictionaries, provider bodies, environment, exception text or raw traces.
The selected source-file hashes are provenance, not a full runtime certificate.

## One reviewed invocation

Do not execute until the source hashes and guard results have been reviewed.
Use this exact prepared Python, with a **new absent** attempt path:

```sh
/private/tmp/dashboard-paper-recovery-runtime-20261214-w1f0sw3p/venv/bin/python -I -B services/vonneumann/research/paper18-source-profile-20261216/profile.py --attempt-dir /private/tmp/dashboard-paper18-source-profile-20261216-ONE-REVIEWED-ATTEMPT
```

Working directory is `/Users/redjester/Projects/Next/TheDashboard`. The source
requires CPython 3.12.14, Darwin arm64 and the resolved prepared interpreter.
It creates the attempt directory mode 0700 and exclusively creates mode-0600
`attempt.json` and `result.json`. An existing attempt is refused, including a
failed attempt; the program never retries or resumes. The process receives no
inherited secrets: its child environment consists only of fixed locale, Python,
thread-count and macOS text-encoding values. The child additionally refuses
subprocess creation and reads of paths containing `ssl` or `.env*` components.

The parent wall deadline is **180 seconds**, including fixture construction and
owned cleanup. The child checks its 175-second budget between available units;
this does not pretend to preempt a synchronous function. At the parent deadline
minus its 3-second cleanup reserve, the supervisor kills only its own child
process group and waits at most two seconds for that exact child. SIGINT/SIGTERM
also take this cleanup path. No receipt write occurs before child cleanup, even
when the final filesystem write fails. The result records whether reaping was
confirmed. No Docker, child helper, global process cleanup or automatic second
attempt is used.

Child output is limited to 48 events, 12,288 bytes per event and 65,536 bytes in
total. Any stderr data, malformed/unknown event, output overflow, interruption,
timeout, source drift or child failure makes the attempt unsuccessful. The
supervisor's bounded result is at most 81,920 bytes. It preserves completed
phases from a partial attempt and keeps all acceptance claims false. The
`completed` flag means only this synthetic profiling workload completed and its
owned child settled; optional skips remain explicit.

Small guard tests may exercise pure validators, fake-clock measurement and
mocked cleanup; they must never call `profile_child`, `run_once` or `main`, or
construct the 930-record fixture. A real CPU profile remains exactly one later,
separately reviewed invocation. No policy, deadline, cap, production source or
frozen evidence is changed by this preparation.
