# Closed worker resource-trial baseline — December 16, 2026 MST

The exact existing Dashboard Railway service now runs the reviewed
`paper-v6-closed` factory. This is an accepted maintenance baseline and recovery
path, not a completed hosted recovery trial or a collecting paper pilot.

## Actual cutover and recovery

The source-reviewed operator `f073579a041f18cc0b5427568204b2cf743ecd59a1402553fb300d28dfb0a943`
passed 13 mocked fault tests and independent review before execution. Fresh
checks matched The Dashboard Worker / `38facb49-4de9-4d66-85aa-2861e0306dcf`,
workspace `f3fcd4b2-e424-4c6b-ac33-91196ccc96e1`, production
`9bbe52c6-2305-467a-bf39-8d5e1a98e4e4`, and dashboard-paper-worker /
`8e78ad4b-1d8f-43e7-898a-3882ac5053d7`.

The fresh private snapshot preserved all 27 application variables and verified
the saved replacement Jupiter/Helius values. Eleven generated Railway values
were excluded. Exactly eight closed application values were staged with explicit
service scope and `skipDeploys=true`, then independently read back. The old
deployment metadata remained unchanged before one `serviceInstanceRedeploy`.
The old paper variable map is preserved privately; it is not an automatic inverse
because its native writer is expired.

New deployment `6de5c84c-e346-4fd8-bbc4-9cb766cc166e` reached SUCCESS. It was
rebuilt: observed image digest is
`sha256:8e107cb2b1688c6d186f094ba9392487c7cb17a9609351730dbb0dbceec20504`,
different from the previous image. Fresh checks prove the same 142 runtime files /
2,113,754 bytes / source `50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb`,
requirements lock `35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b`,
Python 3.12.14 and interpreter hash
`4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3`.
The app remains UID10001. Exact image reuse was neither assumed nor claimed.

One separately recorded restart of this new stateless closed deployment was
acknowledged and actually recovered. Public health changed from instance
`9abd9b83-587c-4dcb-a3a6-0859d24836e6` to
`cc27b941-bbfd-4fa4-9e01-2c3c37eb49a6`, with source/UID/Python unchanged.
The restart does not prove recovery of the old trading model. It demonstrates
the working closed recovery path available for the resource experiment.

## Post-restart acceptance

Health200, anonymous v6 status401, foreign-Origin403, legacy colonies404 and
docs404 pass, all with `Cache-Control: no-store`. Public read-only Console
probe `18414f26…` confirms closed mode, disabled dotenv and absence of every
inspected provider/native password/login/CA credential name. It reads no such
credential values. Only the expected publishable-key name is present.

Forward scope probe `1900d742…` changes only its own process identity, and proves
at its sample that PID1 is Python/UID10001, owns the unique IPv4 loopback-compatible
8080 listener, answers with the exact expected app instance, and shares the
Console's visible v2 cgroup. Its 14 descriptor observations and bounded health
request expose no raw paths, environment or response bodies.

The effective allocation remains 50,000/100,000 CPU microseconds, 499,998,720
memory bytes and zero swap. The post-restart metadata sample reports 80,764,928
bytes current/peak and zero OOM events. The first closed sample before that
restart was 105,312,256 bytes current / 105,930,752 peak. These are whole-cgroup
samples with helper/cache overhead and separate lifetimes, not isolated app
RSS, a cold-cache claim, a full replay peak or a long-term operating bound.

A fresh exact-project Supabase read-only metadata check proves the old run still
has protocol18, revision423, the original terminal head, four controls,
2,207 sources and 2,178 recipes. Its closing fence remains applied/recovery and
its finite binding expired. No migration, role renewal, native RPC or raw body
read accompanied this check. [Post-cutover receipt](supabase/audits/2026-12-16-paper-post-closed-baseline.json).

## Prepared trial and remaining action

The unexecuted hosted staging/operator candidates were repinned only to the new
deployment. Forty-seven hosted pure tests and 56 source-profile/probe tests pass;
the earlier 94-test checkpoint preceded the actual cutover. Scientific driver,
adapter, original wire and recovery bounds remain unchanged. The driver still
must reconstruct all 423 originals, eight accounts, two held positions and exact
terminal/head state; the independent parent enforces900s/1050s and owned cleanup.

All five local input copies were freshly streamed through SHA256, with stable
identities/modes and exact manifest `e78143b7…`; total size is105,538,985 bytes.
No private file has been uploaded and no hosted resource replay has run. The
specific browser upload approval is pending. The prepared destination is an
owned temporary directory on this exact service, using private loopback8081.
The public8080 worker remains closed after the experiment. It has no provider or
native credentials and cannot collect. The live-trading boundary is unchanged.

The failed emulated local trials remain failures. This baseline does not accept
paper profitability, same-cohort continuity, native authentication, an untouched
holdout or an expanded gene set. Keep the two EMA genes and existing resource/
wire/page/entry limits. Run the actual target experiment before changing the
maintained worker fingerprint or selecting the next paper operating contract.
