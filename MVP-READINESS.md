# Evolutionary trading bot MVP readiness

## December16: resource trial complete; recovery acceptance failed

The real canonical service/store/feed/HTTP-stack trial ran under0.5CPU and an
effective499,998,720-byte cgroup ceiling, using all4808 retained originals.
The initial two HTTP-read failures are preserved. Disabling idle reuse only in
the diagnostic sampler passed six narrow requests and114 full-case health
replies; the full case then failed900s recovery at975.105s before economic
replay. Max loop lag155.995s and the late outer timeout demonstrate ineffective
cooperative wall bounds under this workload. A140.125s successful health
request used60s HTTPX phase/inactivity limits, not a total-request deadline.
Observed partial cgroup peak311,484,416B, no OOM, zero provider/write attempts
and exact cleanup are not complete recovery acceptance.

The immediate implementation priority is bounded source-restoration
responsiveness/cancellation, followed by a separately reviewed full quota case.
A finite18 session does not intrinsically require checkpoint/HMAC/native19, but
cannot bypass that failed resource gate or subsequent hosted/owner acceptance.
The first dedicated hosted18 slice is planned as TLS/SCRAM session metadata with
zero native RPC dispatch; legacy canaries and app(None) do not prove it.
Continuous operation still requires source/kernel, receipt/key, interruption and
sustainable-growth proof. Economic originals account for68.4% of retained raw
wire; source-cache compression alone cannot solve that growth.

Production collection remains stopped. The old terminal/expired run, deployment,
authority and quotas are unchanged. No account setup is currently needed.
[Resource investigation and current priorities](PAPER-WORKER-RESOURCE-TRIAL-2026-12-16.md).

## December 14: owner archive released; paper run remains stopped

PR127 is merged, exact production/source/alias verified and actual owner archive
acceptance complete:423 originals over 17 pages, correct terminal head, eight
completed/eligible assessments and offspring at240, eight aborted/withheld
assessments at423 and two held positions. All eight required CI jobs pass.
[Release evidence](RELEASE-PR127-ACCEPTANCE-2026-12-14.md).

Paper collection remains stopped. Prior first-generation qualification is still
valid; a second complete generation, continuous operation, hosted cold recovery
and strategy edge remain unqualified. The next smallest resource gate measures
the existing protocol 18 service under the supported profile, without changing
caps, reopening the expired run or adopting protocol 19. A stopped-prefix success
would establish recovery to safe Stop, not uninterrupted sampling. The controlled
successor still needs its operating contract, fresh authority/deployment and
hosted gates. Source-only memory/portability proofs remain separate local work.

The following implementation notes describe pre-release preparation and remain
historical where they refer to pending PR127 release checks.

## December 14: archive implementation and measured decoder repair

The independent JWT-owner archive implementation passes 19 native cases and the
compiled synthetic browser flow; all 528 frontend tests, TypeScript and lint pass.
It reads committed history after writer expiry without worker recovery or writer
authority. The reviewed forward migration and exact production owner/browser
acceptance are separate release gates. [Archive contract](PAPER-OWNER-ARCHIVE-2026-12-14.md).

The new local source-only decoder passes 24 focused cases and an actual native
certificate experiment with a 328,843,264-byte fresh-process peak, below the
500,000,000-byte comparison target. It restored 1,831 marks/1,833 recipes through
three real fixture getters without a prefix oracle. The earlier recorded peak
was 563,986,432 bytes; these are separate synthetic-clock experiments. The
candidate is unshipped and depends on preserved local research. The separate
portable source-only candidate passes 24 fresh-copy checks with no repository
reads or network calls; it has no dense/native measurement of its own.
Maintained composition,
joined source/kernel/tail/held recovery, isolated encoder and steady coexistence,
real Linux quota/TLS and unattended operation remain open.
[Safe derived measurement](supabase/audits/2026-12-14-source-checkpoint-memory.json).

Dedicated provider replacement and user-confirmed old-key retirement are complete.
The current expired terminal run stays closed. The next operating dependencies
are maintained checkpoint composition and an explicit sustainable original-retention
envelope, followed by target-host seeded/held recovery and a controlled successor.
The memory result does not change the existing 128-MiB full-prefix admission
cutoff. [Current ordered TODO](TODO.md#active-production-paper-plan--november-17-2026).

The December 9 and earlier sections below retain their historical scope.

## December 9: first production evolution accepted; finite run closed

The full-original forensic replay verifies the actual production evaluation,
selection and following generation, not just a deployed service or synthetic run.
All 423 economic entries matched their independently reproduced candidates and the
native final head/hash. Generation 0 completed all eight eligible assessments over
07:31:43.689034–08:31:43.689034 MST on December 3. Eight offspring committed at native
entry 240; a subsequent generation 1 evaluating decision committed at242. Initial
capital and the explicit fill scenario were equal across the evaluated population.

The terminal original at423 preserved eight accounts, both remaining open paper
positions and reserve exactly. Its interrupted generation 1 assessments are aborted
and unscored; two complete generations are not claimed. The 2,207 source and 2,178
recipe originals are retained. A17-minute initial source gap was followed by 1,037
consecutive eligible minutes, sufficient for actual warmup and the verified window.
[Detailed postmortem](PAPER-PILOT-POSTMORTEM-2026-12-09.md) ·
[Derived acceptance receipt](supabase/audits/2026-12-09-paper-pilot-replay.json).

The run closed under `recovery` at 09:18:48 MST on December 3; its finite authority
expired December 8 at 00:22 MST. Pre-closing102,474,290 accounted bytes exceeded the
planned102,232,064 collection cutoff. Preserve the terminal run. Railway's process
is healthy, but no current collection, new pilot or unattended continuity is
accepted. The hourly monitor ended on its first December 2 problem check.

The audit host replay passed the unchanged shared 900-second/128-MiB/1,024-entry/
4,096-page policy:100,564,091 charged original bytes, 210 pages, 348.462 seconds and
139,788,288 bytes peak RSS. This is actual retained-data/kernel correctness on
macOSarm64 using a separate archive export. It is not target-quota Linux transport,
restart latency, automatic recovery or ongoing source coverage acceptance.

The next dependencies are:

1. Finish private replacement/validation of the dedicated provider credentials.
2. Prove a low-memory continuation revision and a sustainable retained-original
   operating policy; faster checkpoint loading alone does not change the prefix cap.
3. Prove seeded/held recovery under the real worker quota, terminal safety,
   provider/storage/resource tails and the $20/month pilot ceiling.
4. Verify durable owner history after finite writer expiry; prepare a controlled
   successor with separate finite authority and owner Start after its gates pass.
5. Compare the two-EMA search with equal-budget fixed/random/cash/passive controls,
   realistic all-outcome costs, multiple seeds and untouched holdouts.

Steps1, offline codec design, history-read preparation and data/strategy research
can proceed in parallel. Heavy measurements and releases remain coordinated. The
source-only native-client prototype still peaks at 563,986,432 bytes, above 500MB;
it is unshipped and does not include joined held-state recovery. Preserve all
source/receipt/HMAC/alias/canonical and clock guards in any new revision.

PR122's implementation CI and prior canary/pre-seed recovery remain accepted
within their original scope. This batch adds precise streak/recovery UI wording
and four service-admission boundary regressions without changing worker behavior,
limits, migrations or genes. Full501 frontend cases,25 focused Python checks,
14 partition guards, TypeScript and targeted lint pass locally; exact-head CI and
Vercel production release are recorded separately by the reviewed PR.

Paper fills remain explicitly uncalibrated reference-mark scenarios. Profitability,
real custody/signing/submission and live risk/reconciliation acceptance are separate.
Funding, signing and swaps require separate authorization. [Current ordered TODO](TODO.md#active-production-paper-plan--november-17-2026).

All earlier dated sections below are historical. They do not override the terminal
run, expired authority, resource profile or current acceptance described above.

## Historical production acceptance — November 20, 2026 MST

[PR121](https://github.com/TOOTRJ/TheDashboard/pull/121) is merged as
`4d5afc73b7fa1c7975150fd315303cc3abd392e5`; its tree matches reviewed head
`eea01c3a078087d474260cdf8f170720f4637048`. All eight jobs in
[CI run 44816584737](https://github.com/TOOTRJ/TheDashboard/actions/runs/44816584737)
passed. Exact Dashboard Vercel production [deployment detail wQuLktFJc51vDJQ78UsVT6oQAiZ9](https://vercel.com/orderoftheredjester/the-dashboard/wQuLktFJc51vDJQ78UsVT6oQAiZ9)
is READY, and exact Railway deployment
`51616703-20b1-49c6-88cf-ee0978768299` is SUCCESS/running from the reviewed export.
Branch previews remain disabled; no additional cloud environments were created.

The release fixes typed stale-sample recovery, cleanup before clearing or
publishing work, repeated mark parsing in bookkeeping, and current-mark admission.
Structural/causal defects and uncertain storage still fail closed; no original
bytes, clocks or freshness limits were relaxed. The finite credential-renewal
operator is released with lifecycle locking and full role/table/column ACL
regressions. No renewal or new schema migration was applied.

The replacement owner-bound run `f917c736-8687-46bc-9756-8e353346cb04` passed the
bounded actual owner Start → samples → Stop canary. Both HTTP request IDs match
their native originals. The settled retained prefix is **2 sources, 1 mark,
2 controls, head 0, 16,477 bytes, zero economic entries and rejections**. One
complete Jupiter/RPC trio was independently reconstructed; original mark receipt
ages were 1.268440/0.809809/0.493566 seconds. The other source is a retained
incomplete Stop-cleanup attempt with zero provider HTTP requests. It is not a
second accepted market observation.

A same-image restart was acknowledged. Fresh owner-authenticated status restored
the same run, original Stop and head 0, one accepted source record, no pending
work/reconciliation, and zero process-local sampling/provider counters. All 27
Railway variables and the native prefix were unchanged. The retired old pilot
login is now independently verified closed, with zero sessions; its head 2,
2,017 sources and 29,107,236 retained bytes remain intact. The new pilot role was
not changed. Its finite deadline is **November 27, 2026 at 20:51:42.328016 UTC
(13:51 MST)**; there is no automatic renewal.

Fresh November 20 full/production advisory checks return zero findings and no
accepted exceptions after GitHub withdrew `GHSA-fc5q-39xc-vjpf`. Remove its obsolete
policy exception and update the dated review in a separate small PR; the earlier
November 17 counts remain historical. No policy or lock change is included here.

**Collection remains stopped.** Before continuous collection, implement and
accept native closing/Stop capacity reservation and exact accounting. The
representative seeded planning scenario is 58.40 MiB/hour at ideal 20-second
intervals, not measured sustained hosted throughput or a storage guarantee. A
3 MiB terminal reservation is a private proposal, not installed or fully proved.
Then begin a reviewed qualifying observation window: 915 complete warmup minutes
plus the full 60-minute evaluation means at least 975 qualifying minutes
(16h15m), plus alignment, gaps and scheduling, before the first replacement.
No production v6 evaluation/replacement, profitability or unattended acceptance
is claimed. [Release evidence and remaining gates](RELEASE-PR121-ACCEPTANCE-2026-11-20.md).

## Historical production paper pilot checkpoint — November 17, 2026 MST

PR119 is merged as `39789c7821421b51050330b039b3578c12574f89`; tree
`5eb5875503c1c25274c1b552417cdfe6603f59a0` matches tested head
`da4f038a0c102e65be40b2da010cdca34dcf0b69`. All eight checks in
[run 44233575575](https://github.com/TOOTRJ/TheDashboard/actions/runs/44233575575)
passed. PR118's changes are included and that PR is also merged. Exact Vercel
production `dpl_AMugaSQeHkowAUz7Vnn4gZZFP7dF` is READY from the merge and serves
[the production Probes page](https://the-dashboard-chi.vercel.app/probes). Branch
preview deployments remain disabled; no new environments were created.

Railway deployment `3848ab59-c044-487c-a115-c41dd94b46a5` is SUCCESS/running from
the reviewed 140-file export, manifest
`e7fc25a31c77647a4ede75d705ca3e34edf65ba239c492f564cbe968952d2baf`.
The actual 138 copied runtime files match manifest
`b962906934110bb50149bfb9a704c46f21366844551f2eca16d2f2f537f26833`;
the application runs as UID 10001 with CPython 3.12.14. The empty libpq service
option is removed. Pinned TLS/SCRAM/channel-binding settings remain intact.
Health 200/version, anonymous 401, foreign-Origin 403 and docs 404 all use no-store.

The approved signed-in app account owns a fresh finite pilot; the unused old
login is closed and no account history was transferred. Both actual HTTP 202
Start/Stop request IDs match their retained native originals. One complete
Jupiter/RPC trio was retained and reconstructed through the public parser; its
original receipt ages were 1.205/0.764/0.461 seconds. A second partial attempt
was also retained, with no mark or economic transition. Native retained bytes
were 18,376, two sources, one mark and two controls. The worker reached stopped.

A deliberate same-image restart was acknowledged. Fresh authenticated status
restored that original Stop and source mark with head 0, no reconciliation and
zero new sampling attempts; native counts and bytes were unchanged. A NEW
owner HTTP 202 Start then began continuous warmup on November 17 evening MST.
Early monitoring confirms increasing genuine source/mark records and qualifying
minute observations, with no economic entries before seeding. The initial
resource sample was 97,060 KiB peak application RSS; its bounded two-second cgroup
CPU sample was 0.095 vCPU and included the diagnostic console. Keep the existing
single 0.25 vCPU/500 MB replica. These are early samples, not sustained capacity or
monthly-bill acceptance. No billing/account-wide changes were made.

PAPER-06 remains OPEN: 915 qualifying warmup minutes plus the complete 60-minute
first evaluation require at least 975 qualifying minutes (16h15m), plus alignment
and gaps, before replacement. Continue into another generation and verify
holdings, assessments and lineage. A running warmup is not evolution or profit
acceptance. The scoped login expires November 24 at 20:22:22 MST; it has no automatic
renewal. Closed deployment 04c592a8 remains a verified rollback candidate.


## Earlier paper launch plan — November 17, 2026

Follow [the active TODO checklist](TODO.md#active-production-paper-plan--november-17-2026).
The user selected one production Supabase database and one Vercel project. Use
pull requests and offline checks, then deploy `main` directly to production;
preview/staging provisioning is not a launch dependency.

PR116 is merged as `f4dc39fc4ae1586386f7b79d7f22d989321cbef0`, with the same tree
as `d6fc3b24`, which passed all eight jobs in
[run44207545134](https://github.com/TOOTRJ/TheDashboard/actions/runs/44207545134).
Exact Dashboard production `dpl_nvM5mA7PjgNTA8phDwNNAqYcHZSp` is READY from that
merge. The maintained runtime joins original observations, the two-EMA model,
atomic state/history, original-command reconciliation, restart and owner controls.
Railway deployment `2be1bce1-32f1-4a5b-889e-f93300dc08ee` is SUCCESS/running
from the tested export. Health/version, anonymous401, foreign-Origin403 and no-store
checks pass. The selected signed-in app account now has a fresh scoped pilot, deployed as
`9b95c77a-060c-4e81-b5cc-d93c6963ff2c`, and the unused former login is closed.
Owner status is verified but recovery failed because explicit empty libpq service
triggers profile lookup. An isolated hosted repair proves the same pinned native
TLS/SCRAM/channel-binding connection and head0; release the one-option correction
before authenticated provider/Stop and sustained acceptance.

The narrow frontend precision follow-up matches the kernel's 36-place fractional
money strings. Four untouched real-service synthetic ASGI statuses and 61 history
pages pass the actual frontend parsers; all 491 frontend tests, TypeScript and
targeted lint pass. Its CI/merge and exact production receipt remain pending.
Production public selection is `paper-v6`, using
`https://dashboard-paper-worker-production.up.railway.app` and the existing
[owner dashboard](https://the-dashboard-chi.vercel.app/probes).

The exact Dashboard database has verified immutable base migration16 and separate
forward migration17 search-path hardening. All 19 native journal/security/operator
cases pass with zero skips, plus 10 operator mocks. Database and frontend release
acceptance do not close hosted image/configuration, TLS/auth, provider/native
latency, Stop/restart, resource/quota/storage or operating-cost checks.

Paper acceptance still requires bounded hosted faults and measured resource/quota/
cost checks, followed by 915 qualifying warm-up minutes and a full 60-minute first
evaluation: at least 975 qualifying minutes, plus alignment and gaps. Verify the
first replacement and continuation into the next generation. Synthetic source
minutes and a warmup-only hosted trace do not satisfy this sustained gate.

PAPER-08 remains open before unattended operation: missing-minute recovery or
fresh-run succession, verified compact checkpoints, bounded replay, physical
storage/control accounting and renewal before the finite pilot credential expires.
A supervised first generation does not establish long-term continuity. Live
trading still requires promotion, custody, independent risk, transaction and
wallet reconciliation, an unsigned shadow trial and separate funding/signing
activation authorization.

The remaining sections retain dated evidence. This active TODO/readiness record
controls the current order and the user's single-production deployment choice.


**Final warmup control check:** the dashboard now permits a new original Start after a verified pre-seeding Stop (null model projection, sequence0), while a stopped economic model remains terminal. Reconciliation, busy work and unresolved controls still block Start. All494 frontend tests pass, plus TypeScript and targeted lint. The hosted isolated native repair measured three journal reads at136043/203090/199670 microseconds; these are bounded connection/read timings, not full provider-ingestion or sustained pilot acceptance.

## Historical status — 2026-10-21

The app/API baseline, worker foundations/B1, Paper Dashboard controls and eight-job CI repair are released through PR110. PR107's standalone failure remains historical. [PR111](https://github.com/TOOTRJ/TheDashboard/pull/111) is merged as `1fcbf0c84f4fcb5f8b06095e498df1a3965adea6` at `2026-10-22T02:48:43Z`. All eight jobs in run39708763776 pass; head `764d00a`, tested checkout `ebe02c7` and actual merge share tree `aa7576cebc2608122324a8a8bba0d14d1f0c498c`. Fresh scoped fetch confirms the merge; exact Dashboard production `dpl_Gs8rhCg6i9PNgwS1pRXipUtdZ9hG` is READY in 17 seconds from that source/current canonical alias, with all four read-only smokes passing at 02:55:31.586Z and zero writes. This releases PR111's documentation/V11b review archive only; it does not accept the newer prepared app/guard/fee/V12 batch, which is not yet accepted by exact-head CI/release. [Exact release receipt](RELEASE-PR111-ACCEPTANCE-2026-10-21.md).

B2 V12 now passes all 24 actual local native cases in 65.258685 seconds, zero errors/failures/skips, with all 896 source hashes unchanged and normal exact-owned cleanup. Independent accounting/encoded scalar plus LF, three-/six-pin closure and duplicate-original/getter-snapshot races pass. The wider `false` Accounting envelope is corrected. This is private bounded laboratory proof: admitted maxima, full seven-pin Stop reserve/liveness, production-owner design, current-base composition/CI and source adoption remain open. [V12 exact evidence](B2-NATIVE-ACCEPTANCE-2026-10-21-V12.md). The [earlier experiment record](B2-NATIVE-EXPERIMENTS-2026-10-21.md) and review-only V11b bundle remain historical; no prior receipt is overwritten.

Broader audit work is running in parallel. The final composed Node 24.19.0 frontend suite passes 442/442 in 22.70247275s, zero failures/cancellations/skips/todos, including six new Helius cases; the earlier 436 proof is retained. Nestegg's latest eleven goal-math cases pass after peer corrections. Guard v5 has45 focused passes and an original-config generic build. Whole-project types pass and lint has 0 errors/40 warnings. Compiled synthetic-loopback browser observations pass ordinary goal saving, above-cap unavailable states and Alice→Bob isolation, with 0 inspected console errors/warnings; the final receipt verifies owned cleanup, and these flows do not prove real Supabase RLS. The 1001-row trade browser flow and minor above-limit pace legend follow-up remain open. The application advisory gate remains INCOMPLETE after both the original 120-second failure and bounded full/production npm recheck hit public network timeouts. There are no findings counts or exception extension; Helius runtime audit 0 is a separate lock and does not close this gate. These app batches are still prepared, not yet accepted by exact-head CI/release. Household calendar, inflation, retirement/RMD ledger and calibration remain open. The all-opportunity fee component is now part of the prepared source composition; a fresh locked CPython 3.12.14 environment passes 21 new/existing fee cases in 0.598s and pip check, with no runner integration or CI/release acceptance. BASE-03B's matched-budget reference controls and frozen-seed/training-only selection already exist; representative historical validity remains unproved. PR111 is released; its accepted tree does not include this prepared batch. Helius project-only read setup is accepted through exact six-tool client configuration and one actual configured-launcher public-System-Program read, with 0 writes/stderr and child cleanup; Helius tools are not hot-loaded in this chat; its current tool inventory contains none. Runtime peer warnings remain, and telemetry suppression is not a general sandbox. [Tooling details](HELIUS-TOOLING.md). [Parallel audit, corrected released checkboxes and dependency matrix](PARALLEL-AUDIT-2026-10-21.md).

Railway's replacement token and exact closed service configuration verify. The user confirms all three historical provider keys are Dashboard-only; manual key creation and private handoff are the remaining user-dependent action. A fresh exact-Supabase read-only check verifies all 32 original finite principals from 16 issuance records: original normalized identities/OIDs match, all registry-revoked/NOLOGIN/expired, zero sessions and no reused names. This does not validate new keys or a new runtime. Scoped rotation/usage review, platform recovery and fresh image/mode/TLS/Auth precede hosted activation. Current names/settings do not prove historical exposure absent. [Incident assessment](RAILWAY-INCIDENT-ASSESSMENT-2026-10-21.md), [fresh credential scope and limits](PARALLEL-AUDIT-2026-10-21.md).

| Milestone | Work remaining, in dependency order |
| --- | --- |
| Paper MVP mechanism | B2 admitted maxima/seven-pin reserve and remaining transitions → reviewed current-base adoption → complete source/clock/native commit/readback/reader join → exact restoration/retention/UI compatibility. Preserve original unknown-command reconciliation and two EMA genes. |
| Hosted paper MVP | Complete incident response and reviewed package/migration/rollback → fresh closed deployed image/config/TLS/Auth → bounded multi-window/fault/interruption/overlap acceptance → sustained resource/storage/quota/cost and genuine 915-minute trace within the approved $20/month pilot design ceiling. Initial Railway/account setup and the original finite owner hour are already complete. |
| Honest evaluation | Family registry and split/availability/cost contracts → same-domain operational-solver/random adapter → authorized representative corpus and calibrated all-outcome scenarios → predeclared seeds/forward windows/final untouched holdout. A synthetic winner or seed count is not independent market evidence. |
| Broader dashboard audit | Finish new app/Nestegg source-specific browser/composed checks and release; then household calendar/units/shared ledger/distribution research, actual export completion, broader browser/accessibility/compiler-warning and documentation gates. These lanes can run alongside the bot mechanism. |
| Real-trading MVP | Empirical promotion gate plus dedicated custody/independent risk → token-atomic transaction validation → durable original submission/uncertainty reconciliation → wallet/fill/P&L reconciliation → unsigned shadow/fault proof → separately authorized funding/signing/tiny activation. Candidate evolution remains paper-only; a promoted fixed champion is the initial live design. |

Continuous paper operation, realistic economics and every live-trading gate remain open. No release of the new app/guard/fee/V12 composition or provider upgrade is claimed. Use [TODO.md](TODO.md) for the authoritative ordered work. October16 and earlier sections below are historical and do not reopen completed app/API releases or account setup.

## Historical status after PR104 — 2026-10-16

PR104 is merged as `9403e14bce9439060b468f8eb5fd2763149603f9` after all seven jobs pass at225466a in [run38984914265](https://github.com/TOOTRJ/TheDashboard/actions/runs/38984914265). Exact Dashboard production is READY from that merge and four read-only application checks pass. SEC-05B's exact Next/config16.4.2 release is complete; the braces exception expires October26 and QA-01C compiler-warning cleanup remains open. [Release receipt and precise limits](RELEASE-ACCEPTANCE-2026-10-16.md).

Next is the separate app's final-head CI and exact-target release, then the reviewed two-table API baseline/grants, followed by the worker source/clock/epoch/ID/journal/restoration/reader and closed-hosted joins. The rebased app preserves all29 local acceptance inputs; its379-case/type/build/scoped-browser receipt still describes historical7ddsource and does not accept the hosted app. Keep Railway closed. The [Jupiter documentation recheck](JUPITER-DATA-RECHECK-2026-10-16.md) informs the selected prospective profile; deeper data quality, cost, calibration and capacity research remains required. The finite original owner hour remains accepted, while continuous paper and every live-trading gate remain open.

## Historical checkpoints before PR104 acceptance

The October14 critical/high framework fixes are implemented locally through
exact Next/config16.4.2. Full332 frontend cases, TypeScript, fresh isolated
build, zero-production-advisory audit and compiled fake-account protection/
replacement/logout checks pass within their documented scope. Lint retains80
visible warnings, including48 newly enabled compiler diagnostics tracked in
QA-01C; one mouse-menu activation remains to retest in the app follow-up.

The two-way scheduling experiment still encounters ECR quota. Its replacement
restores original four-way scheduling and uses verified official Docker Hub
mirrors at the exact original manifest/config hashes after a rate limit.
All four required shards and existing identities/deadlines remain;106 focused
checks pass. Complete new-head seven-job acceptance and PR104 release are next.
Native archive delivery is deferred. Production remains PR103 until the exact
release is verified; no migration or Railway activation is performed here.
The completed October16 [run38981368987](https://github.com/TOOTRJ/TheDashboard/actions/runs/38981368987)
passes six jobs; SQL4 fails the retired-ID assertion after all four image
preparations succeed. The test-only current-history correction passes seven pure
regressions and all five local ARM native cases (55.722s, zero skips), with the
original model/SQL/guards and retirement assertions preserved. A complete new-head
run remains required. [Repair and limits](services/vonneumann/RESTORATION-FIXTURE-WINDOW-REPAIR.md).

Historical October13 exact-head CI is [run38464960221](https://github.com/TOOTRJ/TheDashboard/actions/runs/38464960221)
at81474c1: six jobs PASS, SQL4 image preparation FAIL, zero SQL4 tests executed.
The35m2s run is settled and PR104 remains open. Five bounded pulls still hit
registry quota, so release now depends on reviewed content/transport verification
and actual export/load evidence. No hosted result is replaced by a local pass.
The separate final app source passes379/379 plus desktop/mobile fake-browser
controls and dialog focus recovery. Local worker security/source/model/parser
joins pass their scoped checks. The complete composed ordinary shards now
execute2,005 cases with zero unexpected skips; a separate actor/catalog-only
prototype passes14 actual local PostgreSQL cases. These results do not prove
the native source/clock/journal/restore/reader joins or hosted operation.
Production remains the exact PR103 source below, and Railway remains closed.

Immediate work is narrowed to complete hosted acceptance of the native fixture
correction, then PR104 release and the already tested app fixes. The unused archive verifier and one cached
ARM export are exploratory evidence, not an accepted CI delivery path. API
baseline/controller preparation and broader native prototypes are paused until
those releases; no additional user setup is currently required.


The supervised, zero-cost paper hour is accepted. The original owner run reached
revision 514 with 504 accepted prices, one GA replacement, eight equally funded
children, two closed trades and 32 contiguous acknowledged events. The repaired
owner history and repeat read passed. This proves a finite mechanical pilot;
continuous evolution, exact process restoration and strategy performance remain
unaccepted. [Original evidence](supabase/audits/2026-10-08-owner-hour-first-replacement.json).

PR99–PR103 are merged. The last verified production source is PR103 merge
`92d3d4313e4a8648a0d65bebd41b5029b55826be`; its exact Dashboard deployment
`dpl_T2Rq6Lyz8mBCnpfGjXPCZRY1tT7h` was READY with the canonical alias and
four read-only application checks. The historical owner-hour acceptance was
not repeated. PR97's earlier snapshot is historical, not the current baseline.

[PR104](https://github.com/TOOTRJ/TheDashboard/pull/104) contains the corrected
complete original-v2 SQL semantics, guarded atomic native laboratory admission,
original-wire restoration, measured conservative retention, an inert checkpoint
inspector, NEST-05A result/reply ordering fixes, and bounded synthetic browser
acceptance. Strict boolean/integer configuration rejection is already repaired
in PR99. Focused local proofs pass; this does not establish complete release
acceptance or a real-provider runtime.

The previously completed exact-source [run38444382423](https://github.com/TOOTRJ/TheDashboard/actions/runs/38444382423)
at `c04be4fb536c593541603a7e7c6c1140771b139d` completes33m57s. Frontend, both
ordinary groups and SQL1–3 pass, including historical/current source-lineage
repairs. SQL4 again refuses one original restoration decision. The test-only
follow-up paces acquisition before its first recorded receipt to avoid spending
almost a second on the legacy integral action. It preserves the actual receipt,
unchanged five-second guard and negative expiry/reconciliation cases; all five
native cases pass34.233s locally. PR104 remains open until all seven actual
new-head jobs and exact release checks pass. These are paced laboratory proofs,
not unpaced continuous-runtime or latency-tail acceptance.
See [CI-VERIFICATION.md](CI-VERIFICATION.md).

The reviewed follow-up also repairs Portfolio session publication and owned
write acknowledgments, makes Reports/Settings sample actions explicit, and
passes finite compiled fake-browser cases. Its complete local frontend suite
at `0609db36b168a803283d57e3302a54c8ebbecaaa` passes 332/332, zero skips.
The safe owned-process refusal diagnostics preserve cleanup requirements.
These app and local test results do not replace the seven hosted jobs or the
exact Vercel release gate. The prospective worker remains closed.

The latest completed [run38458301073](https://github.com/TOOTRJ/TheDashboard/actions/runs/38458301073)
at 22bd538 finishes 36m17s: frontend, both ordinary groups and SQL1–3 pass.
SQL4 fails only immutable registry image preparation, before any SQL case.
The reviewed bounded coordination repair is adopted locally as 41d4ed0 and
passes 53 integrated mock/policy checks. It preserves images, guards, every
required SQL occurrence and deadlines. A complete repaired-head run remains
the next release gate; the READY exact preview does not replace that gate.

The separate reviewed prospective-source/recorder branch passes107 combined
offline checks; the independently constructed two-EMA model passes20 focused
checks, with explicit paper-cost provenance and exact microsecond cohort bounds.
Those local commits have not yet joined this release or a native runtime.
Full raw source admission, authenticated epoch/inventory registries and original
readback remain the next dependency; no research authority flag is activated.

The subsequent factory-owned checkpoint optimization is adopted locally as
`4685741`. Its14 new ownership/continuity cases and16 existing restoration cases
pass; root's five actual native cases pass32.342s with unchanged source/lease
guards. SQL4's subsequent complete hosted group passes with the same original
pair; a complete corrected-head hosted run is still pending, so PR104's merge gate
and the worker's closed status remain in force.

Railway remains at ordinary closed deployment
`cf05895d-adc5-427f-873e-82ad6606e5a1`, with the original variable map restored and
finite credentials revoked/NOLOGIN after the hour. Supabase's installed selected
paper contract is the earlier v5 package; the new research validators are not a
production migration. No live funding, signing or swaps are available or authorized.

| Order | Remaining gate | Dependency and acceptance |
| --- | --- | --- |
| 1 | Release the bounded PR104 laboratory and app repairs | Resolve persistent registry preparation quota with reviewed immutable runtime content/export/load/producer evidence; retain restoration/source/lease guards, exhaustive occurrences and deadlines. Require all seven actual test jobs and exact-source/project release checks. |
| 2 | Freeze real-provider v3 source/trust/model interfaces | Preserve synthetic v2 and existing v5 meanings. The recommended Jupiter-only prospective profile retains original observations and explicitly sampled close-only bars; it is not historical OHLCV or executable-quote evidence. |
| 3 | Implement recorded acquisition and model in parallel | After interface freeze, bind authenticated recorder scope, original raw bytes/IDs, integer clocks/process epochs, causal availability, gap refusal and the two EMA genes. Hashes alone do not authenticate a source. |
| 4 | Implement the v3 atomic native operator | Independently reparse evidence, enforce current scope/epochs, original-ID replay, final source/lease checks, complete projection pins and reserved data-free Stop. |
| 5 | Join restoration, measured retention and offline owner/API/UI fixtures | These can overlap after stable native contracts. Prove original-command reconciliation and retained holdings; measure physical growth and Stop reserves; preserve old/new reader compatibility. |
| 6 | Install and accept the closed hosted package | Prepare migration validation and rollback, reverify exact targets, then prove authenticated owner reads/controls against the installed package before activation. |
| 7 | Accept bounded multi-window and fault operation | Prove repeated windows, held-position interruption, kill/overlap/recovery, original-ID settlement, provider failure behavior and complete owner replay. |
| 8 | Accept sustained resource/quota/recovery operation | Measure provider limits, latency, physical storage and Railway cost against the approved $20/month design ceiling. A finite pilot does not establish continuous readiness. |

Security/dependency review and secret-free CI; dashboard/API honesty and privacy;
representative data, fill and objective research; and project-only Railway
maintenance can proceed in parallel. Restoration/retention design can start early,
but final acceptance depends on stable versioned native contracts. Empirical
multi-seed held-out grid/random/cash/passive/GA comparisons remain required before
trusting rankings or adding genes. The broader app/Nestegg audit is a separate
parallel closeout lane; a paper-bot milestone does not complete the entire dashboard.

Use [TODO.md](TODO.md) for the actionable dependency order and
[CONFIGURATION-PREFLIGHT.md](CONFIGURATION-PREFLIGHT.md) for recorded releases.
Keep the two-gene, eight-member, single SOL/USD reference profile. More genes,
assets, libraries and live execution do not precede these correctness gates.

## Historical implementation checkpoints

The dated notes below preserve the evidence and limitations at each checkpoint.
Their descriptions of a next task, pending login or failed pilot are historical;
the current status and gate order above supersede them.

**Explicit portable model and compact transport — 2026-10-12:** PR96 is merged as
23692fe5dc727c8b71e25b41daee752b7a65f2d2. Exact Dashboard preview and production
are READY; canonical alias and all four read-only probes pass. Fresh GitHub/Vercel/
Supabase/Railway identities match. The dedicated Dashboard sign-in saved correctly.

03B3C2B2A integrates the integer operator under separate version2 model/config/
assessment/lifecycle/component/checkpoint/transport headers. Nine focused cases
cover201 commands across three seeds/four windows,96 offspring and assessments,
both mating modes, fixed controls/parentage, common founders/strategy draws,
version/config denial, restart and data-free Stop. Seventy old full/compact wire
pairs and both legacy source hashes remain unchanged. SQL primitive equality and
fork/evidence/lineage/rehearsal/package regressions pass. [Scope and next gate](services/vonneumann/NATIVE-PORTABLE-GA-MODEL.md).

**Next isB2B's independent complete SQL proof of original v2 semantics.** Parent
B2/B/C2/C remain open; no native/restoration/hosted authority. Then03 atomic effects/
forward migration,04 exact restoration and05 retention/closed hosted acceptance.
Fill/objective/baseline calibration still gates continuous paper operation. No
hosted worker/database or live execution change; no new user setup is needed now.

**Mutation portability finding and proposal — 2026-10-12:** PR95 is merged as
9f032238f5b7f5292f0bbf61fcf7468ddb74a4f2; its exact production and canonical alias
are READY and all four read-only release probes pass. Dashboard target identities
still match.03B3C2B1's offline experiment finds145 different integer EMA periods
across71582 constructed Gaussian rounding-boundary inputs between macOS Python
and pinned Linux PostgreSQL. These are synthetic inputs, not production failure
rates or proven reachable seeds. Direct Gaussian substitution is not justified.
Follow-up on the exact declared Linux worker base finds two period differences
in149080 synthetic inputs; both are confirmed by read-only math expressions on
the verified Dashboard Supabase database. No schema/data/function writes.

A separately versioned integer triangular mutation proposal passes4128 complete
Python/SQL traces plus16 maximum-counter/interior traces, with three SQL cases
covering invalid inputs, installation guard and client denial. The old model,
native package and hosted worker remain unchanged. [Findings and implementation gates](services/vonneumann/NATIVE-MUTATION-PORTABILITY.md).

**Next is03B3C2B2:** explicit new model/config/operator versions and independent
complete offspring/configuration/transition validation. ParentB/C2/C remain open.
Then03 atomic native effects/forward migration,04 exact restoration and05 retention/
closed hosted acceptance. Longer-window fill/objective/baseline calibration still
gates continuous paper operation. Live trading remains outside authorization.
Historical release checkpoint: B1 initially awaited the dedicated Dashboard
sign-in while PR96 was open. That request is resolved; PR96 and PR97 are merged
and their recorded release checks passed. See the authoritative current status.

**Optimizer graph, selection RNG and parentage — 2026-10-12:** PR94 is merged as
a2d646e306946a1267ac21609aff42447a37a289 with exact production/canonical-alias/
read-only checks passed. Fresh Dashboard GitHub/Vercel/Supabase names, immutable
IDs and owners match; Railway project/environment/workspace remains correct.

PAPER-COMPACT-03B3C2A independently checks the allowlisted graph/software/types/
aliases/order, cohort/genome/result/selection mirrors, two-EMA controls, exact
founders/restart clones, unchanged ordinary genes/names, namespaced MT19937 state
and draws, stable tournament ties, crossover/asset consumption and full recorded
birth parentage. All 12 actual SQL cases pass over 165 commands, 60 state/word
vectors and 42 namespace/random/sample expressions; seven unchanged native-package
cases pass. Warm quote p95 is 592.044 ms with three resolutions; replacement
p95 is 967.632 ms. [Proof and research](services/vonneumann/NATIVE-OPTIMIZER-SELECTION.md).

**The full gate is still open.** Completed offspring Gaussian mutation is not yet
independently derived. A test demonstrates that a changed in-range offspring
period with consistent mirrors can pass this partial layer; mutation/restoration
authority explicitly remains false.03B3C2B is next: exact per-child mutation,
Gaussian cache/math/rounding proof or an explicitly reviewed new portable operator
version. Parent03B3C2/03B3C stay open;03 native effects/migration,04 restoration
and05 retention/closed hosted acceptance remain ordered dependencies. No native
package/grant/runtime imports this research wrapper. No hosted migration or worker
change, paid data call or live execution. No new user setup is needed now.

**Independent assessments and common windows — 2026-10-11:** PR93 is merged as
af8f51cf5a7d311cae5aabcd52e037f90d10e8f0 and its exact production/canonical alias/
read-only release checks passed. Fresh Dashboard GitHub/Vercel/Supabase target
names, immutable IDs and owners match; Railway project/environment/workspace/
service and unchanged deployment/resource settings still match.

PAPER-COMPACT-03B3C1 independently derives exact ROI/fitness, frozen terminal and
withheld interrupted records, revision/source/policy/window provenance, ordered
displayed cohort/results and the single assessment event at its actual operation
boundary. Eleven SQL cases pass over 165 complete commands and 160 independent
fitness cases; twelve causal/risk regressions and seven unchanged native-package
checks pass. [Proof and further research](services/vonneumann/NATIVE-ASSESSMENT-TRANSITION.md).

Next 03B3C2 still gates complete optimizer graph/software/aliases/map order,
cohort/genome/result mirrors, seeded RNG/draws/stable selection, genotype controls
and actual lineage.03 then gates atomic native journal/receipt/identity/pins/
history/final source/lease/Stop resources;04 exact restoration and05 safe retention/
closed hosted acceptance follow. Full validation quote p95 is 474.529 ms, including
three resolutions; the remaining semantics/effects/COMMIT/hosted tails are
excluded. Native performance/budget and trading profitability remain unproved.
No hosted migration or worker change. No user setup is needed now; the worker
remains closed and no live execution is authorized.

**Independent causal trading and risk replay — 2026-10-11:** PR92's source/EMA
boundary is merged as1c61cdabae4ee0deecd0ae591f4d5bda242a2731 and exact production/
alias/read-only release checks passed. Fresh Dashboard GitHub/Vercel/Supabase
IDs and owners still match. PAPER-COMPACT-03B3B2 now independently replays causal
signals, ordered protective/ordinary fills, original account-loss latch/recovery,
member peak/exact drawdown/terminal and control/replacement/restart outcomes.
Thirteen actual SQL and seven unchanged canonical/forward-package checks pass;
150 complete commands include threshold edges, expired signals, duplicate
decisions, recovery with eight holdings and Stop retaining holdings. Adversarial
commands pass source/economic checks before causal rejection.
[Proof and measurements](services/vonneumann/NATIVE-CAUSAL-RISK.md).

03B3B is complete offline. Next03B3C must independently derive assessments,
frozen/withheld/final metrics, exact fitness, complete optimizer/RNG/cohort
continuation, stable selection and actual lineage. The parent03B3 and03 native
atomic journal/receipt/identity/pin/projection/final-freshness/Stop boundary remain
open, followed by04 exact restoration and05 safe retention/closed hosted
acceptance. Full-wrapper warm quote p95 is469.678ms including three resolutions;
it excludes those remaining semantics, native effects, COMMIT and hosted tails.
No hosted migration or Railway change occurs. No worker setup is needed now;
the worker remains closed and no live execution is authorized.

**Independent source and exact EMA semantics — 2026-10-11:** PR91's economic
boundary is merged as a8ce47dad1de18751301aa6f8fc7fde44dd19c94 and exact production/
canonical-alias/read-only release checks passed. Fresh GitHub/Vercel/Supabase
identity checks match the authorized Dashboard IDs and owners; Railway still
matches its project/environment/workspace/service and unchanged deployment.

PAPER-COMPACT-03B3B1 independently checks source policy/epoch/sequence, canonical
request hashes, receipt/source/future/carried-age clocks, completed contiguous
minute/candle fingerprints and exact indicator continuation. All59 EMA periods
are recomputed with independent integer-ratio binary64 rounding, including the
seed values that the older provider path did not independently recompute.
The versioned worker-parsed manifest trust remains explicit; a response digest
does not authenticate the provider's raw response.
Fifteen SQL and21 Python/package checks pass over93 complete commands,639
binary64 cases and eight seed/continuation profiles. Full-wrapper warm p95 is
313.896ms for a quote and551–553ms for replacement/risk/held Stop, excluding
native effects, final lease/freshness and COMMIT/hosted traffic. Repeated locked
resolution remains a measurable composition cost.
[Proof, measurements and deeper research](services/vonneumann/NATIVE-SOURCE-TRANSITION.md).

03B3B remains open: next03B3B2 independently replays causal signals/actions,
ordered risk updates, terminal/control/recovery/restart timing and lifecycle
outcomes.03B3C then derives assessments/optimizer/cohort/selection/lineage before
03 native journal/receipt/unique IDs/pins/projections/final freshness/Stop
resources;04 restoration and05 safe retention/closed hosted acceptance follow.
This source proof writes no durable state and changes no hosted database or
Railway worker configuration. The worker remains closed. No user setup is needed.

**Exact economic/identity semantics — 2026-10-11:** PR90's locked resolution is
merged as4d044183f831c53e44e5db631298f4087db022c2 with exact production/alias/
read-only release checks passed. Fresh Dashboard GitHub/Vercel/Supabase and
Railway project/environment/workspace verification matches authorized targets.

PAPER-COMPACT-03B3A now independently replays integer-unit cash/holding/fill/cost
and economic-history evidence under the exact prior lock, with allocated UUID/
scope/role/revision checks.15 actual SQL and21 Python capture/format/package
cases pass over93 complete commands and128 fractional entry/exit pairs. A real
risk-abort capture bug is fixed: terminal members without a scored evaluation
remain unscored, while earlier scored snapshots remain frozen.
[Proof, measured limits and research](services/vonneumann/NATIVE-ECONOMIC-TRANSITION.md).

The parent03B3 remains open. Next03B3B enforces source/EMA/causality/risk/lifecycle
continuation;03B3C enforces assessments/fitness/optimizer/cohort/selection/lineage.
The validator writes no state or identity reservation. Original-ID journal/
receipt/unique insertion/pins/projections/final freshness/Stop resources and
production installer/readers still gate03; restoration and retention/hosted
acceptance still gate04/05. The worker remains closed, with no hosted migration
or Railway configuration change. No additional user setup is needed for this work.

**Locked checkpoint dependency resolution — 2026-10-11:** PR89's numeric boundary
is merged as d362266430a38072506b4546d708696dbb437573 and its exact production
deployment/alias/read-only checks passed. Fresh GitHub/Vercel/Supabase target
checks match the authorized Dashboard IDs and owners.

PAPER-COMPACT-03B2 now independently resolves the thirteen-slot canonical wire
under an owner/run lock, binds the exact prior, checks embedded scopes, complete
typed slots/member/generation/cohort/model identity, and charges retained byte
budgets before decoding. Both checkpoint expansions match Python for35 complete
commands across two replacements.17 actual SQL and17 unchanged format/package
cases pass, including stale-prior and serialization races, component locks,
limited installer/client denial and Stop with eight held positions.
[Boundary and measurements](services/vonneumann/NATIVE-LOCKED-CHECKPOINT.md).

This resolver only returns primitive evidence and writes no durable state.
03B3 is next: independently enforce complete economic/source/history/lineage/
optimizer/cohort semantics before composing03's original-ID journal/receipt/
dependency-pin/projection/final-freshness/Stop-resource contract.04 still gates
exact restoration and05 safe retention/hosted acceptance. The small quote wire
still requires retained state resolution, so full-contract latency and cost
remain substantial research. No hosted migration or worker activation occurs;
the Railway worker remains closed. No additional worker/database setup is needed.

**Independent SQL numeric/hash boundary — 2026-10-09:** PR88's stable partition
is merged as117d1d405107482a33a384c4d03a23c914226f8d. Exact production
dpl_F2GvAveiW7CTsSNHJNQ3dJ2M3gQx is READY and its canonical alias/four read-only
smokes pass. The dedicated Dashboard Vercel login is restored.

PAPER-COMPACT-03B1 now proves the canonical tagged numeric/hash boundary in actual
isolated PostgreSQL17. It rejects duplicate/noncanonical/oversized evidence,
preserves exact256-bit integers and IEEE-754 bits, and matches Python for509
finite values,256 mixed documents,19 complete owned commands and13 components.
Eleven SQL cases and seven unchanged package checks pass with the limited fixture
installer and client denial. Warm full-audit p95 is3.235ms for a small quote and
54.869–58.874ms for large replacement/bootstrap requests; this excludes economic
admission, locks, journal/projections, final freshness and COMMIT/hosted latency.
[Proof and remaining work](services/vonneumann/NATIVE-NUMERIC-WIRE.md).

03 stays open. Next implement locked typed dependency/prior resolution and the
independent model/economic/source/history/lineage contract, original-ID replay,
all pins, native Stop reserves and final-boundary source/lease checks. Then04
proves exact restoration and05 safe retention/hosted operation. This slice
installs no hosted functions, changes no native package/grants and grants no
runtime authority. The Railway worker remains closed and live trading gates
remain open. No user setup is needed for the next offline work.

**Stable partition and journal budget review — 2026-10-09:**
PAPER-COMPACT-03A implements a separate thirteen-slot research format that
references completed candles and EMA evidence. It preserves the entire GA/RNG
state, source epoch/clocks, current holdings and immutable original command
history. Quote-only updates reuse the blocks; completed candles replace both
stable blocks. Forty-three focused tests pass, including Stop with eight held
positions: existing Stop retains those positions and withholds interrupted
scores. It does not claim liquidation or permit restart.

The actual local PostgreSQL quote-heavy toy layout (64 fresh frames/129 commands)
uses5,070,848 bytes for full journals,2,326,528 for the eleven-slot compact layout,
and1,499,136 for the thirteen-slot layout, including component/pin indexes and
TOAST. The dense three-window layout uses2,236,416/1,261,568/1,130,496 bytes.
Sparse/dense32-window traces each preserve515 candidates/256 assessments, with
maximum complete requests135,705/150,040 bytes. These are fixture measurements,
not a production storage bill or throughput benchmark. Conditional rate arithmetic still produces substantial journal
growth; there is no configured128MiB limit or selected0.1/0.2/1Hz rate.
[Journal requirements and deeper research](services/vonneumann/JOURNAL-RETENTION-DESIGN.md),
[capacity artifact](services/vonneumann/research/partitioned-checkpoint-capacity.json).

The immediate next priority remains03's independent locked SQL/native contract:
canonical numeric/hash validation, complete economic/history/lineage admission,
original-ID replay/readback, all dependency pins, final source/lease checks and
native Stop/resource reserves. Then04 proves explicit exact restoration;05
proves safe retention and closed hosted multi-window operation. Production
assessment persistence/readers remain part of that work. The worker stays closed.
No Supabase migration, Railway deployment/variables or live execution occurs in
this research slice. Vercel release verification requires the dedicated Dashboard
profile to be signed in; no shared profile is used.

**Provider/component boundary and deeper research — 2026-10-08:**
PAPER-COMPACT-02B2 completes the offline bounded GA format/model milestone02.
Original provider document identities and source clocks/epochs survive finalized
assessment and early-terminal freeze. Eleven scoped typed components resolve
the exact owned state; canonical tagged numbers preserve bigint/unsigned64 and
binary64 values through JavaScript. Sparse/dense32-window traces each pass515
commands/256 finalized assessments, keeping eight accounts and all open holdings.
Maximum complete compact request sizes are145,567/159,934 bytes below the proposed
ordinary192KiB ceiling; the final revision and an extra64KiB envelope margin are
reserved for Stop. These research budgets need native SQL/transport enforcement.

Actual local PostgreSQL17 storage, including component/dependency indexes and
TOAST, falls from2,236,416 to1,261,568 bytes in the three-window dense toy layout.
This43.59% reduction is not a hosted cost estimate or native admission proof.
One-window quote-only means conditionally imply4.29GB/day logical journals at
two accepted commands/second; that rate is not observed/proven. Stable source/
EMA partition and dependency-safe journal retention need review before03's
contract is finalized. Bounded active state alone does not bound history growth.
Fresh cost/drawdown fixtures reproduce a positive-ROI probe scoring below cash;
the provisional objective remains unchanged. Keep the two EMA genes and full
optimizer/RNG evidence until restoration/next-command equivalence is proven.
[Detailed research, source citations and remaining experiments](services/vonneumann/GA-DEEP-RESEARCH.md).

**Next ordered work:**03's reviewed locked SQL/native contract with independent
economics/history/lineage, original-ID replay and complete dependency pins;
04's explicit exact restoration;05's retention and closed hosted multi-window
acceptance. Production assessment persistence/readers and statistical validation
stay open. The Railway worker remains closed and production v5 limits unchanged.
This release changes research code/docs only; it performs no Supabase migration
or worker configuration/activation. No user hosting setup is needed for03's
offline implementation. Live funding/signing/swaps remain outside authorization.

**Fresh GA scoring/model boundary — 2026-10-08:** PAPER-COMPACT-02B1 implements
a separately versioned offline eight-member GA model and complete per-candidate
history boundary. Final assessments record cash, drawdown, final closed count,
policy/execution and source/common-window identities after liquidation and before
selection/retirement. Early-terminal evidence freezes to deadline; interruptions
withhold all scores. Sparse/dense traces complete32 windows/755 candidates each
and256 finalized assessments each, retaining all current holdings and exact cash.
The mandatory simulation ledger retains historical identities outside active
state, reexecutes original preparation and independently replays cash/holdings;
it is not durable SQL admission or bounded retained storage. Counter overflow
and complete-payload failures preserve a reserved Stop. The next task is02B2's
component/provider binding and native source/counter specification, followed by
03's transactional native/database contract,04's exact restoration and05's
retention/hosted acceptance. Production still uses unchanged v5 limits and the
worker remains closed. No database writes, Railway change or live transaction.
[Fresh model and remaining gates](services/vonneumann/GA-ACTIVE-MODEL.md).

**Active-checkpoint format foundation — 2026-10-08:** PAPER-COMPACT-02A captures
admitted GA evidence into a bounded eight-member/eight-open-position projection
and eleven flat immutable components. Sparse/dense traces retain exact current
economics, early-terminal membership, source, risk, genes and optimizer evidence;
both stop at the unchanged v5 generation3 limit. Final resolved active sizes are
54,106/54,112 bytes, compared with110,027 full source after-state bytes in the
dense case.46 of51 captures in each trace change no component; availability must
still be proven by complete readback and future native retention checks. These
are format measurements, not full-command/storage/hosting savings. Historical
rows/ID scans and all production limits remain in v5. PAPER-COMPACT-02 stays open
for02B's new model, atomic finalized provenance and many-window acceptance, then
03's durable SQL/native contract,04's exact restoration and05's pinned retention/
hosted proof. No database or Railway runtime change or activation is part of
this foundation. [Format and acceptance](services/vonneumann/ACTIVE-CHECKPOINT-FORMAT.md).

**Compact checkpoint research — 2026-10-08:** PAPER-COMPACT-01 implements an
offline reference codec and actual PostgreSQL17 lock/replay/rollback experiment.
The dedicated Vercel Dashboard profile login is restored and exact project
targets are reverified. PR84 retains the final source/deployment release evidence.
Eight deterministic synthetic sparse/dense traces reduce logical request bytes
by47.54–48.22%; they do not measure storage, throughput or hosting savings.
Dense GA still retains32 accounts/48 positions/80 IDs at generation3 and PSO/CMA
retain their inner capacity rejection. The wrapper keeps both journals and is
not a deployable migration. Wire and expanded validation limits remain256KiB.
The next ordered stages are bounded GA active/component state with finalized
assessment provenance, canonical SQL/native admission, explicit exact restoration,
then pinned retention and hosted multi-window acceptance. No production database,
grants, Railway runtime/capabilities or live execution changes are made by this
research. The worker remains closed; continuous/live gates remain open.
[Design, measurements and acceptance](services/vonneumann/COMPACT-CHECKPOINT-DESIGN.md).

**Operator/assessment view released — 2026-10-08:** PR81 is merged as
`2ca66b035e7a790956c514ebd497e4082e66be76`. Exact production
`dpl_9AtV28Zd9hiCD81QM2atjZbCtKcv` is READY with four read-only smokes.
The actual signed-in owner loads complete revision514 with all16 gene/balance
rows, ancestry, both common windows and recorded ROI/fitness; closed controls,
retained children, zero-cost settings and aborted withholding are correct.
The Dashboard now makes
configured worker and selected history identities explicit, preserves deliberate
browsing and original control IDs, distinguishes explicit configuration closure
from an unverified worker, and labels retained children without implying they
are trading. Candidate genes, generation, observed risk and ancestry accompany
the exact balances; completed/aborted common windows show times, recorded ROI,
fitness, selection policy and exact scenario cost settings. Forty focused tests
and the read-only actual revision514 adapters pass (16 accounts/two windows).
The acceptance also identifies the last observed founder closed-trade count0
versus its completed evaluation count1 after liquidation; the follow-up labels
that measurement basis directly. [UI acceptance](supabase/audits/2026-10-08-paper-assessment-ui-acceptance.json).
There is
no worker activation or database change in this slice. Per-window formula
metadata and independent final-score drawdown were not recorded in the older
projection; missing provenance stays explicit and has its own forward-format
todo. The next implementation priority is compact/versioned active state,
checkpoints and retention with longer-duration/restart proof, followed by cost,
objective, holdout and operating acceptance. Continuous/live gates stay open.

**Actual owner hour completed — 2026-10-08:** The original PR78-source pilot
completes its common hour at revision 514 with 504 accepted prices, one full GA
replacement, eight retired founders, eight equally funded children, two closed
paper trades, no open positions, and 32 contiguous acknowledged events. Exact
cash conservation passes: total paper cash is 1000.146507473480244672414802117408 USD.
The two trading founders gain 0.073253736740122336207401058704 USD each but rank
below the six no-trade founders because their drawdown penalty makes fitness
negative. This is zero-cost mechanical acceptance, not evidence of profitable
optimization. Ordinary closed Railway deployment
`cf05895d-adc5-427f-873e-82ad6606e5a1` is SUCCESS; 16 temporary settings are
removed, the original variable map matches, and the original finite credentials
are revoked/NOLOGIN. The release catalog still matches OPEN epoch 1. The actual
owner browser exposed the 12-versus-18-place quantity-reader defect; PR79 contains
its tested repair. Exact PR79 production
`dpl_6zoCwe4MhVVFL6Tz37XWj7pXbCLt` is READY with four smokes; the actual
owner browser now passes complete revision 514 trades/evaluations/history and a
repeat read with unchanged 32 events. The finite pilot subgate is accepted;
HOST-07's remaining operating/recovery gates, continuous operation and every
live-trading gate remain open.
[Owner-hour evidence](supabase/audits/2026-10-08-owner-hour-first-replacement.json).
[Detailed probe/evolution rules](PAPER-EVOLUTION.md).

**PR78 release — 2026-10-08:** The paper2s connection ceiling is merged as
`ed94f048643f000e355fd950fd1677f5749054da`. Exact Dashboard Vercel production
`dpl_6ZowELTEt7ARUdmCpSsDR5EhpoyL` is READY; four unauthenticated/authenticated
smokes pass.73 focused cases pass on each loop and15 real offline native cases
pass. Previous owner scope is terminal110, closed and revoked. The matching
uvloop assessment of this exact final source now passes30 prices at revision34,
including original lost-reply reconciliation, relay, reserved Stop, complete
owner reads and isolation. Ordinary closed Railway deployment
`0d2f868e-7444-44e1-b620-e8888c4c35dd` is SUCCESS;17 temporary settings are
removed, the exact original variable map is restored, and the finite pair is
revoked/NOLOGIN. The separate owner hour and first replacement remain next;
continuous/live acceptance remains open.
[Final-source assessment](supabase/audits/2026-10-08-connect-headroom-controller-assessment.json).

**Latest owner pilot — 2026-10-08:** Final PR77 source starts through the actual
owner dashboard, commits105 accepted prices/revision109, and delivers nine events.
A one-second native connection phase timeout leaves the original protection
pending. No SQLSTATE/statement timeout or source-order discard is reported.
One original settlement does not resume expired evidence; one Stop is latched.
Exact-target, expired-revision/hash-bound native interruption reads back once at
revision110/fence2 with unchanged checkpoint, cash, accounts and positions, no
new candidate event/ACK and no provider/wallet operation. The owner browser shows
terminal history with disabled controls and unavailable current equity. Ordinary
closed deployment`c7d8a768-1c4e-41a0-9f8c-59901656a635` is SUCCESS;16 temporary
values are removed, the original variable map matches, and both finite credentials
are revoked/NOLOGIN. [Original connect-timeout evidence](supabase/audits/2026-10-08-owner-pilot-connect-timeout.json).

The paper-only connection repair allows2s for the single DNS/TCP/TLS/SCRAM attempt
inside the unchanged5s whole RPC,3s statement,0.5s COMMIT and1s cleanup budgets.
The selected6s renewal reserve and generic defaults remain unchanged. A1.2s
connection-delay regression fails before repair.73 focused tests pass under each
event loop;15 real offline PostgreSQL/TLS/SCRAM cases pass, proving the old bound
submits no command and the new bound commits the original once. No retry, pool,
endpoint, lease, expiry, freshness, schema/grant or other-project change. Release
and final-source hosted assessment precede any new finite owner hour. HOST-07,
first replacement, continuous paper and every live-trading gate remain open.

Reviewed 2026-10-08 against the current implementation and [TODO.md](TODO.md).
This distinguishes tested components, deployed application behavior, and the
integration work still required. Completing engine tests is not a hosted bot
release or evidence of a profitable strategy.

**PR77 release — 2026-10-08:** The paper6s renewal reserve is merged as
`062096ad803894f51b308e99a33982d7d45ba137`. Exact Vercel production
`dpl_1rLU71cobwKF4fZqyKCqThjqSdJc` is READY with four smokes.54 focused
runner/service/canary cases pass on each event loop. The finite thirty-price
assessment of this exact final source passes, including original lost-reply
reconciliation, relay, Stop, full owner reads and isolation. Ordinary closed
restoration `f28baa4b-72a3-4922-ad42-2327ca80f435` is SUCCESS;17 temporary
values are removed and the pair is revoked/NOLOGIN. The real-owner hour remains
next. [Final-source assessment](supabase/audits/2026-10-08-renewal-budget-controller-assessment.json). The preceding
PR76 assessment is passed, closed and revoked. No lease, expiry, freshness,
schema/grant or other project changes.

**PR76 release — 2026-10-08:** The bounded source-order and terminal-refusal
repair is merged as `d4bc3210caeb6987acf85b7851a7bc119e78abdb`. Exact production
`dpl_9h1RNH59MH8YA7DZjHn6xY7WTfFJ` is READY with four smokes. Its99-file
Railway export matches all Git blobs/modes (1,240,553 bytes; manifest
`5db1e66a66bec95c5edec1a07fa393a35f442b323531a997fc2ff0433b91540e`).
The new thirty-price uvloop assessment passes at revision34, including original
lost-reply reconciliation, relay, Stop and complete owned reads/isolation. Ordinary
closed restoration `afc4ab60-d56d-441a-9e1c-a0e616bf0f7e` is SUCCESS;17 values
are removed and its original pair is revoked/NOLOGIN.
[Source-order assessment](supabase/audits/2026-10-08-source-order-controller-assessment.json).

The selected paper SQL operation+cleanup budget is6s, while the runner's generic
reserve remains4s for its original3s+1s transport. The paper service now explicitly
selects6s; this reduces admission near expiry without widening the120s lease,
provider freshness or credential lifetime.54 focused runner/service/canary cases
pass under uvloop, including a5s lease-tail refusal. 54 cases also pass on default asyncio. The assessment/closed revocation are
complete. Release the reserve alignment, then assess its final source before the
actual owner hour.

**Latest checkpoint — 2026-10-08, after PR75:** The paper SQL repair is merged
as `56b382e30a18bcecb25af31550487192b75a9aaa`; exact Vercel production
`dpl_6MiBEMk7BHZcVAj2HhmRwLcHXDwB` is READY with four smokes. The new
matching uvloop assessment passes thirty prices, original lost-reply readback,
relay, reserved stop and complete owner reads/isolation at revision34. Native
commit latency for33 samples is0.535/0.569/0.777s min/median/max. Source age
at receipt for30 prices is1.631/5.460/9.459s. These finite samples do not prove
hour/tail acceptance. Its ordinary closed restoration and pair revocation pass.
[SQL-headroom assessment](supabase/audits/2026-10-08-sql-headroom-controller-assessment.json).

The separate actual-owner hour attempt reaches109 accepted prices/revision113,
then refuses `source_slot_regressed` before quote admission. There is no native
SQL failure evidence in this attempt. Incoming/prior rejected slot values and
provider cause were not retained; do not infer cache routing, a reorganization
or regression magnitude. One original browser Stop drains without a terminal
stop commit. The original native interruption applies once at revision114/fence2;
checkpoint, accounts, reserve, positions and nine acknowledged candidate events
remain unchanged. Ordinary closed Railway deployment
`5b15ae73-59c2-4935-954c-2f9d2365de86` is SUCCESS,16 temporary values are
removed, original variables restored and the pair revoked/NOLOGIN. Actual owner
history shows failed/reconciliation required, unavailable current equity and
disabled controls. [Source refusal and recovery](supabase/audits/2026-10-08-owner-pilot-source-refusal.json).

The next repair explicitly enables bounded source-order discard only in the paper
service/assessment: two discarded regressions per episode, eight per run and a15s
monotonic episode deadline. Each discarded response ends that attempt; only the
normal next paced tick may request again. Accepted watermarks/age anchors,30s
source age,5s receipt/acquisition, lease and credential expiry remain. Only a
recognized pre-admission feed refusal can retain the existing reserved Stop;
ordinary admission stays closed, and clock/evidence/SQL/uncertain-work failures
retain hard closure. No command resubmission, old-run resume or schema change.
Local focused/native acceptance passes; reviewed release precedes another assessment
and actual owner hour. HOST-07, first replacement and continuous/live gates remain open.

**Earlier checkpoint before PR75 — 2026-10-08:** PR74 is merged as
`87d8d3c07f2cdfc61968510a37831dd0c7cda080`. Exact Vercel production
`dpl_AXnRKgZss6UYaYUQbQm9nCfbexzd` is READY with four smokes. The same-loop
uvloop assessment now passes thirty prices, original lost-reply reconciliation,
relay and reserved stop at revision34. Complete owner reads and anonymous/
other-owner denials pass; its ordinary closed restoration and pair revocation
are verified. [Matching-loop evidence](supabase/audits/2026-10-08-matching-loop-controller-assessment.json).

The real owner's fresh hour attempt reaches90 accepted prices and revision94,
then an original economic `commit_command` is cancelled. The exact project's
Postgres log identifies SQLSTATE57014 / statement_timeout for that original
native principal at17:24:28.556UTC. This establishes a database statement-limit
failure; the receipt timer repair held. One original settlement retains pending
identity; expired provider evidence prevents later installation. The original
native interruption applies once at revision95/fence2 with unchanged checkpoint,
accounts, reserve and positions. Nine original candidate events remain ACKed;
no candidate event or ACK is invented. Ordinary closed deployment
`19a11184-e299-4265-abac-0409b5a34902` is SUCCESS;16 temporary values are
removed, exact original variables are restored, and the pair is revoked/NOLOGIN.
The owner's browser displays terminal revision95 and disabled controls.
[SQL failure and recovery evidence](supabase/audits/2026-10-08-owner-pilot-sql-timeout.json).

Paper-only SQL headroom is prepared: statement/lock3s, whole operation5s,
connect1s, COMMIT0.5s and cleanup1s. General transport defaults stay unchanged.
First native failures retain allowlisted phase/category/SQLSTATE/code without
private driver text and survive readback/cleanup.150 focused tests pass under
uvloop;11 actual offline Linux TLS/SCRAM tests prove the former1.5s limit
refuses a2s lock wait, the new profile commits the original once, and over-budget
waits roll back with original-ID retention. No freshness/lease/expiry guard,
transaction retry, automatic resume or schema/grant change. Release and another
matching-loop assessment precede the real hour/first-replacement acceptance.
HOST-07 and continuous/live gates remain open.

Earlier hosted checkpoint before PR74: PR72 is merged as
`15339871732b144ddfd2b1499ff7bd687de61703`; exact production and four smokes
pass. Dedicated Vercel authentication is restored. The original failed two-price
owner run is reconciled at revision6/fence2 after actual managed rollback and one
original submission. Checkpoints, reserve, accounts, positions and candidate
events/relay progress are unchanged. The actual owner browser shows failed,
reconciliation required, unavailable current reference equity and closed controls.

The new fixed-diagnostic thirty-price assessment passes at revision34, including
original lost-reply reconciliation, relay and reserved stop. Complete owner
reads, anonymous/other-owner denial and closed Auth/CORS controls pass. The
98-file worker export matches immutable Git blobs/modes; one US West replica
retains0.25CPU/500MB limits. Ordinary closed restoration
`eb25dc63-ac90-4f47-ba40-fc04a1acf6fb` is SUCCESS,17 temporary values are removed
and its original native pair is revoked/NOLOGIN. These finite successes do not
establish the real owner's hour, first replacement or statistical tail behavior.
The separate intended-owner attempt reproduces the two-price failure. The new
labels locate it at local capture admission; no provider cause is established.
Original native interruption passes before write expiry at revision6/fence2 with
unchanged economics/checkpoint and no new candidate event or ACK. Closed deployment
`49f95073-a427-4bad-a41a-681737382354` is SUCCESS,16 temporary values are removed,
and its pair is revoked. PR73 is merged as `f942c7441fba80f10cd0a63738972af7c91c831a`; exact
Vercel production `dpl_928v7jwevnRFu3jXxAkYUDoaFnza` is READY with four
smokes. The actual owner diagnostic starts once and identifies
`receipt_clock_not_advanced` before the first accepted price. Original native
interruption completes at revision3/fence2 without changing checkpoint, reserve,
accounts, positions or candidate delivery. Ordinary closed deployment
`e4716561-0299-4820-8fd5-c2a01e82a02c` is SUCCESS;16 additions are removed
and its pair is revoked/NOLOGIN. The terminal owner browser shows revision3
and disabled controls. [Timer diagnosis and cleanup](supabase/audits/2026-10-08-receipt-timer-diagnosis.json).

The ordinary Uvicorn runtime selects uvloop0.22.1; the earlier assessment used
`asyncio.run` and default asyncio. A local100-sleep probe observes two slightly
early uvloop wakeups and zero default-loop early wakeups. The deterministic
controller regression fails before repair. The repair waits for the actual UTC
boundary of the same receipt, within the original deadline and eight-wakeup
limit, preserving shutdown/source/lease/expiry guards. Both worker entrypoints
explicitly use uvloop. Final130 focused tests pass on each loop and six actual
PostgreSQL controller cases pass. Release and matching-loop hosted assessment
remain next, then the actual hour/first replacement/stop/history acceptance.
HOST-07 and continuous/live gates remain open. No wallet operation is authorized.

[Managed terminal evidence](supabase/audits/2026-10-08-expired-native-run-maintenance.json),
[diagnostic assessment](supabase/audits/2026-10-08-diagnostic-controller-assessment.json),
[new owner attempt](supabase/audits/2026-10-08-owner-pilot-local-admission-failure.json),
[ordered work](TODO.md), [activation/rollback](PAPER-MVP-ACTIVATION.md).

## Selected v5 bounded-pilot acceptance — historical release scope

| Area | Status and practical meaning |
|---|---|
| Core evolutionary engine | Phase 2's 12 entries are complete. Funding, indicator/time handling, population continuity, fitness, risk controls and optimizer constraints have regression coverage. |
| Small strategy | `ema_baseline_v1` evolves two parameters: fast and slow EMA periods. Asset, timeframe and other controls stay fixed; RSI/volume signal filters are disabled. All candidates share 61 completed warmup bars. |
| Research evaluator | Synthetic replay, a twenty-pair exhaustive grid, cash/passive/fixed-EMA/random controls, and an equal-budget reference GA are implemented. Training-only selection and fresh chronological holdout accounts are tested. Representative historical research and calibrated fills remain open. |
| Exact paper controller | PR78-source actual-owner hour completes at revision514:504 accepted prices, one replacement, two closed trades and32 acknowledged events. Eight founders retire and eight children receive100USD each; exact conservation and ancestry pass. Matching thirty-price uvloop assessment and isolation pass. Continuous/restart/capacity acceptance remains open. |
| Database / transports | Fifteen migrations install98 functions/26 tables; full body/catalog/grant verification passes. SSL, Railway IPv6/project-CA/hostname TLS/SCRAM/channel binding and finite owner/run/capability checks pass. Curated vn_read provides owner-only nonempty history; anonymous/private/other-owner access is denied. Release admission is OPEN at epoch1, with ordinary closed runtime restored after each assessment; a separate finite pilot scope is issued only after quiescent checks. All11,149 user-rejected old rows are deleted; Auth is retained. The original expired cash-only run is now terminal/reconciliation-required with unchanged economic/checkpoint state. No old competing writer is selected. |
| Dashboard | Next.js16.3.8 and selected paper-v5 interface are deployed. Actual trades reveal that the reader rejects valid16-place quantities under its former12-place bound. PR79 accepts the ledger’s18-place strings with a failing-before/full-snapshot regression;16 focused tests, TypeScript and lint pass. Exact PR79 production/four smokes and actual-owner complete revision514 history, trades, both evaluation windows and repeat event read pass. |
| Worker / live execution | The original hour is stopped. Exact Railway Dashboard service is ordinary closed/SUCCESS,16 temporary settings removed, original variables matched and finite pair revoked/NOLOGIN. No automatic restart is permitted. Live signing/funding/swaps remain unavailable and unauthorized. |

The original one-hour pilot and first replacement are accepted at revision514,
including complete repaired owner history and ordinary closed cleanup. Earlier
failed runs remain terminal with their economic evidence preserved; no original
authority was extended. The exact selected-project installer/issuer rollback,
closed migration, native sessions/revocation, owner Auth/CORS,61-bar warmup and
paced controller evidence belong to that finite v5 scope. They do not establish
portable version2 admission, interruption with retained positions, unattended
restoration, statistical timing tails or economic performance. The $20/month
pilot ceiling remains a design constraint, not authority for account-wide changes.
[Current assessment evidence](supabase/audits/2026-10-08-connect-headroom-controller-assessment.json),
[setup](RAILWAY-SETUP.md), [native transport](services/vonneumann/NATIVE-SQL-TRANSPORT.md),
[closed cutover](SUPABASE-CUTOVER.md), [hosted preflight](services/vonneumann/HOSTED-NATIVE-PREFLIGHT.md).

## Historical first hosted paper MVP plan — finite hour accepted

The accepted first pilot is a **supervised bounded pilot**, with eight candidates,
one SOL/USD reference market, two EMA genes, one evaluation window and at most
one replacement. It has no restart/resume capability. Current conservative caps
are 3,601 accepted quotes, 3,600 quote seconds and 4,000 total commands; the
terminal stop has reserved capacity. These caps do not establish a one-second
production cadence. A stop retains positions and reports them; it does not
invent liquidation proceeds.

| Order at that stage | Original gate | Evidence / remaining scope |
|---|---|---|
| Complete prerequisite | Fixed diagnostics and original expired-run reconciliation | PAPER-FAILURE-EVIDENCE1/PAPER-EXPIRED-MAINT1: dedicated sign-in, exact-target/source/production, actual original-input rollback and once-only interruption pass. Unchanged economics/checkpoint and candidate delivery hashes and actual terminal owner browser history pass; no event or ACK is invented. |
| Complete prerequisite | Release and assess observed controller/transport repairs | PR74–78 are merged and exact production is verified. The final-source thirty-price uvloop assessment passes, including original lost-reply settlement, relay, reserved Stop, owned reads and isolation. Closed restoration and credential revocation pass. The separate actual-owner hour and repaired production browser acceptance now pass; broader operating/recovery/continuous gates remain open. |
| 3 | Complete workload/security/interrupt evidence for the bounded profile | DATA-01E, D2D2A, HOST-02…06/A3: retain finite source/quota/DB/relay/resource measurements, owner isolation and original-ID settlement. Complete unresolved fault/overlap/outage exposure checks. Continuous quota/tail/restart readiness remains separate. |
| 4 | Verify complete operator and ownership flow at the final window | Complete revision514 balance/trade/evaluation history and repeat32-event read pass after PR79's precision repair. Broader two-user/multi-window/retained-position fault acceptance remains separate. Costs remain uncalibrated and restart requires reconciliation. |
| 5 | Accept the supervised one-hour pilot, then close/review | The finite HOST-07 subgate is accepted: eight candidates, two EMA genes, one SOL/USD window, one replacement, real feeds and simulated zero-cost economics. Original variables were restored and the finite pair revoked. Operating/recovery/continuous gates remain open; no profitability or live-trading claim follows. |

For an **unattended continuously evolving paper MVP**, add compact/versioned
multi-window checkpoint commands (DB-03A2C2D2D3), supported larger profiles and
journal retention, then long-duration/load and restart acceptance. Current dense
PSO/CMA repeated-window states exceed the existing command budget in demonstrated
cases. A single-window pilot must not be presented as unlimited evolution.
Automatic checkpoint restoration also needs complete source/clock/RNG/account
rebinding and independent restart proof; it is not accomplished by storing one
balance or restarting a process.

## Real trading MVP: additional work after paper acceptance

Real trading is a separate implementation and authorization phase, not an
additional environment variable. Start with one allowlisted asset pair and a
small, explicitly promoted fixed champion. Keep evolving candidate accounts in
paper mode until a separate promotion policy is validated.

| Order | Additional gate | Implementation and evidence |
|---|---|---|
| 1 | LIVE-01: empirical strategy and promotion policy | Representative retained data with source/availability evidence, realistic costs and slippage, controls, prespecified multiple seeds and untouched holdouts. Define small exposure and promotion/rejection rules. Do not select a live champion from synthetic fitness or repeated holdout tuning. |
| 2 | LIVE-02: custody and independent risk admission | Dedicated narrowly funded wallet, reviewed signer/key management, exact owner/asset allowlist, per-order/total/daily-loss limits, kill switch and operator controls. Define what halting entries means for existing positions and protective exits during outages. Separate later explicit funding/signing/activation authorization is required. |
| 3 | LIVE-03: token and transaction validation | Integer atomic quantities, independently verified mint decimals and token programs, native SOL/WSOL handling, USDC versus USD accounting, transfer-fee/extensions/authority risks, route/slippage bounds, transaction programs/accounts/recipient/spend validation and fee/tip/rent budgets before signing. |
| 4 | LIVE-04: execution with durable uncertainty handling | Implement a durable intent/signature state machine across prepare, sign, submit, unknown, confirmed/finalized, failed and expired states. Reconcile the same original transaction after timeout or restart before deciding whether any new order is permissible. A fresh quote/order is not proof that a prior transaction failed. |
| 5 | LIVE-05: actual fills and wallet reconciliation | Reconcile transaction and balance evidence, fees/priority fees/tips/rent/refunds, token flows, realized/unrealized P&L and startup holdings. Reject unknown or mismatched balances. Paper USD reference balances and declared percentage costs cannot serve as the real wallet ledger. |
| 6 | LIVE-06: fault drills and a separately approved canary | Mock signing/execution contracts, outages, expiry/finality, duplicate/replayed responses, restarts and old/new workers; shadow mode with no signing; independent security review; then an explicitly authorized minimal-capital canary with confirmed records and rollback/entry-halt criteria. Expand only after evidence supports it. |
| 7 | LIVE-07: measure execution infrastructure before expanding | Benchmark data arrival, decision, quote, submission, landing and confirmed fill tails/costs. Compare current Helius/RPC plus managed Jupiter routing with self-managed build/Sender/Jito/streaming only for a measured bottleneck. The current candle strategy has not established an HFT requirement. |

Current official Jupiter guidance recommends its managed Swap V2
[`/order` + signing + `/execute`](https://developers.jup.ag/docs/swap/order-and-execute)
path. This is the proposed first execution integration; it still requires our
own transaction validation, durable reconciliation and actual wallet accounting.
Without `taker`, `/order` supplies a quote, not a transaction. Jupiter's
`totalInputAmount`/`totalOutputAmount` represent wallet flows and must not be
confused with route-result amounts.
[Solana confirmation guidance](https://solana.com/developers/cookbook/transactions/confirmation)
reinforces the need to distinguish submission, confirmation and expiration.
No live transaction has been performed in this work.

## Research to pull forward before dependent implementation

- **Database/auth:** custom worker role versus broad service-role key, role
  inheritance, hosted gateway JWT/schema-cache/transaction settings, exact
  privilege retirement, independent commit evidence and rollback compatibility.
- **Data/timing:** Jupiter block-reference/fork/same-block semantics; Birdeye
  publication/revision/outlier and historical availability semantics; USD/USDC
  parity; clock rebinding after interruption; actual source-age and lease tails.
- **Capacity/recovery:** compact checkpoint expansion correctness, retention and
  pagination, worst-case dense optimizer payload/memory/latency, long-run event
  delivery, restore versus safely interrupted operation.
- **Strategy/fills:** representative history, multiple-test bias, equal unique
  and logical search budgets, cost-sensitive objectives, liquidity/size/slippage,
  out-of-sample performance and adverse execution conditions.
- **Operations/execution:** shared provider entitlements and monthly cost,
  host/region measurements, signer threat model, token extensions, transaction
  expiry/finality/reconciliation, independent review and canary metrics.

Jupiter [quotas are organization-wide](https://developers.jup.ag/docs/portal/rate-limits);
separate API keys do not create separate account capacity. Coordinate budgets
with other applications without changing their keys or configuration.

More genes, extra assets, additional optimizers, a replacement optimization
library, broader Nestegg work and cosmetic dashboard work are outside the
critical path for this narrow paper MVP. Keep the two-gene baseline until the
whole system and empirical comparisons justify adding complexity.

## DB-03A2D3A checkpoint — 2026-10-05

Atomic projection/terminal/evaluation history, owner-scoped bounded pages, durable
sequenced relay/ACK/replay and retained-holdings archive now have an isolated SQL
and actual v5/local PostgREST rehearsal. Exact display/collection/relay adapters
remain inert. The unused bulk-delete browser helper is removed. [Contract](services/vonneumann/READ-PROJECTION-CONTRACT.md).
This completes D3A, not the D3 parent or a hosted paper MVP. Next are D3B reviewed
production DDL/legacy privilege and classification cutover, D3C one service
writer/read/operator flow, and DB-03A3 application acceptance. Timing, packaging,
credentials, safe interruption, preview isolation and hosted pilot gates retain
the order above. Real trading still requires LIVE-01 through LIVE-07 separately.

## DB-03A2D3B1 checkpoint — 2026-10-05

The isolated legacy write-retirement/classification slice passes 25 PostgreSQL
cases, including exact table/column/maintenance denial, two-owner history,
inherited/SET ROLE paths, preserved defaults/unrelated objects and old-worker
overlap. Actual v5 bootstrap/projections work without writing retired legacy
tables. [Contract](services/vonneumann/LEGACY-WRITE-RETIREMENT.md). Hosted
`postgres` lacks grant options on the fixture's auth dependencies, so the next
critical step is **D3B2**, a v5-only production DDL/object/credential package with
actual installer acceptance and durable legacy drain/reconciliation/archive
evidence. B1 does not complete D3B or apply a migration. D3C service/browser
selection and DB-03A3 full cutover follow; the paper worker remains unhosted.
Dedicated Dashboard login and all exact targets were reverified on 2026-10-06.
B1 release requires exact-source/merge READY deployments and read-only smokes;
immutable release evidence belongs in its PR. Real trading gates are unchanged.

## DB-03A2D3B2A checkpoint — 2026-10-06

The installer/Auth dependency now has an executable hosted-like proof: an actual
NOSUPERUSER postgres login installs the laboratory through a narrow Auth identity
bridge and existing REFERENCES privilege, without changing managed Auth grants.
All four v5 bootstraps and owner-scoped eight-probe reads pass; denial, preservation,
late rollback and FK lock timeout are included in 17 PostgreSQL cases.
[Scope, evidence and credential research](services/vonneumann/INSTALLER-BOUNDARY.md).

This closes B2A only. Canonical v5-only production DDL/manifest, separate economic/
relay credentials, durable legacy reconciliation/archive evidence and additive
rollback remain B2 work. D3C service/browser selection and A3 hosted full-cutover
acceptance still follow. The paper worker remains unhosted. PR45 is the verified
preceding source release; immutable B2A deployment evidence belongs in its PR.


## DB-03A2D3B2B checkpoint — 2026-10-06

The canonical fresh v5 component is extracted and rehearsed under the actual
limited installer: v5-only public admission, 72-function dependency/hash/signature/
capability manifest, 18 fresh economic/projection tables and separate inert
economic/relay SQL permissions. Five offline checks and 31 real PostgreSQL cases
cover all four solver seed/protect/decide paths, controller recovery, owner reads,
relay/archive, exact authority and atomic rollback/locks.
[Contract and limits](services/vonneumann/CANONICAL-V5-PACKAGE.md).

Next is actual separate credential/gateway/owner/run authorization and transport,
then durable legacy reconciliation/archive evidence and complete forward-package
composition/rollback. B2/D3 stay open. D3C selects one service authority and wires
browser history/control/archive/replay; A3 proves/applies the complete hosted
cutover. Production timing, safe interruption, preview isolation and hosting still
gate paper MVP launch. The worker remains unhosted; live trading gates are unchanged.


## DB-03A2D3B2C1 checkpoint — 2026-10-06

Separate native economic/relay logins now have an offline authentication and
owner/run authorization proof. Five ordinary artifact checks and twenty real
TLS/SCRAM database cases cover identity/scope, credential lifecycle, revocation,
rollback and actual v5 bootstrap/relay/projections. The hash-pinned canonical v5
component remains unchanged. [Research, contract and limits](services/vonneumann/NATIVE-SESSION-AUTH.md).

This closes C1 only. B2C2 must add the bounded actual async SQL transport with
project/CA pins, transaction/commit ownership, cancellation/lost replies and
original-ID reconciliation. Hosted TLS/native authentication and credentials
remain unconfigured. Durable legacy evidence, complete forward-package and
post-acknowledgment rollback, D3C/A3, real timing/quotas, safe interruption, preview
isolation and hosting still precede the bounded paper pilot. Continuous evolution
still needs compact checkpoints and long-duration acceptance; live trading gates
remain unchanged. No user setup is required for the next offline transport work.
