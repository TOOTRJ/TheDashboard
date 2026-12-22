# Bounded hosted recovery delivery | December 21, 2026

**December 22 update.** The [approved trial passed](HOSTED-RESULT.md).
The operator used the public upload and one attempt. Preserve the prior
[negative result](../paper-cooperative-hosted-quota-20261219/HOSTED-ATTEMPT01-NEGATIVE-2026-12-20.md)
and its originals. Keep the existing maintenance worker closed. The procedure
below records the consumed authorization and gives no permission to repeat it.

## What was reviewed

[Runtime commit ed11af9](https://github.com/TOOTRJ/TheDashboard/commit/ed11af9e5ac89fdf400b5af95e3fddc2f381e314)
passed all eight jobs on [CI attempt 1](https://github.com/TOOTRJ/TheDashboard/actions/runs/50748030646).
All 143 packaged runtime members match that commit's Git blobs. The same runtime
was measured in the [native Linux comparison](../paper-native-recovery-20261220/RESULTS.md).
The delivery commit has its own review and CI status in [draft PR 131](https://github.com/TOOTRJ/TheDashboard/pull/131).

| Item | Reviewed value |
| --- | --- |
| Public transfer | `candidate-public-package.json`, 3,037,750 bytes, 147 members |
| Envelope SHA-256 | `e9a18ad8ea08a390f7ab7e4c951f0365c6973827ffb303fa550e1177069b96e1` |
| Runtime | 143 files, 2,164,880 bytes, SHA-256 `7a824c170b6d6552328073b71d8fe9d81289bacbce9696101e3b1c59fd6b3cfd` |
| Test code and manifest | Adapter, bounded reporter, recovery driver and runtime manifest |
| Deployed maintenance app | 142 files, source `50f01a12`, unchanged |
| Prior output inventories | 7 + 8 + 8 originals, independently rehashed locally and required again on host |
| Earlier input seal | `e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293` |

The envelope contains public source and metadata only. The console helpers,
tests and local verifier stay outside it. [The manifest](manifest.json) pins
the two layers of source, the patch, each independent tool, the inventories
and exact paths. [The patch](package.patch) applies to the frozen December 19
tools after the [December 20 diagnostic changes](../paper-recovery-profile-20261220/forward.patch).
Historical sources, outputs and verdicts are preserved.

## Offline review

Run from this directory with an isolated Python interpreter and Git installed.

```sh
python3 -I -B prepare.py
```

The command rebuilds the envelope from the reviewed worker source, compares
every byte, parses all members independently and cross-checks the driver,
reporter, staging, supervisor, receipt reader and local verifier. It runs 73
synthetic tests. A changed checkout fails the rebuild. CI separately rebuilds
the frozen delivery from its own public members so future worker changes can
proceed. The six delivery tests also exercise closed-mode checks, an occupied
latch, stale pins, partial output, extra files and a changed reporter. The
combined local discovery ran 19 recovery tests and 73 nested tests with zero
skips. None consumes the private replay data.

The optional `--prepare` switch leaves a fresh local tools directory and only
the reviewed file in a sibling `incoming` directory. It has no network,
upload or launch action. Verify the manifest and all helper hashes again
before any authorized transfer. A new package requires a new review.

## Completed one-shot procedure

1. Obtain specific approval for this exact upload and one trial. Verify all
   eight checks for the delivery commit. Recheck the project, workspace,
   production environment, service and deployment against [the project
   rules](../../../../AGENTS.md). Require deployment
   `6de5c84c-e346-4fd8-bbc4-9cb766cc166e`, the closed process identity,
   credential-name restrictions, source, interpreter, locked dependencies,
   free loopback test port, limits, prior cleanup and intact staging. Stop on
   drift. If the private staging area is gone, do not transfer replacement
   inputs under this scope.
2. Use only the reviewed staging helper for the new
   `bounded-7a824c170b6d-20261221` subtree named in the manifest. Upload the
   one public file to its exact incoming path. Refuse any fallback location.
   Seal the new code and runtime. Reuse the five original input files in place.
   The supervisor verifies the three old receipt inventories and settled
   cleanup, clears its own environment, drops privileges and loads the reporter
   from checked bytes. It exclusively creates `attempt-01` before dispatch.
3. Allow one recovery child, 900 seconds, 1,050 seconds overall, 0.5 CPU,
   effective 499,998,720 bytes of memory, zero swap. Preserve 128 MiB, 4,096
   pages and 1,024 entries. No baseline subtraction, automatic retry, provider
   traffic, database writes, service restart or change to the deployed app.
   Leave the console alone during execution. Only the owned test child group
   may be settled. Preserve all receipts even after a refusal or timeout.
4. Verify settled cleanup and the unchanged closed app. Compare remote and
   local sizes and hashes of all eight outputs, and run the checked verifier
   against the separate private attempt directory. Require all 423 proofs,
   final health, model revision 424, exact head and terminal state, eight
   accounts, two held positions and eight interrupted, unscored assessments.
   The driver checks state equality internally. The local verifier binds the
   resulting receipts, without independently reconstructing the model.
   A progress prefix, missing verdict, exit by force, authority drift or a
   changed prior inventory cannot qualify. Preserve a negative outcome and
   investigate it offline. Any additional trial needs a separate decision.
5. A pass only clears the resource test. The [finite session contract](../../../../PAPER-FINITE-SESSION-PLAN-2026-12-19.md),
   native authorization, hosted protocol checks and owner acceptance remain.
   No profitability or live-trading conclusion follows.
