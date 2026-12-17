# Synthetic source profile result — December 16, 2026

The one reviewed public-fixture profile completed all ten phases in **16.510s**
on native macOS arm64 / CPython3.12.14, with unchanged source, clean child exit
and confirmed reaping. No optional stage was skipped. The selected
[public receipt](../../../../supabase/audits/2026-12-16-paper-source-profile.json)
has SHA256 `2658b97c1bb51441c263e8f1810db9b422837f0954a7934a5efded42a641e0c7`.
The frozen preparation README describes the pre-execution stage; this is the
current result. Sixteen small guard tests passed before execution.

| Phase | Wall seconds | Exact scope |
| --- | ---: | --- |
| Build930 literal mark/capsule recipes |2.915 | Public synthetic fixtures only |
| Build first915-minute history and series |2.038 | Same canonical functions and synthetic clocks |
| Build30-minute continuation and series |0.567 | Preserved15-minute overlap |
| Cold reader reconstructs930 marks |3.089 |930 exact wire equalities |
| Same reader repeats930 warm hits |0.00353 |930 further exact equalities |
| Initial history with prewarmed marks |1.536 | Exact history wire equality |
| Following history with prewarmed marks |0.381 | Exact following history equality |
| Load independent store |0.748 | Synthetic one-row inventory pages; no SQL claim |
| Initial history in independent cold store |4.532 | Includes915 mark reconstructions |
| Following history in that store |0.431 | Includes15 new marks and prior-history validation |

The initial warm history call includes two `freeze_records` calls totaling1.290s.
The cold store history call includes3.007s in915 mark-reader calls. These unit
timers are nested/inclusive and cannot be added to their parent totals. Warm
mark memoization is cheap in this fixture; initial history validation and a
second cold resolver perform meaningful synchronous work even on this host.
That supports investigating shared proof-preserving resolution and cooperative
history/record validation. It does not authorize a private-cache assignment or
omitting native packet, seal, predecessor or wire validation.

The result does not identify the exclusive function responsible for the155.995s
stall in the retained-data trial. The local Linux trial ran an amd64 image on an
Apple-silicon/Colima host; this profile is native arm64. Different data, platform,
CPU quota, instrumentation and execution paths prevent wall-time extrapolation
to that trial or Railway. No hosted failure, price forecast or needed RAM/account
upgrade follows from these timings.

No real retained original, production configuration, provider, database, Docker
or cloud service was accessed. This is not a service/API/cancellation test,
resource-gate pass, full economic recovery or continuity acceptance. The current
[whole-service quota result](../../../../supabase/audits/2026-12-16-paper-worker-recovery-fresh-probe.json)
remains negative. The next source repair must preserve exact canonical behavior,
use the actual runtime-held resolver and prove cancellation/Stop and cumulative
budgets before another complete recovery measurement.
