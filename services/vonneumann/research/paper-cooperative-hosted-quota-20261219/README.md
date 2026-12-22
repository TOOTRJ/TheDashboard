# Prepared cooperative runtime trial — December 19, 2026

**Approved public upload and sole target trial completed; recovery failed.**
The user approved the exact3,021,457-byte public2809 package and one new trial.
The package was published in draftPR131, transferred once, verified and sealed.
The trial used the frozen143-filea40 candidate in an owned child; its independent
900-second deadline ended incomplete recovery. All eight new originals are
retained and hash-verified. The strict verifier rejects forced kill. There is no
automatic retry, worker deployment, native authority or Start. The old closed6de/
142-file50f application remains unchanged. [Actual result and coverage limits](HOSTED-ATTEMPT01-NEGATIVE-2026-12-20.md).

The sections below retain the frozen contract and preparation mechanics. Reviewed
implementation head54c5cbdf / CI50576934260 attempt1 and operatorc22 are pinned.
Public artifact commit5598d403 is separate transport provenance. A further trial
requires fresh approval; helper preparation/testing alone grants no permission.

The earlier retained-prefix baseline remains failed: attempt 02 reached 352/423
entries and its independent parent enforced the unchanged 900-second child
deadline. Both earlier attempts and all 15 original output receipts are retained.
The new local synthetic composition measurement is not a full resource pass.
[Authoritative deadline receipt](../../../../supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json).

The closed deployment stays `6de5c84c-e346-4fd8-bbc4-9cb766cc166e`, on the exact
existing Dashboard Railway project/environment/service. Its `/app` source is
the old **142-file `50f01a12…`** runtime. This experiment stages a complete
**143-file `a40ff2fe…`** runtime in a new private subtree and uses it only in an
owned child. It does not modify `/app`, service variables, dependencies, resource
limits, native authority, the expired run, or any existing staged file.

## Fixed paths and public package

The existing staging ancestor is
`/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab`.
The only new subtree is its child `cooperative-a40ff2fefc4e-20261219`.

| Location | Contents |
| --- | --- |
| Old ancestor `input/` | Reuse `originals.sqlite3`, `descriptor.json`, `terminal.bin`, `rescue.bin`, `INPUT-MANIFEST.json` in place; no new private upload, copy, symlink, chmod or chown |
| New `incoming/candidate-public-package.json` | One public canonical JSON envelope |
| New `runtime/` | Complete 143-file canonical runtime, 2,162,536 bytes |
| New `code/` | `adapter.py`, `trial_cooperative.py`, `runtime-manifest.json` |
| New `attempt-01/` | Exclusively created attempt latch and eight new output receipts |

The candidate source fingerprint is
`a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e`.
The envelope contains exactly **146 sorted regular members**, with canonical
base64 bodies and exact sizes/hashes. Its outer manifest hash, envelope hash and
the candidate source-record fingerprint are distinct. The runtime manifest
describes the 143 runtime files only; keeping the operator outside the envelope
avoids a self-hash cycle. See [PACKAGE-SCHEMA.md](PACKAGE-SCHEMA.md).

`build_candidate_package.py` is a public-source-only builder owned separately.
Its reviewed source and ten pure mocked guards preceded Root's one actual
generation. The earlier checksum-wrapper refusal happened before any build;
the corrected wrapper's byte inverse was verified before the one generation.
The build imported no candidate runtime and accessed no private input or remote
resource. Its public pins are:

| Public artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `package.json` | 3,021,457 | `280991be94f37cd8ae1136a9471bafae3137c50449b6ee2189518018b4d0474e` |
| `package-manifest.json` | 21,094 | `e05c6c088864eabd3905f021c1cf572b7ac93a393f0c8889ee521594a79ebc43` |
| `runtime-manifest.json` | 20,832 | `6191a6cc905018c534708d48b1abfe81c99af5bd6eed4b2d03abd596d8e7bd7a` |

Root's separately bounded, audited pure-parser check accepted 146 public members
/ 2,249,672 decoded bytes, including 143 runtime and three harness files. It
performed no runtime import, extraction, ownership change or trial. This checks
builder/parser compatibility only.

The reviewed immutable source head and successful CI must be recorded even when
non-runtime CI changes leave the 143-file fingerprint unchanged. Do not assume
an earlier PR130 head is the final accepted head.

## Forward driver and adapter

`adapter.py` is byte-identical to the frozen adapter:
`905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0`.
Its finite historical clocks, input schema/profile, protocol18 native-body pin,
read accounting and forbidden mutation/provider methods remain unchanged. Its
late canonical imports resolve against the new runtime tree.

`trial_cooperative.py` is a forward derivative of frozen driver7519, with new
literal paths and candidate-runtime verification. It verifies the exact 143-file
tree, raw bytes, canonical record fingerprint, old lock/Python binary, 51 locked
dependencies, same-owner readonly permissions and absence of extra files. It
requires no `vonneumann` modules to be loaded before inserting the new runtime
path. The existing `/app` package is not on the child's import path. Before a
success result it verifies all loaded canonical module paths and rehashes the
candidate files again. It never imports a research replacement type graph or
casts an after-state into a sealed model/source type.

The recovery function remains the frozen proof plus the final loaded-runtime
verification. It constructs the canonical service/feed/store and private
8081 HTTP app. The existing closed app remains on 8080. The original fresh
connection sampler, 60-second phase timeout, five-second schedule, fatal errors,
and zero retries remain. Original packets and clocks are neither rebased nor
made fresh. This is forensic recovery, not new native authentication or Start.

All final assertions remain: 423 originals, model revision424, exact original
head and terminal after-state, eight accounts/two held positions, eight aborted
unscored terminal assessments, independent terminal-original GETs, stopped and
non-startable status, and zero provider/mutation attempts. Full input integrity
I/O remains separate from returned-wire accounting and inside the original wall
stopwatch. See [the acceptance/verifier plan](ACCEPTANCE-AND-VERIFIER-PLAN.md).

## Narrow staging and supervision

`hosted_staging.py` has separate `prepare` and `seal` actions. A future reviewed
root invocation must verify its source hash before execution. Both actions first
verify exact public target IDs, old closed `/app` source, Python/lock pins and
the absence of pending public-package pins. `prepare` creates only the new
root-owned0700 outer/incoming directories and refuses any existing candidate.

After the separately approved public upload, `seal` validates the entire envelope
and every decoded member before extraction. It writes only new exclusive paths;
it retains validated file descriptors and checks exact files/directories and
reused-input metadata before the first ownership change. Only the new subtree
becomes UID/GID10001, files0444, ordinary leaves0555 and outer0700. The reused
input ancestor/leaf/files and all old outputs remain untouched. There is no
general archive extractor, recursive repair or automatic deletion. A partial
failure is retained and cannot be silently resumed.

`hosted_operator.py` is delivered as a separately pinned public Console command,
not an extra envelope member. Its explicit action requires final package/head/CI
pins and one fresh trial approval. It checks exact targets, then clears inherited
environment names without reading credential values and drops only its own
UID/GID/groups to10001. It independently verifies the public candidate/package,
the unchanged deployed app source, reused input metadata and both prior output
inventories. Historic PIDs are never signalled. An exclusive `attempt-01`
directory precedes its sole child spawn.

The parent preserves **900 seconds from child launch / 1050 seconds whole work**,
**0.5 CPU / 499,998,720-byte effective memory / zero swap**, and the unchanged
900-second/128-MiB/4096-page/1024-entry recovery policy. It supervises only the
new session, bounds stdout/stderr/events, samples the whole cgroup without
baseline subtraction, and kills/reaps its owned group before receipt writes.
The durable eighth verdict follows all seven output hashes, unchanged public
candidate and reused-input metadata, unchanged old15 receipts, and final
interruption/deadline checks. A mandatory `parent_post_cleanup_sample`, taken
after all those integrity reads, checks the same limits and unchanged OOM counter
without resetting/subtracting cumulative peaks. It is parent whole-cgroup
metadata, not child RSS. Its raw peak cannot fall below an initial/periodic peak,
and its launch-relative timestamp cannot precede the last periodic sample.
A missing/mismatching sample cannot qualify. Missing,
negative or incomplete evidence does not
qualify recovery. There is no automatic retry.

The separately owned [local verifier](verify_receipts.py) checks the exact eight
downloaded originals against this contract. Its final36 tiny guards passed.
Its operator/head/CI constants now pin reviewedc22 and implementation
head54c5cbdf / successful CI50576934260 attempt1. See [VERIFICATION.md](VERIFICATION.md) for the typed
receipt and scope rules.

The separate [receipt selector](hosted_receipts.py) has explicit `--metadata`
and named `--download` actions. Metadata checks the fixed eight originals under
the new `attempt-01`, hashes bounded stable bytes and emits only file metadata
and hashes. Native Railway Files downloads are the preferred transfer: compare
those downloaded originals with the metadata hashes and run the local verifier.
The optional `--download NAME --expected-sha256 SHA` action emits one private
base64 receipt as a deliberate fallback; a large Console text roundtrip is not
assumed reliable. Per-file bounds remain1MiB for each of six JSON originals and
256KiB for each binary original, with a6,815,744-byte aggregate bound. The helper
does not create a receipt or journal. Keep it and any command/metadata captures
outside the local verifier's exact eight-file directory.

Before receipt reads, the selector checks target IDs, closed-mode configuration,
credential-name absence, loopback health identity and the current Console's
cgroup caps. Health reports the application's cached source identity; the helper
does not freshly rehash `/app` or correlate its PID/cgroup. Root's separate fresh
source/context verification remains required. Neither a successful metadata
action nor a completed download establishes acceptance.

The inverse is to settle only this owned child and preserve its new evidence.
The existing closed application is neither killed nor redeployed. Fresh
post-settlement health/process-scope observation is separate evidence and must
not be mislabelled as the child's final snapshot. No target resource pass,
finite-session MVP readiness, continuous recovery or collection is claimed by
source preparation, synthetic guards, or a generated public envelope.
