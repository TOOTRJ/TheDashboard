# PAPER-03B owner archive preparation

This is a new forward archive reader, independent of the finite paper writer and
the frozen PAPER-08 checkpoint research. Nothing here authorizes a production
migration, writer renewal, provider call, Start, signing or trading.

The migration is `supabase/migrations/20261214010000_vonneumann_paper_v6_owner_archive.sql`.
It requires the exact maintained forward18 writer body/owner/search path and an
existing `vn_read` namespace. Its seven new functions are owned by `postgres`;
only three curated entrypoints receive `authenticated` execution. There is no
new role, private table/column grant, PostgREST schema exposure or writer change.
The original v6 function OID, body, owner, search path and ACL remain unchanged.
Installation pins `vn_read` to its existing `vn_contract_owner` owner and rejects
untrusted CREATE rights, JWT-role membership in a trusted creator, or any prior
helper/entrypoint basename, including a different signature with defaulted args.
The final transaction checks every new function's exact owner, execution context,
volatility, strictness, search path and expanded ACL. Unexpected default EXECUTE
grants cause complete rollback; the migration never repairs shared defaults or
revokes an unknown role's grants. Existing `vn_relay` USAGE is preserved.

The three entrypoints derive ownership exclusively from `auth.uid()`:

| RPC | Arguments | Result |
| --- | --- | --- |
| `paper_v6_directory` | `after_run_id`, `through_run_id`, `max_rows`, `max_bytes` | Owner-only UUID-bounded directory with current protocol/head and closing metadata. A directory refresh is not a ledger snapshot. |
| `paper_v6_summary` | `run`, optional `through_sequence` and `through_sha256`, `max_bytes` | Exact committed cutoff provenance and a small original display projection; null cutoff selects the current head in the statement snapshot. |
| `paper_v6_history` | `run`, required `through_sequence` and `through_sha256`, `after_sequence`, `max_rows`, `max_bytes` | Contiguous original history deltas and economic operations through the pinned cutoff, including original entry/candidate/predecessor hashes. |

Every response uses `version: 1`, `format: dashboard-paper-owner-archive-v1` and
the JWT-derived `owner_id`. Sequence and timestamp counters are decimal strings.
The projection/history retain the original `$integer` and `$float64` tags and
exact cash strings. They do not provide restoration authority or a fresh market
valuation. A current closing descriptor accompanies a historical projection;
`is_current_head` distinguishes an old cutoff from the native current head.

Pages support 1–100 rows and 512–262,144 complete PostgreSQL JSON response bytes.
Default history/directory budgets are 25 rows/65,536 bytes. The browser requests
262,144 bytes. A byte-shortened page advances its actual cursor; a single record
that cannot fit fails explicitly. Readers must use `next_sequence`, retain the
same cutoff hash and never infer a cursor increment from the requested row count.
No read creates a run, changes accounting, locks a run for update, renews a
principal, starts recovery, reads source recipes, or calls a provider.

`fixture.py` constructs genuine public synthetic source/kernel originals with
the unchanged 915-minute warmup, a complete common evaluation/replacement and
eight retained positions. The opt-in native test admits every original with its
genuine reserved Stop, applies the native terminal bundle, compares full replay,
then expires and closes only its own synthetic writer. This is an isolated
correctness fixture; it is not hosted continuity or performance acceptance.

Run the native test with the root-approved locked Python, the existing local
Docker Unix socket and `DASHBOARD_ISOLATED_POSTGRES_TESTS=1` from
`services/vonneumann`, selecting `tests.postgres.test_prospective_archive_v6`.
The existing harness requires an installed immutable PostgreSQL17 image and
creates one uniquely labelled, socket-only, network-disabled disposable instance.
Coordinate this run with memory/native measurements; never run a shared database.

`MANIFEST.json` pins this source revision and every new function body.
`rollback.sql` guards those seven bodies and revokes only their API execution;
it retains the functions and all original evidence. Review and verify the exact
Dashboard target before either forward or rollback application. A browser release
must tolerate an unavailable archive during either ordering. Re-enabling the new
reader requires separate review of the three explicit grants; it never renews
the writer. Production Auth/PostgREST and actual owner-browser acceptance remain
separate from this isolated native test.

The prior isolated native revision passed all 13 cases in 84.780 seconds. It also
committed the guarded revoke-only rollback, proved owner execution was closed,
and verified canonical writer `head`/`scan` and native evidence/catalog equality
before restoring only the three new fixture API grants. The normal fixture
cleanup completed and the labelled-container inventory was empty. Prior failed
test attempts and their corrections remain in `NATIVE-RECEIPTS.json`; none was
accepted as a pass or required a production action.

Security review then added the exhaustive ACL/schema/name gates. A separate
small owned fixture passed three hostile default-privilege cases, five schema
authority cases and two helper/entrypoint overload cases, plus normal forward
installation and the stronger rollback guard. The final genuine-prefix suite
then passed all 16 cases in 95.342 seconds, including those ten hostile scenarios
against the retained genuine native originals. Defaults, existing namespace and
function catalogue, native originals and canonical writer reads remained intact
after every rejected migration. The owned fixture closed normally and the
labelled-container inventory was empty. The manifest pins this hardened source,
rollback, test source and final preserved receipt.
