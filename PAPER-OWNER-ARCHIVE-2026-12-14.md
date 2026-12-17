# Durable owner paper history — December 14, 2026

**Released and production-owner verified through PR127.** The exact release
record is [here](RELEASE-PR127-ACCEPTANCE-2026-12-14.md). Preparation results and
failed trials below retain their original source scope.

This change separates saved paper history from the current worker's finite
write credential. The production browser baseline showed the stopped run at
transition 423 and generation 1, including two held paper positions, while its
history request failed. Cached worker status did not make those originals
independently available after the writer expired.

The owner archive is a display reader. It does not restore a model, submit a
control, collect a quote, extend authority or reopen an expired run. The current
worker panel retains its separate owner-bound controls.

## Access and boundaries

Three new functions in the existing exposed `vn_read` schema use `auth.uid()`
from the verified user session. There is no caller-supplied owner, service-role
fallback, new API exposure, provider credential or native writer login.

| Function | Purpose |
| --- | --- |
| `paper_v6_directory` | Page only the authenticated owner's protocol 18 runs. |
| `paper_v6_summary` | Select a committed sequence/hash boundary and its recorded state. |
| `paper_v6_history` | Page original committed history through that exact boundary. |

Only these three entrypoints receive `authenticated` execution grants. Structural
helpers remain private; `anon`, `service_role` and browser roles receive no raw
native-table access. The existing `postgres` definer owns the functions, with a
fixed `pg_catalog,pg_temp` search path and explicit qualified queries. No native
schema function, table grant, writer binding or original is changed.

The migration pins the original protocol 18 RPC body, owner, settings, ACL and
OID. It also requires the trusted existing read-schema owner, excludes untrusted
CREATE rights and colliding function names, and checks the exact new function
permissions after PostgreSQL default grants take effect. Unexpected defaults
abort the transaction; no shared default or unknown role grant is repaired.
It fails closed on a different installation. Native acceptance must compare
the original writer head/scan, retained rows, accounting, and table/column/function
permissions before and after the addition. Writer expiry and NOLOGIN remain
effective while the separately authenticated owner reads saved history.

Production's `postgres` operator is not a superuser. It already has runtime
USAGE on `vn_read` and permission to SET the trusted schema-owner role, while
CREATE is intentionally absent. The managed installer must exercise that exact
shape. When CREATE is absent, the forward transaction uses the existing owner
authority to grant it temporarily, creates the seven functions as `postgres`,
then revokes only that introduced privilege before commit. The original schema
OID, owner and raw ACL, role attributes and membership records must match exactly
at the end. Missing USAGE or owner SET authority is a refusal, not a request to
broaden permanent privileges. An initially present CREATE privilege is preserved.

## Bounded display contract

The response format is `dashboard-paper-owner-archive-v1`, version 1. Sequences,
cursors and microsecond timestamps are canonical decimal strings. A nonempty
summary supplies its sequence and original entry hash; all subsequent history
pages pin both. History pages check contiguous sequences and the original hash
chain, including the preceding committed entry. A valid byte-shortened page
advances by its actual final sequence rather than assuming a full row count.

Requests admit at most 100 rows and 262,144 response bytes. The browser requests
25 rows and the same byte bound, with finite cancellation/deadline and streamed
response-length checks. An oversized single record refuses explicitly rather
than silently skipping it. Empty and final responses also obey the byte bound.

The reader checks retained outer/candidate hashes, scope, format, duplicate JSON
keys and bounded numeric tags. It preserves exact monetary strings and original
`$integer`/`$float64` representations. It does not substitute a fresh valuation or
derive new equity from current prices. These checks establish curated committed
display evidence; they are not an independent kernel replay or running authority.

The summary is the state at its pinned cutoff. Closing metadata describes the
current native run; `is_current_head` distinguishes a historical cutoff from the
latest committed state. The UI must preserve that distinction and identify
reference marks and uncalibrated paper fill costs.

## Browser behavior

Archive discovery and selection operate independently of worker status. A
closed, unavailable or successor worker cannot select a different archive run
or send a control through this reader. Owner changes unmount private state;
token/run changes abort or withhold stale replies. Run selection, bounded
directory/history navigation, recorded balances, retained positions, candidate
parents and finalized assessments have their own loading/error states.

The compiled acceptance fixture uses synthetic Alice/Bob records and the actual
component/parser. Its owned loopback app has a restrictive connection policy,
fake authentication and no cloud credentials. It tests worker absence, run and
account changes, token refresh, shortened pages and delayed replies. Its fixture
routes are copied only into the temporary test app, not the production app.

## Migration and rollback order

1. Complete focused native/parser/browser checks and the reviewed source's
   required CI jobs. Preserve the user-modified historical migration.
2. Freshly verify `The Dashboard` / `fxpxsciltakyypunglzr`, organization
   `cqfnnaunmupdyobkyqfo`, and capture bounded native/catalog metadata.
3. Apply only the reviewed forward migration, in its transaction, after checking
   that none of these new function signatures already exists. Reconcile an
   uncertain result before considering another write.
4. Verify function bodies/owners/settings/grants, unchanged native metadata and
   authenticated/anonymous boundaries. Verify the original expired run remains
   closed with its original head and holdings.
5. Merge the reviewed PR into `main` for the exact production-only Vercel project,
   then verify source, alias, public boundaries and the signed-in archive view.

The guarded rollback checks all seven new function bodies and removes execution
on just those new functions, including the three new `authenticated` grants and
the already-private helper denials. It retains the new definitions and every
original; it does not rewrite the native
RPC or revive a writer. A later forward repair can restore only those grants
after renewed review. The browser fails closed when archive execution is denied.

## Acceptance status

The hardened implementation passes all **16 native cases in 95.342 seconds**.
This includes genuine complete evaluation/replacement, eight retained positions,
owner reads after expiry/NOLOGIN, original/canonical writer and ACL invariance,
role/cursor/hash/byte/numeric refusals, and ten hostile default-privilege,
schema-authority and overload scenarios. The guarded rollback was exercised;
every owned database fixture was closed. Earlier failed attempts and their
corrections remain in the native receipts rather than being counted as passes.

The managed-schema correction passes the complete **19-case suite in 93.897
seconds**, with no failures, errors or skips. It reruns those sixteen genuine
cases and adds three managed non-superuser methods. The additional fixture keeps
two native control originals at economic head0; it proves actual owner JWT reads,
private helper execution, revoke-only rollback and exact schema/role/native
invariance. Missing USAGE/SET, an administrator session switched into `postgres`,
and a post-CREATE default-ACL refusal all leave no temporary permission or reader
behind. Both exact owned containers were removed and absence was verified.
[Current managed receipt](services/vonneumann/research/paper-owner-archive-20261214/MANAGED-NATIVE-RECEIPTS.json).

All **528 frontend tests**, full TypeScript and full ESLint pass; lint retains
39 existing warnings. The actual compiled synthetic browser passes shortened
page navigation, selected-run replacement, finalized selection/retirement/fill
display, account replacement, same-object API token refresh and sign-out with a
pending reply. Four aborts were observed, no retired private data returned after
release, and final alert/console error/warning counts were zero. The owned test
app and temporary copy were closed normally. The first full local suite exposed
the page test harness's missing new-component import and a sandbox process-group
inspection refusal. The import was added; the unchanged cleanup test and complete
suite then passed with exact owned-process inspection permitted. No test skip or
deadline changed.

Both current npm advisory scans pass with zero findings and no exceptions.
An additional bridge consumes the genuine isolated SQL directory, terminal
summary and both actual bounded history pages through the strict TypeScript
parsers and component harness: 34 originals, 16 births, eight retirement transfers,
eight completed and eight aborted assessments, eight closed and eight retained
positions, and the selection record all pass. The SQL export is 213,892 bytes.
Its wrapper incorrectly treated `doClassCleanups()` returning `None` as failure;
independent file/resource checks confirmed the complete export and closed fixture,
and the separate parser/render bridge passed on its first execution. This
cross-layer check is distinct from both the compiled synthetic browser and the
sixteen-case native suite.

These are local/native/synthetic browser checks; exact-head CI, the forward
production migration and real-owner Auth/PostgREST/browser acceptance have their
own release receipts. This document alone does not imply those actions occurred.

The first reviewed head, `f444073d611523b3e9b6f8f841bf0aed95c7e51f`, passed
all eight CI jobs. Its production installation was refused: the original native
fixture used a superuser and had missed the managed operator's absent schema
CREATE permission. Independent readback found no new function or migration-history
row and unchanged native originals, accounting, bindings and catalogue. That
attempt and its receipt remain retained. At that pre-release stage, the correction
required new non-superuser acceptance and a fresh exact-head CI run; the earlier
pass did not accept the correction.

The managed-corrected `5f45d6f3` head later completed six CI jobs, with ordinary1
and SQL3 reaching their fixed child deadlines rather than an assertion failure.
No corrected production migration or merge occurred under that failed head.
The measured selection repair moves three complete modules, retaining every
test occurrence, fixture boundary, opt-in and deadline. Fourteen runner guards
and the new 75-case ordinary composition passed locally. At that stage, a fresh
eight-job result was still required; timing projections and partial CI results
were not acceptance.

Final acceptance supersedes those pending gates: reviewed head
1332b7cae62a41cc4fb76ffc7432774dd20be317 passed all eight jobs in run 49450357852;
normal merge a623f62a81a465b4ae27678ec4c61fabf9cb71fc has the identical tree.
The corrected migration e48415a6… installed and passed exact readback/anonymous
denial. Real-owner acceptance covers 423 originals over 17 pages, selection 240
and terminal 423 with two held positions. The complete source/deployment/scope
record is [here](RELEASE-PR127-ACCEPTANCE-2026-12-14.md).
