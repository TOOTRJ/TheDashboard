# Final bounded process-scope diagnostic — December 16, 2026

Prepared source only; this revision has not run. The executed
`host_process_scope_probe.py` remains byte-identical at SHA
`aee1393f45dda18294f0bb1811355ce892704f17a954e01db45775bf30f4677e`.
Its negative `ipv4_listener_unavailable` result remains negative. That label
combined TCP-table and PID1-descriptor failures, so it did not establish the
cause or return the earlier validated metadata.

The new `host_process_scope_diagnostic.py` performs one consistent metadata pass.
After the four allowlisted public Railway identity checks, it retains selected
PID1 UID/GID values, the fixed Python-comm boolean and same-visible-v2-cgroup
boolean as they become validated. Any later failure preserves those selections.
It reports separate TCP read, TCP parse, PID1 fd-directory, fd-entry and readlink
stages, with fixed error categories and allowlisted exception-type names. Raw
exceptions, cgroup paths, descriptor targets and file/HTTP bodies never appear.

Root has separately authorized this final diagnostic's own-process identity
drop. The previous Console observation was UID/GID0 while the public app UID
was10001. Linux proc descriptor inspection can fail under ptrace credential
checks even when the inspector is UID0, particularly without CAP_SYS_PTRACE;
that remains a plausible cause, not a fact established by the first failure.

To avoid a root attempt followed by an adaptive same-UID retry, this version
requires the validated PID1 UID/GID quartets to be10001, then changes **only its
new ephemeral Python probe process** before the TCP/fd pass: remove supplementary
groups, set all real/effective/saved GIDs to10001, set all real/effective/saved
UIDs to10001, and verify the result. The Console shell, PID1 and every existing
process remain unchanged. There is no subprocess, fork, capability addition,
ptrace call, root restoration or retry. The UID change grants no database,
provider or application authority. If a required drop operation is denied, the
diagnostic retains metadata and stops with correlation false.

The subsequent single pass retains the reviewed limits:64KiB TCP table,
128PID1 descriptor links, no other PID enumeration, one literal IPv4 loopback
health request with a five-second hard timer and4096-byte body limit, and4096
bytes of JSON output. Only wildcard/loopback port8080 LISTEN addresses qualify;
a unique listener inode must belong to PID1. Health must match the expected
public instance,142-file source, UID10001 and version. Correlation remains a
sampled observation, not an ongoing-identity or resource-trial acceptance claim.

If the same-UID read is still denied, the table is too large, or another required
observation is unavailable, stop with the fixed failure and unproved correlation.
Do not add capabilities, raise bounds, scan other PIDs or issue another adaptive
probe. A separate owned child under10001 was considered, but a Console-launched
Python process is already an owned ephemeral child; the explicit irreversible
drop avoids an unnecessary parent/child supervisor for this one metadata read.

Preparation tests use synthetic byte strings and mocked process/OS/HTTP
boundaries. No actual UID/GID change, proc read, private read or network request
occurs in tests. Root and an independent peer must review the exact source hash
before one Console invocation. This revision does not authorize a quota trial,
new credentials, native calls, provider requests, deployment or Start.
