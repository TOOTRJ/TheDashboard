# Local attempt02 receipt verification

The actual downloaded attempt02 bundle was checked after settlement. It fails
the success verifier at `cleanup_forced_kill`; its durable parent records the
independent child deadline. That expected negative does not qualify recovery.
The preparation and synthetic tests accessed no original input, provider,
database or remote process.

Place exactly the eight downloaded attempt02 receipts in the separately created
ignored directory `ssl/paper18-hosted-attempt02-20261219`, with directory0700 and
each owned, regular, single-link, non-symlink file0600. The local owner is the
current macOS user; remote UID10001 is not required for downloaded files. Keep
the first attempt's seven receipts in their existing separate directory.

Run from the Dashboard repository:

```sh
python3 -I -B services/vonneumann/research/paper18-hosted-quota-20261216/verify_attempt02_receipts.py
```

The script has one fixed local directory and accepts no alternate input path or
permissive flag. It never creates, modifies or deletes files, imports the worker,
reads the five original inputs, accesses credentials, opens a socket or launches
a process. Receipt reads are bounded and check owner, mode, links and stable
identity. The four maintained public source files are separately read to compare
their reviewed provenance hashes; those source reads are not private-receipt
permission checks. JSON rejects duplicate keys, nonfinite numbers and unbounded number
tokens. It outputs only fixed diagnostics, hashes, counts and numeric summaries.

Cleanup is read first and must prove a normal exit with owned reaping/group
absence. The eighth `hosted-parent-verdict-original.json` is mandatory; it must
be good and bind the exact hashes of the other seven files. The prior468dd332…
inventory is an attestation by that parent, not a claim that this verifier reads
or independently rehashes the first attempt. The recorded `frozen_operator_sha256`
is4d21057e…; fa3d8972… is the reviewed attempt02 command/source provenance, not an
emitted self-hash field.

The verifier compares newline-complete stdout against the parsed event receipt,
requires one last complete423/eight-account/two-held result, and checks the exact
runtime, policy, returned-wire accounting, no-mutation/provider counters, terminal
original GET count, cgroup limits/OOM deltas, health/status, completed context,
staging integrity and scope. Full-file integrity I/O is accounted separately from
the128MiB returned-wire budget. Cumulative cgroup peak may predate this attempt;
there is no baseline subtraction or new60-second total-health-request rule.

Model revision424, stopped state, full native-head/original after-state equality
and eight terminal unscored assessments are assertions in the exact pinned7519
driver's success branch. The receipt does not serialize that state or a standalone
revision field. A passing result labels this proof basis explicitly. It does not
claim independent state reconstruction, cryptographic remote attestation, fresh
native authentication, open-run restart, unattended continuity or MVP readiness.

A valid eighth verdict plus all canonical proof conditions is sufficient for this
local resource-recovery verification without a retained Console final. Missing,
negative, inconsistent, changed or partially written receipts fail closed. No
failure triggers another trial, rewrites a receipt or raises a policy/resource
limit. The tests use tiny synthetic bundles and mocked file boundaries only.
