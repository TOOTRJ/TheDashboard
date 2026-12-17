# Protocol18 recovery quota input contract v1

Prepared on December16,2026. `selector.py` is an offline curation candidate for
root source review before its private-input action. Importing it opens nothing.
This document is the literal private selector and five-file contract; it is not
a curation receipt or a resource result. No private JSON, SQLite row, terminal
body or rescue body was read while preparing it. Only known forensic Python
source, public receipts and file-name/stat metadata were inspected.

The public acceptance is `supabase/audits/2026-12-09-paper-pilot-replay.json`,
SHA256 `652631a56739fec98d17d94484f1817cc3afe7780fcf856cc5edfb9eea109ffa`.
Scope is owner `51406818-2224-4300-91ff-83fe73af40bd`,
run `730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5`, protocol18, native body
`68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a`.
The fixed CLI has no source-path, owner/run, expected-root or quota override.

## Exact private read list

Every path below is relative to the repository's
`ssl/paper-v6-pilot-originals/postmortem-20261209/` directory. The selector
requires each original to be owned by UID501, regular, nonsymlink, single-link
and mode0600. It never chmods/chowns/writes an original or invokes old exporters.

| File | Bound | Exact structured use |
| --- | ---: | --- |
| `originals-paced.sqlite3` | 128MiB | Read-only immutable SQLite; `original_rows(category,sequence,metadata,wire)` for only sources/artifacts/entries; `export_state` reads only `name='complete'` and requires value `true`. No other state values are copied. |
| `paced-snapshot-after.json` | 65,536B | Only the snapshot selectors listed below; hash its exact retained bytes. |
| `paced-snapshot-after-getter-clock-original.json` | 65,536B | `owner_id`, `run_id`, `available_at_upper_us`, `snapshot_after_sha256`, `clock_source`, `historical_observation_and_recipe_clocks_unchanged`. |
| `native-terminal-wire.bin` | 1,400,000B | Preserve exact bytes after matching original terminal digest/size and exact single bundled Stop. |
| `native-rescue-wire.bin` | 524,288B | Preserve exact bytes; require equality to bundled Stop and independent original economic entry423. This cache is bound to frozen422, not a new rescue for final423. |

File stats observed during source preparation were respectively104,984,576B,
1,777B,346B,315,629B and236,476B; all UID501/mode0600/regular/single-link. These
metadata observations are not content verification. All original metadata must
remain stable through actual selection. A complete attempt hashes the original
SQLite in bounded chunks and hashes the four other original byte streams; only
the resulting allowlisted hashes enter the outside seal.

No private environment, saved variable maps, password, CA, URL, project token,
login profile, `paper-plan-original.json`, `paper-vars-verified-original.json`,
arbitrary snapshot dictionary or old replay main is a selector input.

## Literal snapshot and clock selectors

The approved forensic `export_originals.py` source establishes these names and
their original SQL origin; the new selector neither imports nor executes it.

- `rpc_body`: exact public body digest above.
- `rejection_count`: integer0.
- `binding.oid`: integer90273; `binding.active`: booleanfalse.
- `binding.expires_at` and `binding.role_valid_until`: finite aware UTC timestamp
  strings,20–40 characters, parse to the same positive signed-int64 microsecond
  instant. Reject infinity, missing/naive/non-UTC values and mismatches. Do not
  emit the raw binding dictionary or role metadata. Expiry must be at or before
  the archived native getter clock.
- `run.protocol`: integer18; `run.phase`: `applied`; `run.reason`: `recovery`.
- `run.revision`: integer423; `run.head`: exact
  `0fc9afb3b78331e750f276efe2d90489cba421e0563ae6f94c8cb7b31e02c113`.
- `run.frozen_revision`: integer422; `run.frozen_head`: lowercase64-hex digest.
- `run.request_id`: canonical UUID; `run.bytes`: integer103,028,955.
- `run.terminal_sha256`, `run.terminal_bytes`, `run.rescue_sha256`,
  `run.rescue_bytes`: equal the corresponding original bytes and hashes. Rescue
  SHA equals final native head.
- `controls`: exactly four retained records, selecting only positive signed-int64
  `sequence`, canonical UUID `request_id`, `action` in `start|stop` and positive
  signed-int64 `accepted_at_us`. Sequences strictly increase; acceptance is no
  later than archived getter time. Records2/3 (zero-based) retain known identities
  `1bdd36ad-a5c7-41de-927d-10d98ef68abf`/sequence9 and
  `e7339802-29d5-448b-b270-cb56e54e5180`/sequence10. Emit only the final record's
  sequence/request/action; preserve its actual action even for automatic closure.
- `inventory.sources`, `.artifacts`, `.entries`: exact public four-field maps
  `{rows,raw_bytes,through_sequence,original_root}` below. No other inventory or
  snapshot fields are emitted.

The getter receipt must match the fixed owner/run, SHA256 of the exact snapshot
bytes, `clock_source='actual database clock_timestamp SELECT'` and booleantrue
historical-clock preservation. Its positive signed-int64
`available_at_upper_us` supplies both `archive_read_clock_us` and historical
`native_head.db_now_us`. This is retained native SQL clock evidence; snapshot
`observed_at`, host time and a fabricated fresh getter are never substitutes.
The final offline descriptor is not a fresh response from the expired writer.

| Category | Rows | Raw bytes | Through sequence | Ordered original root |
| --- | ---: | ---: | ---: | --- |
| sources | 2207 | 16018825 | 4226 | `6a90fba69b1a9c8ac6d6d41b7a379b58c05e58559f7edd9a32bdd41b6e0ffc22` |
| artifacts | 2178 | 15583492 | 4161 | `468d21f97b5e603d42a3b0cc14d7b864fc0d3382cb9f8a31015f163ef24012e6` |
| entries | 423 | 68408229 | 423 | `d34de730bc0bae27fe71c4b2f9419faa05ef036f63e5cb3e3f568f71a0ab7de9` |

## Five physical files mounted under `/trial-input`

`originals.sqlite3` is newly created with only two ordinary tables and their
primary-key indexes:

```sql
CREATE TABLE original_rows(
  category TEXT NOT NULL, sequence INTEGER NOT NULL,
  metadata TEXT NOT NULL, wire BLOB NOT NULL,
  PRIMARY KEY(category, sequence)
);
CREATE TABLE export_state(name TEXT PRIMARY KEY, value TEXT NOT NULL);
-- Exactly one export_state row: ('complete', 'true').
```

No expression index, view, trigger, virtual table, WAL/SHM/journal file or other
table/state value is published. The input SQLite is opened with extensions
disabled, query-only, trusted_schema off and an authorizer permitting only reads
of those two tables. The destination is exclusive and transactionally populated;
failure cannot produce a valid outside seal. It has at most the public4808 rows,
100,010,546 raw bytes and128MiB physical file bound. Raw originals are copied
unchanged, not re-encoded. Metadata is re-encoded canonical ASCII JSON containing
only these original approved fields:

- sources: `sequence,packet_id,sha256,size,accepted_at_us,receipt_sha256,wire_sha256,metadata_sha256`
- artifacts: `sequence,kind,sha256,size,wire_sha256,metadata_sha256`
- entries: `sequence,command_id,sha256,size,accepted_at_us,wire_sha256,metadata_sha256`

Metadata text is at most4096B. Integers are actual Python/JSON integers, excluding
bool, in1..2^63−1. UUIDs are canonical strings; all digests are lowercase64-hex.
Kind is `mark|history|series`. One wire is at most1MiB for sources,8MiB for
artifacts,512KiB for entries; actual byte length equals original size and hash.
The artifact semantic digest is preserved even when it differs from recipe-wire
SHA. Other categories require native SHA equal raw-wire SHA. Duplicate packet,
command or `(kind,sha256)` identities refuse. Economic sequence is contiguous
from1; source/artifact cursors strictly increase and retain genuine global gaps.

Metadata SHA is SHA256 of colon-joined original values, in the field order listed
above before `wire_sha256,metadata_sha256`. The category root is SHA256 of
comma-joined `sequence:wire_sha256:metadata_sha256` in ascending sequence order.
Counts, sums, final cursors and roots must all match the public receipt. No
100MB wire dictionary is constructed; only one original at a time and bounded
metadata-only identity sets are retained.

`descriptor.json` has exactly these top-level fields:

```text
format = dashboard-paper18-recovery-descriptor-v1
owner_id, run_id, rpc_body_sha256
native_head = {sequence, sha256, accounted_bytes, expires_at_us, db_now_us}
closing = {request_id, reason, phase, frozen_sequence, frozen_sha256, bundle_sha256}
latest_control = {sequence, request_id, action}
archive_read_clock_us
inventory = {sources: public_map, artifacts: public_map, entries: public_map}
provenance = {public_replay_sha256, snapshot_sha256, getter_clock_sha256,
              terminal_source_sha256, rescue_source_sha256}
```

All descriptor JSON is at most65,536B, contains no float and has unique keys.
Native head is423, closing is applied/recovery/frozen422, and all source types and
bindings satisfy the literal selectors above. Logical accounting independently
reconciles public raw bytes plus per-row/control/run/closing/bundle/rescue charges
to103,028,955B. No economic configuration, typed state, provider binding,
credential or private map is emitted: the actual adapter derives the exact
tagged `V3Config` from the bootstrap original and parses original source bindings.

`terminal.bin` and `rescue.bin` retain the two exact original byte streams, with
the bundle's one base64 entry equal to rescue and independent original423. The
rescue outer scope/sequence/previous head and original Stop witness are checked
without importing worker code. Maintained parsers and complete semantic replay
remain the measured driver's responsibility.

`INPUT-MANIFEST.json` is exactly:

```text
{format: dashboard-paper18-recovery-input-manifest-v1,
 files: {
   originals.sqlite3: {bytes: integer, sha256: digest},
   descriptor.json:   {bytes: integer, sha256: digest},
   terminal.bin:      {bytes: integer, sha256: digest},
   rescue.bin:        {bytes: integer, sha256: digest}
 }}
```

It hashes four payloads only. Its own final hash is in an exclusive outside
`selector-seal.json`, alongside selector/public receipt/input-source hashes,
validated inventory and explicit host-curation/cache classification. None of
those outside receipts is mounted with the input. No source-path map or raw
private JSON is copied. A failed selection retains its outside attempt and
fixed-reason failure receipt; it has no valid selection seal and is not runnable.

## Host privacy, publication and cache classification

Create one new owned0700 outer under repository `ssl/`, named
`paper18-recovery-quota-20261216-*`; Colima did not share `/private/tmp` in root's
public dummy-mount probes. The selector creates only an `input` leaf initially
0700/files0600, plus exclusive0600 attempt/seal receipts outside that leaf. Only
after full validation, the new copied input leaf becomes0555 and its five copied
regular files0444. The original evidence files stay0600 and byte-identical.
The private0700 outer remains the host access boundary. Before opening any private
original or publishing readable copies, the selector verifies owned0700 directory
metadata and rejects extended ACLs with bounded exact `/bin/ls -lde` output
(one metadata line, no ACL entries). Root's launch preflight repeats the boundary
check and proves that UID10001 can read the exact leaf.

The operator may add a separate copied public `code` leaf under the same outer.
Mount only those two exact leaves, read-only, into the owned UID10001 container;
never mount the outer, full `ssl`, original evidence directory, repository,
credential/config paths or Docker socket. Do not chown originals, change image
UID, grant shared ACLs/groups, or loosen the outer mode.

Actual selection performs host reads/hashing and creates a staged database before
the measured process. Record this explicitly: no cold-cache or complete outside
filesystem/page-cache attribution is established. The trial reports complete
worker/cgroup charges and declared backing/cache state without subtracting
baseline/cache bytes, globally dropping caches, changing limits or retrying.

## Synthetic test seam and execution gate

Pure `validate_metadata`, `metadata_hash`, `curate_rows(source_conn,dest_conn,
expected_inventory)` and `build_descriptor` can be tested with in-memory fake
connections/byte streams. Only pure tests may supply a tiny trusted inventory;
the CLI always uses the pinned public inventory and fixed private source paths.
No unit test or import needs those private paths. Source preparation may compile
or import the module with bytecode disabled and run synthetic network-denied
tests. Executing `--curate-reviewed` is a separate root-reviewed private-input
step, followed by a review of the actual seal/launch command before the single
quota trial. No database, credential, provider or cloud operation is part of
this selector.
