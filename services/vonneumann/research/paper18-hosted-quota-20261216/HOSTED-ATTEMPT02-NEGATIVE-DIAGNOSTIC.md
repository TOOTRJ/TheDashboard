# Hosted attempt 02: confirmed deadline failure

Reviewed on December 19, 2026 using only the eight downloaded output receipts.
No input payloads, configuration, provider responses, or remote resources were
read during this review. The original receipts and both attempts are preserved.

The durable parent verdict is authoritative: `ok=false`, with both
`fixed_reason` and `monitor_reason` equal to `child_deadline`. Its recorded whole
duration is **900.1624167691916 seconds**. The process receipt records
900.0674215834588 seconds. Cleanup records child PID 208, `reaped=true`,
`group_absent=true`, `forced_kill=true`, and return code -9. This is a failed
900-second recovery acceptance attempt. There is no successful child result or
canonical final-state proof. The success verifier correctly refuses it at
`cleanup_forced_kill`.

The local directory had exactly eight owned, regular, single-link mode-0600
files under an owned mode-0700 directory. Bounded reads verified stable file
metadata and hashes. The eighth receipt binds the actual SHA-256 of all seven
other files. The complete stdout NDJSON parses to the same 101 events, in the
same order, as the events receipt; stderr is empty. The attempt metadata matches
the reviewed target, source, input-manifest and three code pins, with unchanged
900/1050-second child/whole bounds. The parent attests that staged input metadata
and the prior seven originals were unchanged. This review did not independently
read either the staged inputs or the prior originals.

## Recorded partial progress and responsiveness

All event elapsed timestamps are finite and nondecreasing. The maximum
top-level validated economic sequence is **352 of 423**, at child elapsed
898.1137982495129 seconds. The maximum internal health context is also 352.
Every recorded health context remains `recovering` and `initialized=false`.
Accounts, held positions, revision 424, terminal equality and all 423 originals
were not established by a final result.

| Observation | Recorded child elapsed time / measurement |
| --- | --- |
| Canonical-construction progress | 0.380777 s |
| Recovery progress still at sequence 0 | 20.128, 40.204, 60.302, 80.400 s |
| Sequence 10, 1,889 retained marks | 209.828 s |
| Sequence 46 | 271.509 s |
| Sequence 100 | 384.819 s |
| Sequence 190 | 574.285 s |
| Sequence 280 | 749.904 s |
| Sequence 352, last progress | 898.114 s |

There are **38 health begins and 38 validated HTTP-200 completions**, with no
recorded health-error event or outstanding request at the last emitted event.
The first 18 completed requests take 0.033465–0.683641 seconds. Across all 38,
the median is 27.001457 seconds; 20 take more than 5 seconds, 14 more than
30 seconds, and one more than 60 seconds. Request 19 runs from 114.379931 to
209.825216 seconds, lasting **95.445035 seconds**, while internal replay moves
from 0 to 10 and retained marks move from 0 to 1,889. Request 38 runs from
861.285072 to 898.111096 seconds, lasting 36.825829 seconds, while internal
replay moves from 336 to 352. HTTPx's configured 60 seconds is not a whole-request
elapsed-time acceptance limit; these successful responses do not constitute
HTTP timeout failures.

The last recorded loop-lag observation has interval 0.25 seconds, 484 samples,
maximum lag **71.129418 seconds**, accumulated lag 760.909835 seconds,
179 samples over one second and 20 over five seconds. These measurements show
substantial event-loop stalls. They do not isolate CPU work, scheduler throttling,
or synchronous I/O as the sole cause.

The artifact-page proxy records 92 attempts, 92 completions, zero failures,
2,178 rows and 15,583,492 returned wire bytes. Its inclusive call wall time is
0.441584 seconds, CPU time 0.120651 seconds, maximum page wall time 49.744 ms,
and maximum page CPU time 2.177 ms. The proxy reports no changed query, inserted
yields, or worker threads. These are the measured artifact-page calls, not the
entire source reconstruction, economic replay, or full returned-data budget.

## Recorded resource coverage

All 45 parent samples have strict integer CPU quota/period **50,000/100,000**,
memory limit **499,998,720 bytes**, swap limit zero, and `oom_kill=0`. The
parent sample times are finite, nondecreasing floats; the largest interval is
20.248993 seconds.

| Measurement | Bytes |
| --- | ---: |
| Initial current memory | 303,554,560 |
| Initial cumulative memory peak | 468,738,048 |
| Maximum sampled current memory | 466,415,616 |
| Maximum recorded cumulative memory peak | 470,597,632 |
| Last sampled current memory | 465,408,000 |

The largest recorded cumulative peak is first observed at parent elapsed
804.061625 seconds. The last parent sample is at 884.448974 seconds and retains
that peak. This covers the sampled period through that point, not the final
approximately 15.55 seconds before the 900-second child deadline, owned cleanup,
or a final settled resource snapshot. Parent sampling and child event clocks
have different origins and must not be directly subtracted for exact alignment.
The cumulative peak may predate this attempt; no baseline was subtracted. The
scope is the current whole cgroup, not isolated child memory or a per-attempt
allocation peak.

No child result exists, so there is no final child RSS, CPU statistics,
anonymous/file-memory breakdown, full memory-events snapshot, complete recovery
read budget, or terminal/after-state proof. Only the sampled `oom_kill` scalar is
available; it remains zero. No final mutation/provider counter is emitted.
The reviewed guards and closed credential posture remain source/preflight facts,
not a substitute for absent final runtime counters.

A separate read-only post-settlement observation subsequently verified all
eight remote receipt hashes and metadata against the private downloads, the
expected application/PID1/8080/cgroup identity and unchanged resource limits.
It recorded current memory 302,731,264 bytes, cumulative peak 470,597,632 bytes
and `oom_kill=0`. This is additional evidence outside these eight originals;
it does not supply the missing child-final resource breakdown or complete
recovery proof. [Selected combined evidence](../../../../supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json).

This evidence establishes a deadline failure with partial replay and observed
responsiveness stalls. It does not establish an OOM failure, a complete-prefix
resource pass, fresh native authority, paper MVP readiness, or continuous-run
acceptance. It does not support extrapolating a completion time from sequence
352. No additional attempt was launched by this review.

## Output receipt bindings

The durable parent verdict SHA-256 is
`b07c8204cb35eedd032b34626fb1c2be291791ed539c6063b2623b6c3972fe6a`.
The prior inventory pin is
`468dd332b466b6f63d203ef95583713662e69518d5db2532e3bec0092cbe3828`.

| Receipt | Bytes | SHA-256 |
| --- | ---: | --- |
| hosted-attempt-original.json | 1,181 | b71db8ab9b1d88f96b76d51e62bc59ef6018c4382311dd260bb0aa09aed0f878 |
| hosted-cleanup-original.json | 108 | 02657a4b681f070a3f037836a0b153e2d14e56562432aa8d7e482089c63aa4e4 |
| hosted-process-original.json | 101 | 42181d02dcaaf8af494fe1caad1090c9c72488b8f392bfab47d159f2a6a46d26 |
| hosted-events-original.json | 124,623 | 5ea9cfeb33c0660b441ff2146b3518a5e76de6389625c2d8ba41a735e2a2496d |
| hosted-samples-original.json | 8,469 | f32875e6c1ec121668012876258280fb9f86e3d54d13e1737ea7217e8b15e88f |
| hosted-stdout-private.bin | 124,621 | 3a51ae5aaa142430402b19985a0c5fe5c01dcd3b89100fb6494dfea965f3c807 |
| hosted-stderr-private.bin | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| hosted-parent-verdict-original.json | 1,193 | b07c8204cb35eedd032b34626fb1c2be291791ed539c6063b2623b6c3972fe6a |
