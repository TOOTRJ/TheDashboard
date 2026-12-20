# Native-host stopped-prefix quota driver and outcomes

**Current outcome — December 19:** the separately authorized replacement
attempt 02 completed its bounded measurement and **failed the 900-second child
deadline** on the existing closed deployment
`6de5c84c-e346-4fd8-bbc4-9cb766cc166e`. Its verified durable parent verdict is
`ok=false` / `child_deadline`, at 900.162417 seconds. All eight output originals
are stable and match the downloads; the parent binds the seven other hashes and
attests unchanged staged-input metadata and first-attempt originals. The owned
child was forcibly killed/reaped and its process group is absent.
[Authoritative deadline receipt](../../../../supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json).

The attempt retained **101 events, no complete result, and a maximum validated
sequence of 352/423**. All 38 health requests completed with validated HTTP 200;
the longest took 95.445035 seconds and maximum recorded loop lag was 71.129418
seconds. The 45 parent samples recorded a maximum cumulative whole-cgroup peak
of **470,597,632 bytes** and sampled `oom_kill` delta zero. There is no final
child resource snapshot, complete read-budget or terminal/held-state proof.
These observations do not establish memory exhaustion or recovery acceptance.

A **separate post-settlement observation** records current memory 302,731,264
bytes, the same 470,597,632-byte cumulative peak, `oom_kill=0`, unchanged limits
and the expected application identity/process-cgroup correlation. It does not
replace the absent child-final snapshot or cover a complete recovery. No
baseline is subtracted.

The first attempt remains preserved as **operator-interrupted at 293.551
seconds**, with 46/423 validated entries, seven retained output originals and a
partial 468,738,048-byte cgroup peak. Its cause and incomplete scope are distinct
from attempt 02's confirmed deadline failure.
[First-interruption receipt](../../../../supabase/audits/2026-12-19-paper-hosted-trial-interrupted.json).

[PR129's production release](../../../../RELEASE-PR129-ACCEPTANCE-2026-12-19.md)
is merged at `82b34f4db9ab032d3e2243aaf8b378b05683fc17` and its verified web
deployment is READY. Railway remains closed; that release did not deploy a
collecting worker or qualify recovery. The new cooperative source/model/service
candidate is **local only**, with no full-resource acceptance. **No further trial
is authorized**, and no automatic retry, new writer or Start follows from either
attempt or local component tests.

`relocate_public.py` was reviewed/executed once after the generic native file
uploader placed three public files in `/app`. It moved only those hash/inode-
verified new files into the fixed `code` directory. All five private files were
then uploaded with the folder-specific Upload control directly to `input`.
No environment/key/password/CA directory was transferred. Its three guards
cover the exact new files, collision refusal and before-mutation pin refusal.

`posttrial_receipt_metadata.py` is a separately reviewed read-only helper. It
hashes only seven fixed, bounded, owned0600 receipts and publishes selected typed
cleanup/process/event fields plus one bounded local health identity. It never
establishes recovery acceptance or infers closed mode from health. The actual
first-attempt remote inventory matches the private local receipt copies.

**Executed once with separate authorization:** `hosted_operator_attempt02.py`, SHA256
`fa3d8972dcdb80a5980baf3d3ec31b30ab978e02a91623fbc5832ec9a4ace670`,
reused the sealed three code/five input copies and preserved the original
operator and seven first-attempt receipts. It exclusively created `attempt-02`
and wrote its eighth durable verdict after owned cleanup, all seven new outputs,
unchanged input/prior metadata and final interruption/deadline checks. That
verified verdict is negative. An absent/invalid eighth verdict would mean
incomplete; the seven other files cannot substitute for it. The original
900/1050-second/CPU/memory limits and signals were unchanged. The frozen
`ATTEMPT02-COMMAND.txt` records that invocation; its presence authorizes no new
execution.

See [actual closed baseline](../../../../PAPER-WORKER-CLOSED-BASELINE-2026-12-16.md)
and [finite operating choice](../../../../PAPER-FINITE-SESSION-PLAN-2026-12-19.md).
The source-preparation statements below preserve the earlier December 16 plan,
not current staging, release or execution status. They authorize no additional
transfer, configuration change or replay.

December16,2026. **Source preparation only. No private input was read/copied,
no remote command/upload ran, and no profile/service/replay/HTTP execution ran.**
This directory is separate from the preserved local resource attempts. It does
not change the deployed worker, database, configuration or paper authority.

`trial_hosted.py` is a forward copy of frozen fresh-probe source
`9e69d0924ed3b543e9d19f1c31a7592784a5978d9ee1ef7443d0f578d3b54a9e`.
The copied `adapter.py`905eb513… and `runtime-manifest.json`81568951… are
byte-exact. They still reconstruct through the canonical142-file runtime
50f01a12…/51production dependencies/CPython3.12.14/UID10001. No cache, new codec,
alternate type graph or imported after-state is supplied.

## Preconditions before any separately approved attempt

- Independently verify the exact existing Dashboard Railway project/workspace/
  environment/service/deployment and public application instance. Do not create
  SSH keys, change login/configuration or select another project.
- Read actual native cgroup metadata before data access. The independently
  observed Console value499,998,720B is pinned and must match again in the child.
  Direct quota must be0.5CPU, swap0 and effective memory no greater than requested
  500,000,000B. A Railway UI label is not a cgroup proof; the Console observation
  does not yet establish application-PID correlation. No RAM/resource/cap increase
  is proposed.
- Root must pin the new driver hash and every staged code/input byte before
  dispatch. The driver cannot authenticate itself before Python executes it.
- Proposed fixed owned path is
  `/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab`.
  The outer directory must be UID/GID10001 mode0700; `code` and `input` mode0555;
  all contained files owned, single-link, non-symlink mode0444. Only three code
  names and the five approved input names are accepted. No `.env`, native/provider
  key, parent `ssl` directory, login, wallet or arbitrary private snapshot belongs
  in staging. No data staging/upload has been performed by this preparation.
- The child environment is an exact allowlist: PATH=/usr/local/bin:/usr/bin:/bin,
  HOME/TMPDIR equal to the owned outer path, LANG=C.UTF-8, the three dotenv/
  bytecode-disable values1, VN_SERVICE_MODE=closed, and the public input seal
  e78143b7…. No other environment entry is accepted. Use isolated Python `-I -B`.
- Root must independently impose a hard900-second child deadline and whole1050s
  orchestration bound, retain one attempt latch and kill/reap only that owned
  child before persisting final evidence. This driver retains the original soft
 900s asyncio/final-wall checks; synchronous work can delay those checks.

## Deliberate differences and unchanged proof

The diagnostic creates the same canonical `create_app(service)` on private
loopback8081 after a free-port guard. It never connects to, binds or replaces the
existing application on8080. The same one HTTPX client keeps100maximum/zero
retained idle connections/5.0expiry,60-second phase timeout, five-second sampling,
fatal errors and no retries. No provider/native transport is constructed.

The algorithm/economic proof is unchanged: full423economic originals, model424,
the original native head/after-state, eight accounts/two held positions, eight
aborted/unscored terminal assessments, independent exact terminal-original GET,
unchanged900s/128MiB/4096page/1024entry recovery policy, no mutation/provider
attempts and truthful stopped status. Only code/input paths, probe port and
execution metadata change, plus explicit post-replay staged-copy integrity checks.

This is **not** an isolated Docker mount or readonly-root experiment. The
same-owner files are chmod-readonly copies. Input integrity is authenticated by
the unchanged adapter before replay; code/input identities and code hashes are
compared before/after, then all four input payloads are rehashed before success.
That additional integrity I/O stays under the same wall stopwatch and is reported
separately from128MiB returned-wire/metadata accounting. No clock is rebased.

Resource measurements cover the **whole current execution cgroup**. They do not
yet prove that a Console child shares the application's cgroup; that correlation
is explicitly unverified. The old8080 process and observer helpers count if they
share this cgroup and are never subtracted. The probe's own process RSS is
reported separately. There is no baseline subtraction, isolated-service-memory
claim or cold-cache claim. Parent execution must establish the actual platform
context and report observed peaks, CPU/OOM events and any unsampled shutdown tail
honestly.

`test_hosted.py` contains public AST/fault checks and tiny synthetic copy hashes
only. It never calls main, launches the model/service, reads staged inputs or
opens a socket. Passing those tests is not hosted resource or paper acceptance.

## Prepared parent operator

`hosted_operator.py` is source preparation, **not an invocation or data-transfer
approval**. Root must separately review the actual browser upload/handoff before
execution. It never creates, uploads, chmods or chowns staging/app files, never
opens input bodies or the input manifest, and never issues HTTP/SQL/control calls.
The operator is delivered as a checksum-bound compressed **public command** in
the Console; it is not a fourth code-leaf or outer file. Verify its exact bytes
before execution in a separate `-I -B` process, then use the explicit
`--run-reviewed` action. Never execute it inside PID1 or a persistent Python REPL.

The parent refuses PID1 and wrong public Railway target IDs. It reads only those
four allowlisted metadata values, removes inherited environment names without
retrieving credential values, then irreversibly drops **its own** supplementary
groups/GID/UID to10001 before filesystem work or child launch. Sealed staging must
already be owned appropriately; no automatic preparation/repair is performed.
The existing app and Console shell identities are untouched.

One mode0600 exclusive attempt latch precedes the sole spawn. The child runs in
its own new session with explicit minimal environment, closed stdin and bounded
stdout/stderr pipes. Independent parent checks impose900s from launch and1050s
whole work, and capture at most262,144B per stream/512events. Signals mark an
interruption without raising inside uncertain `Popen` construction; the monitor
then stops the tracked owned group. It never signals PID1 or an unrelated group.
Every final receipt write follows owned kill/reap/group-absence verification,
including output, parse, timeout and persistence-failure paths. No retry or staged
data deletion is implemented. Private originals/raw metadata remain mode0600;
console progress/final output selects only fixed phases, counts and timing.

The parent samples the current cgroup every20s without baseline subtraction.
Its cumulative peak may predate this attempt. A separate public diagnostic
correlated the old607 application and Console at one sample, recorded in
`supabase/audits/2026-12-16-paper-host-process-scope.json`. This does not establish
the future closed deployment or trial's process scope; those must be verified
again before dispatch. The preparation operator conservatively retains its
unproved-correlation label. `test_hosted_operator.py` covers the lifecycle with mocked
children/signals/writers, never a real fork, cgroup, staged input or socket.

## Prepared staging and concrete inverse

`hosted_staging.py` is a separate, source-pinned Root `-I -B` helper. It verifies
the four exact Railway IDs, `/app`, the142-file50f source, lock35ff and Python4db
before any mutation. Its `prepare` action refuses any existing fixed path,
including a symlink or partial prior preparation, and creates only three empty
root-owned0700 directories: the fixed outer, `code`, and `input`. It uploads
nothing and neither repairs nor deletes a prior directory.

After separately approved browser transfer, `seal` requires exactly:

| Input copy | Bytes |
| --- | ---: |
| `originals.sqlite3` |104,984,576 |
| `descriptor.json` |1,797 |
| `terminal.bin` |315,629 |
| `rescue.bin` |236,476 |
| `INPUT-MANIFEST.json` |507 |

The code leaf contains only pinned `trial_hosted.py`, `adapter.py` and
`runtime-manifest.json`. All uploaded files must be root-owned regular single
links, initially0600 or0644 beneath the private0700 ancestor. The helper validates
all names, metadata, public-code hashes and the507-byte manifest hash **before**
changing ownership. It does not read the other four input bodies. It then changes
only these opened copy descriptors and new directories to UID/GID10001 and
0444files/0555leaves/0700outer, and verifies the result. The child performs full
payload hashes/semantic validation against e781. No application file is chowned.

The direct inverse of preparation/trial is deliberately limited: the operator
kills/reaps only its own child group, leaves PID1 alone, and retains staged copies
privately. There is no automatic deletion, native/control change or assumed old
deployment rollback. Partial sealing fails closed and needs a reviewed manual
decision; neither helper recursively repairs or removes anything.

## Recommended safer closed baseline before a heavy hosted trial

**Do not automatically run a duplicate recovery beside the terminal app.** Root's
recent current-cgroup observation was about180.7MB (recent peak202.9MB); the local
fresh recovery's311.5MB was a **partial, zero-economic-entry** peak. Adding those
figures is not a valid worst-case bound. Full423 replay, copied-file cache and
parent/UI overhead have no demonstrated margin below499,998,720B. A colocated
trial could OOM the old app. Do not raise RAM or manually kill/restart that app
to manufacture a passing test. Child-only OOM preference would not guarantee
protection, especially with group OOM policy, and is not installed here.

Prefer a separately reviewed **closed-baseline cutover on the same existing
service**, using the same reviewed142-file source and its existing
`paper_app.configured_app` `paper-v6-closed` branch. That factory calls
`create_v6_app` without a paper service: no source/store/kernel restoration or
provider/native construction. Prepare these gates before any cloud action:

1. Fresh exact project/workspace/environment/service identity and current
   source/configuration snapshot. Preserve the full current private variable map
   with the already-saved replacement provider keys; do not substitute a607
   historical snapshot containing retired keys. Reconcile values privately.
2. Freeze the desired **eight public closed values**: `VN_SERVICE_MODE` set to
   `paper-v6-closed`, `VN_ENVIRONMENT=production`, the three dotenv/bytecode-disable
   flags1, the exact allowed Supabase URL/origin, and the existing Dashboard
   publishable key. Record the exact eight-name/value comparison privately.
   Provider/native login/CA, run/market/policy and other paper variables are absent
   from this new runtime. They remain in the private preserved configuration;
   no credential is revoked, account altered or private copy deleted.
3. Pin a one-shot cutover and a **working closed inverse** before dispatch.
   Verify whether an exact closed deployment can actually roll back; a removed
   snapshot is not a rollback. Otherwise prepare a same-reviewed-source closed
   redeploy on this service. No new environment, role, native migration, provider
   request or Start is part of either direction.
4. Keep the old native run expired/applied and its exact Stop/head/originals
   unchanged. Verify the new source/runtime instance, closed HTTP boundaries,
   no secret/provider/native construction, unchanged native fence and measured
   steady cgroup usage after the ordinary reviewed rollout retires the old
   process. Owner archive reads remain independent; closed worker status is
   truthful. No claim of continuous paper operation follows.
5. Only after that acceptance, re-pin the staging/operator target to the actual
   **new closed deployment ID** and source-reviewed hashes. This is now complete:
   only their607 literal changed to6de, with exact reverse-hash tests. The frozen
   executed cutover remains pinned to607. Prepare the concrete five-file
   transfer/hard-deadline trial plan and request its final handoff approval.
   Recheck actual execution/app cgroup correlation and resource margin; closed
   baseline savings are measured, not assumed from a historical number.

Default after the diagnostic is to stay on the verified closed runtime. Restoring
the saved paper map is a separately reviewed action, never an automatic inverse:
the old writer remains expired/closed, so historical configuration is not a
working paper-recovery guarantee. Any need to recover an affected app must use
the exact reviewed deployment/source/configuration path and postchecks. No
private transfer or hosted trial has run. The separately reviewed cutover and
closed restart have now run, with the acceptance linked above.
