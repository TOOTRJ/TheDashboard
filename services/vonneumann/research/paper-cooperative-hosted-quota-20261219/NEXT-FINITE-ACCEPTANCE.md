# Next finite-paper slice after resource qualification

December 19, 2026 MST. Source review and planning only. This does not issue a
credential, allocate a run, call a provider, change the worker or authorize Start.
Finish the current exact-source resource experiment first. Keep the two EMA
genes and the existing seven-day credential preparation format; the withdrawn
18-hour proposal and continuous checkpoint work are not prerequisites.

## Required order

| Step | Concrete work | Acceptance boundary |
| --- | --- | --- |
| 1 | Complete the 143-file `a40ff…` retained-prefix resource trial and strict eight-receipt review. | All 423 originals, held/terminal equality, original resource/read limits and settled cleanup; the public bootstrap probe does not replace this. |
| 2 | Prepare and separately issue a fresh finite credential and binding without allocating a paper head. | Same confirmed owner, new run identity, exact role/binding and UTC deadline; no renewal of expired run730. Local bundle preparation alone does not provide authenticated access for Stage A. |
| 3 | Implement dedicated protocol18 Stage A authentication/metadata acceptance. | Explicit read-only transaction and allowlisted metadata SELECTs; zero native dispatcher/RPC, run allocation, service/provider construction or controls. |
| 4 | Explicitly perform Stage B's first native head0 operation and verify the actual finite window. | The native getter allocates/locks and commits; it is outside Stage A. Authenticate `expires_at_us` and `db_now_us` from the validated native descriptor. |
| 5 | Complete factory-shaped seeded/held-state, owner, unknown-outcome and expiry acceptance with a verified closed inverse. | Declare canary data provenance and run; preserve IDs, clocks, capital, fees, RNG, lineage and holdings. No transplant of run730 state. |
| 6 | Recheck the exact new run, owner, remaining deadline and compatible closed rollback, then perform one owner Start. | Preserve all source-age and gap rules, genuine warmup, common evaluation and existing earlier-closing limits. |

The minimum genuine observation/evaluation requirement is 975 minutes. Before
Start, require a positive database-clock remaining window no greater than seven
days, sufficient for those 975 minutes plus the existing 1,020-second recovery/
closing reserve and an explicitly declared alignment margin. The current
preparation validation proves local UTC plus seven days and equal active role/
binding deadlines; it does not by itself prove this remaining-window condition.
The validated Stage B descriptor already exposes the effective minimum of the
role/binding expiry and database time, so no new issuance version is necessary.

Expiry fences admission and is checked again after the native run lock. It is
not a deferred COMMIT deadline, an automatic extension or a guarantee that Stop
has applied during an outage. Preserve truthful pending/operator-required state,
the exact retained Stop, recorded holdings and owner archive reads after expiry.

## Reuse and gaps

The existing `tools/native_session_canary.py` exercises `vn_durability` economic
and relay clients. `tools/paper_controller_canary.py` constructs `paper-v5`.
Changing only a run ID in either tool cannot qualify protocol18. The proposed
dedicated entrypoint is `tools/paper_v18_acceptance.py`; its exact artifact and
shipping/fingerprint policy must be reviewed before adoption. Do not relabel a
later tool-containing image as the measured 143-file `a40ff…` artifact.

Stage A can reuse the reviewed `ProspectiveSQLJournal` connection policy:
fixed Dashboard host, strict TLS/SCRAM/channel binding, private CA handling,
bounded connect/operation/cleanup, no inherited PG configuration or retry.
Extract a single shared connection-options definition only if necessary, with
differential checks of every option and cleanup behavior. Three sequential
samples with an explicit overall bound should not perform native RPCs or use
ordinary `head` as an assumed read-only metadata operation.

Existing offline/native cases provide substantial reusable proof:

- `test_prospective_journal_transport.py`: exact TLS/auth/CA/query pins, original
  commit ownership through cancellation, queued cleanup and poisoned-cleanup
  refusal.
- `test_prospective_service_v18.py`: credential-margin closure, seeded restart,
  old-binding rescue, real missing-minute closure and one-ID lost-reply/terminal
  reconciliation. All 25 cases were independently corroborated in PR130's
  ordinary shard 1, with zero skips.
- `tests/postgres/test_prospective_journal.py`: expiry while waiting for the run
  lock refuses before a write.
- `tests/postgres/test_prospective_closing.py`: Stop fencing, cached Stop at each
  admitted head and new-process use of the retained original clock.
- `tests/postgres/test_paper_v6_operator.py`: expired role closure and refusal
  when the same role name has a different OID.
- `tests/postgres/test_prospective_archive_v6.py`: owner read-only archive access
  after the writer is expired and NOLOGIN.
- `test_paper_v6_api.py` and `test_prospective_configuration.py`: current owner,
  closed-factory, liveness and lazy provider-authorization boundaries.

These cases are not fresh hosted authentication, live provider quality or owner
browser acceptance. Complete the new staged contract on the exact allowed
project before a collecting deployment. No account/portal setup, new provider
key, additional cloud environment, billing change or new gene is identified as
necessary by this source review. A fresh owner login may be needed at the later
owner acceptance step; the immediate gate remains the separately approved
resource trial.
