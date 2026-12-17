# Next slice: closed-host protocol18 acceptance

Prepared December16,2026, from public maintained source only. **The local fresh-probe full-profile verdict is FAILED.** The unchanged900s
deadline was observed at975.105s before any economic replay; max loop delay was
155.995s. [The final negative receipt](../../../../supabase/audits/2026-12-16-paper-worker-recovery-fresh-probe.json)
keeps local resource acceptance closed. Repair responsiveness and pass a new
reviewed measurement before activating the hosted succession stages.
This note opens no private input, issues no credentials, deploys nothing and
authorizes no Start. The two earlier full failures and every later diagnostic
remain separate evidence.

## Decision and smallest implementation

If complete stopped-prefix resource acceptance passes, prefer an explicitly
finite protocol18 session before checkpoint adoption. The next small code slice
is a **new opt-in protocol18 closed-host acceptance entrypoint**, initially
limited to authenticated transport metadata. Existing canaries exercise another
native contract or paper-v5. They cannot supply current v18 acceptance merely by
changing a run ID.

Proposed first PR: `tools/paper_v18_acceptance.py`, a small shared connection-options
helper in the maintained journal if necessary to avoid copying TLS policy,
public synthetic tests, and explicit image/export/runtime-fingerprint inclusion.
Do not activate it from ordinary startup, install a new native migration, add a
checkpoint key, change service resources, or implement an issuer/collection loop.
Its first executable phase has **zero v18 RPC dispatches**. Prepare the separate
finite-authority/head0 phase as a later reviewed action, not a fall-through.

The finite operating contract must first state maximum wall duration and
retention/recovery envelope; at least915 qualifying warmup minutes plus a full
60-minute evaluation are needed for the first replacement. Gaps can extend
wall time or prevent qualification. Preserve the102,232,064-byte collection
cutoff,128MiB/900s/4096-page/1024-entry recovery bounds, native1GiB logical cap and
3MiB terminal reserve. Seven-day credentials are not a seven-day operating or
storage guarantee. Promise safe Stop with held paper records retained and
explicit succession; do not promise two complete generations or uninterrupted
same-cohort recovery from one observed run.

Resolve TODO's PAPER-04B “after1–3” by recording the finite operating choice and
its bounded growth/retention budget, not by marking every continuous-checkpoint
box complete. `CONTINUATION-GATES.md` explicitly permits this finite18 route.
The more conservative checkpoint-before-successor wording in `RAILWAY-SETUP.md`
must be reconciled in the reviewed operating plan before activation; this new
note alone does not override a release gate.

## Verified source distinctions

References below are repository paths; line numbers were checked during this
source-only preparation.

| Existing source | Verified behavior and implication |
| --- | --- |
| `services/vonneumann/tools/native_tls_preflight.py:1` and `:115` | PostgreSQL SSLRequest/TLS only; deliberately sends no StartupMessage, credentials or SQL. Useful transport evidence, not SCRAM/native authority proof. |
| `services/vonneumann/tools/native_session_canary.py:17` and `:40` | Constructs two `DashboardCommandSQLTransport` economic/relay clients for `vn_durability`. It is not `ProspectiveSQLJournal` or the single scoped paper-v6 role. |
| `services/vonneumann/tools/paper_controller_canary.py:24` and `:94` | Imports the legacy `configured_service` and explicitly selects `paper-v5`. Its finite controller/reply drill must not be relabelled v18. |
| `services/vonneumann/vonneumann/server/paper_app.py:140` | `paper-v6-closed` rejects provider/native credentials and returns `create_v6_app()` with no service. Health/Auth/closed503 checks exercise no native restore. |
| `services/vonneumann/vonneumann/server/paper_v6_api.py:71` | App lifespan initializes/closes a supplied service; serviceNone has no such graph. `selected` at101 returns503 for serviceNone and404 for a different owner only when a service exists. |
| `services/vonneumann/vonneumann/server/prospective_configuration.py:32` | Real factory creates a fresh acquisition epoch and endpoint UUIDs, actual SQL journal, store, feed and canonical config. Provider factory is lazy but its credentials are required by construction. Do not replace the factory with the forensic SQLite adapter. |
| `services/vonneumann/vonneumann/server/prospective_service.py:253` and `:304` | Real initialization restores recipes, source provenance and economic prefix before publication or collection. An open head without any durable Start settles idle; a retained Start can launch collection at359. A recovery probe therefore cannot blindly attach to an arbitrary existing run. |

**Native GET is not a read-only transaction.** In
`supabase/migrations/20261130010000_vonneumann_paper_v6_closing.sql:80`, the dispatcher
checks the finite session principal and exact owner/run. At88 it executes
`INSERT INTO vn_paper_v6.runs ... ON CONFLICT DO NOTHING`; at89 it locks that row
`FOR UPDATE`, before `head` returns at119, `get_closing` at120, or the later
original getters. Thus a first `head` can allocate the new head0 run. Even an
existing-row call still executes write-class SQL and takes the run lock.
`SELECT vn_paper_v6.rpc(...)` is not safe evidence for `BEGIN READ ONLY` merely
because the operation is called `head` or `get`.

`ProspectiveSQLJournal._operate`, in
`services/vonneumann/vonneumann/db/prospective_journal.py:76`, always calls this
dispatcher and commits at101. Its `_rpc` at114 shields the admitted task and
serializes reconciliation behind cleanup. The strict metadata phase must use
the same reviewed connection policy **without calling `_operate`, `head`, any
getter, `resolve`, or a control**.

## Stage A: strict authenticated metadata, no v18 dispatch

Keep the ordinary public application in credential-free closed mode. Select the
new canary explicitly in an owned operator process; do not import `paper_app`
as a way to initialize it. Supply only the already-reviewed finite canary
credential/CA mechanism, in memory or its selected owned private handoff. No
management token, service-role key, provider key or arbitrary DSN belongs in
this process. This plan creates no new environment-variable names or secrets.

If an appropriate live finite canary credential is unavailable, stop here until
a separately reviewed new-credential plan is concrete. Never reuse or renew the
expired terminal run730 writer. A successful TLS-only phase does not remove
this authentication dependency.

Extract a pure builder for the journal's existing connection keyword arguments
only if needed; both journal and canary must use one reviewed definition. Keep
the exact host/port, CA-only `verify-full`, TLS minimum, SCRAM requirement,
channel binding requirement, disabled GSS/client certificates/passfile/CRL
fallback, timeouts and synchronous commit. Preserve the existing temporary CA
lifetime and cleanup poison/ownership behavior. Source anchors are
`prospective_journal.py:81` through112; refactoring them requires differential
tests rather than a second independently evolving connection policy.

The new metadata command should:

1. Require the explicit mode, pinned scope and finite deadline; reject inherited
   `PG*`, credential debug/keylog and privileged/provider inputs. No automatic
   default action or retry.
2. Make at most three declared sequential connection samples, never more than
   one live connection at a time. These are fixed samples, not retries after a
   failure. Keep the ordinary per-connection8s bound and bounded close; use a
   smaller independent finite command deadline, proposed45s, without changing
   the service's900s recovery policy.
3. Open an explicit read-only transaction. Execute only a fixed allowlist of
   current-session metadata SELECTs: expected `current_user/session_user`
   comparisons, `system_user` SCRAM comparison, `transaction_read_only`, own
   backend TLS/version/cipher and client address family. Do not enumerate other
   sessions/projects, touch private tables, call native functions, or use
   `SET ROLE` to acquire capability. Return booleans/timing/public TLS metadata,
   not raw usernames, IP addresses, credentials or full row dictionaries.
4. Roll back/close each owned connection and remove its temporary CA copy.
   An uncertain cleanup poisons the command; no next sample or reconciliation
   connection starts until closure is confirmed.
5. Return a bounded receipt whose scope says `native_rpc_calls=0`,
   `run_allocated=false`, `economic_entries_written=0`, `provider_calls=0` and
   `service_constructed=false`. Preserve safe failure stage/SQLSTATE/class,
   without exception messages or private values. Always clean up before receipt
   persistence; a local disk error must not strand a session or process.

This proves hosted TLS/SCRAM feasibility under the declared settings, not v18
function authorization, a head, actual service recovery or an owner control.

## Stage B: separately reviewed finite authority and head0 allocation

Use a new selected owner/run/bundle with a declared finite session and rollback.
`scripts/dashboard-paper-v6.py:458` creates a distinct prepared credential bundle;
`:551` grants only database CONNECT, schema USAGE and direct RPC EXECUTE to a
restricted finite role. `:605` latches issuance before its one submission and
reconciles through verification. Existing tooling is an input for fresh review;
the design note does not invoke it or certify today's remote metadata.

The Stage B operation must explicitly permit **credential/binding creation and
one run-row allocation**. Persist the intended scope, role identity/deadline and
operation identity before dispatch. Reconcile an uncertain reply against that
same scope; do not issue another role/run as a substitute. Verify native18/body
`68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a`,
owner/run, original finite clocks, empty sequence/head, capacity counters and
latest-control absence using the actual `ProspectiveSQLJournal` validators.
Declare ordinary getters' lock/write-class effects honestly. No provider or
economic append, Start/Stop control, terminal preparation or apply occurs in
this phase.

Do not run a canonical service against a scope with an existing Start. With the
reviewed fresh head0/no-control scope, an operator-owned canonical service may
be constructed and initialized as a later action while the public app remains
closed. The current factory requires provider configuration even if no provider
is invoked; validate only the already-approved private mechanism and lazy
factory, not placeholder keys or a permissive factory clone. A closed public
`app(None)` alongside an internal service is still not owner HTTP acceptance.

## Stage C: owner, interruption and held-state acceptance

Use actual canonical types and journal methods. Local isolated native fixtures
can establish failure semantics before any remote write. Hosted seeded/held
proof requires a separately named fresh canary fixture or a supervised,
explicitly owner-started finite run. Specify that choice and its data provenance
before execution. Do not rewrite old730 packets/entries into another scope,
import its after-state, or call mock provider prices genuine market evidence.
No seeded hosted proof is implied by an empty head0 result.

| Case | Required evidence and execution boundary |
| --- | --- |
| Closed Auth/API smoke | Real Dashboard owner JWT reaches deliberate503; anonymous401, foreign Origin403, docs/legacy routes404 and no-store. No fabricated `VerifiedUser` in hosted proof; token never logged. |
| Idle canonical head0 | Real service/journal/store/feed classes, scope/body/time/capacity validation, no Start, no sampling, no partial projection and settled idle. Head0 allocation is Stage B, not Stage A. |
| Seeded prefix and held restart | Genuine scoped originals replay to exact economic head/state, accounts/reserve, RNG/cohort/history/lineage and held positions. Record native/model revision offset and current source binding. Native getters and source/read clocks are real, not forensic replacements. |
| Owner Stop during recovery | Persist one owner request ID before dispatch. Stop must latch admission, own its original control/fence, settle recovery and preserve held records. Test early, mid-page and publication-boundary arrival; do not substitute shutdown for Stop. |
| Lost append/prepare/apply/Stop response | Admit at most the original dispatch, then lose only the chosen reply in a reviewed fixture. Read back the same command/control/bundle ID and exact bytes. Unknown outcomes remain pending; no new ID or blind replay. |
| SIGTERM/SIGKILL/cancellation | Only task-owned processes/sessions terminate. New process verifies the prefix and retained rescue/terminal originals. Record safe Stop versus real continuation; hidden partial state or an orphan write fails. |
| Overlap/advancing head | Same-run bounded fixture proves a stale candidate cannot publish or overwrite a winning prefix; use real original GET/CAS and post-lock authority. No duplicate production replicas for this test. |
| Finite expiry/NOLOGIN | Existing bound role cannot gain new work; fresh/held-session behavior is recorded and scoped cleanup verified. Never revive730 or use service-role fallback for raw originals. |
| Head0 closure versus normal preseed Stop | Distinguish resumable warmup control from permanent native closing. A seeded terminal Stop cannot be turned into a new Start. |
| Gap after seeded recovery | Preserve genuine missing minutes. Current service closes with `history_gap`; a safe terminal result is not resumed same-cohort evolution. |
| API responsiveness and tails | Actual worker plus TLS/SQL/COMMIT/cleanup allocations and provider/retention tails fit the unchanged profile. Fresh-connection health sampling is declared; no retries or hidden timeout/cap increase. |

Maintained anchors: `prospective_service.py:735` owner Start and `:782` Stop;
`:668` terminal completion, exact readback and held-state preservation;
`paper_v6_api.py:118` owner reads and `:139`/`:144` controls. Existing relevant
tests include `tests/test_prospective_service_v18.py:310` seeded restart/Stop,
`:324` old-binding rescue, and the lost-reply/partial recovery cases in that
suite; `tests/postgres/test_prospective_closing.py:192`, `:223`, `:332` and `:355`
cover native fencing, exact originals and cached rescue. Preserve those cases
and labels; their existence is not fresh hosted acceptance.

Include a factory-shaped restart test: the new acquisition epoch/endpoint UUIDs
must not rewrite any original packet or bootstrap witness. Independently compare
the stable original policy, seed, capital, fee/cost evidence, owner/run/market,
principal and recorder identity with the reviewed successor configuration. The
forensic helper's original binding is not proof of this actual factory boundary.

## Target, source, profile and rollback gates

Before any consequential remote step, verify the exact AGENTS.md targets: GitHub
repository1141090963/`TOOTRJ/TheDashboard`; Supabase project
`fxpxsciltakyypunglzr` in organization`cqfnnaunmupdyobkyqfo`; Railway project
`38facb49-4de9-4d66-85aa-2861e0306dcf`, workspace
`f3fcd4b2-e424-4c6b-ac33-91196ccc96e1`, production environment
`9bbe52c6-2305-467a-bf39-8d5e1a98e4e4`, service
`8e78ad4b-1d8f-43e7-898a-3882ac5053d7`; Vercel project
`prj_wFUe9k9USVreOQcmQKNWRAVsx5fH` in team`team_8iNNxiNjrOseD4gdSCHkQEzF`.
Use only Dashboard-scoped helpers and one existing production environment.

Pin the reviewed Git tree, allowlisted worker export, immutable image,
CPython3.12.14/production hash lock, runtime-file manifest, native18 body and
exact-project CA. Historical CA PEM SHA is
`700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7`
(`native_session_canary.py:19`); reverify provenance/validity before use. A
matching historical hash alone is not fresh TLS acceptance.

Shipping the new canary changes the worker artifact. The current Dockerfile
copies only four named tools (`services/vonneumann/Dockerfile:8`), and
`server/runtime_identity.py:18` enumerates those same required tools. Update the
explicit image/export/fingerprint allowlists and produce a **new** reviewed
source/image digest. Do not keep claiming the current142-file/`50f01a12…` runtime
after adding a new file, or copy an entire research/`ssl` directory into the image.
The canonical protocol18 database body remains unchanged unless separately
reviewed; no new migration is required by this finite transport slice.

Keep one0.5-vCPU/requested500,000,000B replica (observed local effective499,998,720B),
NEVER restart/no sleep/zero overlap and existing drain/health settings. The normal
one-worker/uvloop/concurrency32/graceful20 entrypoint is
`start-worker.sh:5`. Include real hosted process/cgroup and billing/storage/quota
evidence under the existing$20 ceiling; local CPU throughput or virtualized page
cache does not prove Railway latency or total platform memory. No new cap,
environment, plan purchase or account-wide change is implied.

Prepare and freshly verify a credential-free compatible rollback image and
exact configuration before cutover; historical rollback39dfbb1e… is not proof of
current availability. A finite canary command must finish by restoring/continuing
the ordinary closed worker, never by falling into active startup. Close only its
owned sessions and selected finite principal. For seeded state, distinguish
model Stop from administrative credential closure: require the genuine Stop and
original readback when possible before retiring authority. On uncertain closure,
retain original IDs and evidence, close admission safely and reconcile; no new
Start, automatic renewal, history deletion or capital/holding reset follows.
`scripts/dashboard-paper-v6.py:623` and `:656` show current OID/deadline-pinned
credential retirement and retained-history rollback semantics.

## Concrete tests and parallel work

First-PR tests are public/offline and meaningful: fixed target/connection options;
CA/hostname/auth/channel-binding downgrade refusal; inherited PG/debug/provider
inputs; metadata SQL allowlist and READ ONLY transaction; zero RPC/provider/
control calls; original pending-task cleanup and cleanup-before-persistence
faults; bounded output with secret sentinels; no import/startup side effects.
Use fakes for network and a later isolated native opt-in for real SCRAM/TLS;
do not create another cloud environment. Verify revised image/export manifests
contain exactly the reviewed tool and no private paths. Applicable repository
checks/PR review precede any authorized production-only worker release.

After Stage A source review, the next separately reviewed test slice is native18
head0 allocation and scope/finite-authority refusal, then canonical seeded/held
and lost-reply/Stop/interruption composition under the actual hosted profile.
Each action has an exclusive attempt receipt, declared bounds, exact cleanup
and no automatic successor action. Nothing in this note starts those steps.

In parallel, canonical checkpoint receiver/type/binding/head0 design and its
legacy-compatible receipt/key authority can remain source-only work; provider
DATA-02 diagnostics and retained-growth analysis can also proceed. Serialize
heavy/native/hosted measurements. The portable alternate graph and research19
global relabelling cannot be installed into this path. A finite18 session needs
no HMAC/checkpoint integration if its resource, transport, owner and operating
gates pass. Continuous operation still needs qualified sampling continuity,
joined state/tail/receipt/key lifecycle and sustainable original retention.

Source priorities are [TODO](../../../../TODO.md),
[CONTINUATION-GATES](CONTINUATION-GATES.md) and the existing
[finite-session decision](../paper-checkpoint-join-plan-20261214/README.md).
