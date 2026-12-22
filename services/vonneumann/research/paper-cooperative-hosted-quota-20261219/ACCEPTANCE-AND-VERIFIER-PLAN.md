# Acceptance and verifier plan for the new cooperative trial

This is a source/acceptance plan. Root has generated the reviewed public package
and checked pure-parser compatibility locally. Public staging and trial launch
remain unperformed; a fresh single-trial approval is required before dispatch.
It does not modify the old strict attempt02 verifier or reinterpret its correct
`cleanup_forced_kill` negative result.

Before a future invocation, bind the final reviewed PR130 commit and successful
eight-job CI run, unchanged candidate fingerprint143/a40ff, adapter905, reviewed
forward driver, staging/operator sources, generated envelope/outer-manifest
hashes, exact closed6de target and fresh public deployed/runtime observations.
Pending placeholders refuse. A changed source or package requires a new concrete
review; neither an old approval nor the presence of a command enables dispatch.

The parent must preserve the old first-attempt seven-file inventory468dd332… and
the second-attempt eight-file inventory23c1e0d4…. Those are outputs, not additional
input uploads. Its reused five-file input metadata must remain unchanged; only
the child verifies input/seal/body roots and rehashes the four payloads after
recovery. Preserve source, receipt clocks, roots, exact run/head and terminal
provenance. There is no writer renewal, fresh native authentication or provider
collection.

## New eight originals

All eight live only under the new exclusive `attempt-01` directory. Preserve
remote UID/GID10001/mode0600/single-link regular metadata and stable hashes;
downloaded copies use the local owner's mode0600 under its mode0700 directory.

1. `hosted-cleanup-original.json`
2. `hosted-process-original.json`
3. `hosted-attempt-original.json`
4. `hosted-events-original.json`
5. `hosted-samples-original.json`
6. `hosted-stdout-private.bin`
7. `hosted-stderr-private.bin`
8. `hosted-parent-verdict-original.json`

The stdout/stderr originals remain private. Publish only allowlisted
timing/count/resource diagnostics and
hashes. Parent receipt writes use exclusive creation and fsync after exact owned
cleanup. The eighth hashes the actual seven other files and binds new candidate,
package, outer manifest, final reviewed head/CI and both preserved old inventories.
A good child event alone is insufficient. An absent or invalid eighth remains
incomplete. A settled negative eighth remains a negative result without retry.

## Required local verifier contract

The new fixed-directory [verifier](verify_receipts.py), its
[synthetic guards](test_verify_receipts.py) and
[verification contract](VERIFICATION.md) implement this boundary. Their source
has been reviewed against the forward operator and twenty synthetic guards
passed. Final reviewed operator/head/CI pins remain fail-closed placeholders;
no actual new receipts exist to verify. The old50f/142 verifier remains unchanged.

- Read settled cleanup first. Qualification requires child-created, normal
  return code0, no forced kill, owned reap and process-group absence.
- Require exactly eight local originals, canonical paths, owned regular
  single-link files, restrictive modes, bounded stable reads and duplicate-key/
  nonfinite/type refusal. Additional post-trial metadata belongs outside this
  original-eight inventory.
- Require a good typed cooperative parent verdict and exact actual-byte hashes
  of all seven others. Bind the final reviewed operator/package/head/CI, exact
  target, candidate143/a40ff and unchanged input manifest e781. Preserve the
  distinction between a parent attestation and independently rereading old data.
- Compare complete newline-framed stdout with the events receipt. Require one
  last complete successful event with exact typed423/eight-account/two-held
  counts, candidate runtime143/a40ff, and unchanged limits. Refuse partial or
  contradictory progress even when some intermediate counts are large.
- Preserve the pinned driver's full model424/head/terminal-after-state,
  original GET, aborted/unscored assessment and stopped/non-startable assertions.
  Label this as reviewed-driver assertion-basis evidence unless the DTO actually
  serializes independent state; do not invent a revision/state field.
- Check all original recovery/read limits and zero provider/mutation counters,
  complete staging/input/candidate integrity proof, final source/module-path
  verification, HTTP/status health policy and settled service context. Separate
  full-file integrity I/O from128MiB returned-read accounting.
- Verify same CPU/memory/swap limits, no observed OOM-counter increase and no
  baseline subtraction, including the mandatory typed `parent_post_cleanup_sample`
  taken after owned cleanup and all integrity rechecks. A read failure leaves
  incomplete evidence; a mismatch cannot yield a good eighth verdict. Cumulative
  peak may predate the trial and must not fall below any initial/periodic peak.
  The post-sample's `parent_elapsed_seconds` uses the same actual child-launch
  origin as periodic samples and cannot precede their last timestamp. Initial
  and final OOM counters must be zero, with no reset or subtraction. This is
  parent whole-cgroup metadata, not child RSS;
  describe periodic, child-final and parent-post-cleanup scopes separately.
- Refuse interruption, timeout, unknown cleanup, missing result, stderr,
  changed public/private-copy metadata or source, or violated whole1050/child900
  bounds. Failures cannot silently turn into authorization for another attempt.

A verified resource-recovery result still does not provide fresh native
authority, open-run restart, finite-session hosted acceptance, Start permission,
continuous checkpoint/retention acceptance or MVP readiness. The existing closed
8080 app must be checked separately for the expected identity and boundaries;
the new 8081 child reports a different candidate source by design.

## Focused guard coverage before any trial approval

Use only tiny inert public records and mocked filesystem/process boundaries:
complete146 decoding before extraction/chown; exact paths/count/order/types;
hash/base64/inner-manifest drift; readonly ancestor/file metadata; collisions and
partial seals; unchanged old inputs/outputs; exact new runtime versus old app
source; one spawn and exclusive latch; signals/Popen uncertainty; cleanup before
write failure; final interruption/deadline; missing/negative eighth; complete-last
event/count/source mismatch; and no private/raw output. No real runtime fixture,
package generation, native/provider access or child launch is part of those guards.
