# DATA-02 follow-up: deliver existing quota evidence to the owner

December16,2026 MST. Source/documentation review only. No maintained source,
existing research, private configuration or cloud state was changed. No market
API, RPC, MCP, database, credential, installation or worker operation occurred.
Only public official documentation was requested. This note does not diagnose
the old pilot's gaps or accept an operating/strategy result.

## Recommended first implementation slice

Implement a **status-only signed-quota projection**, including its frontend
decoder and display, before changing capture or admission semantics. The
[December14 plan](../provider-diagnostics-review-20261214/README.md) remains
accurate, but its backend-first slice needs an explicit UI completion boundary.

Current `ProspectiveSourceFeed._response_metrics` keeps only an unsigned decimal
with at most12digits and converts it to a Python number. Negative remaining and
larger valid int64 values become null, although the acquisition parser already
retains and validates signed int64 quota strings. The raw capsule is not lost.
`ProspectivePaperService.status` exposes feed metrics within `warmup`.
`parsePaperV6Status` then discards every source metric, and `PaperV6Dashboard`
renders streak/gap information only. **A backend-only fix will not make the
information visible in this Dashboard.**

Prepare one optional `warmup.diagnostics` object with its own explicit version1,
containing a canonical signed int64 decimal string or null for the most recent
Jupiter remaining value, the actual Price response receipt timestamp as a
bounded decimal string when available, and a fixed process-local/last-attempt
scope label. This is a proposed status contract, not an existing field. Preserve
the current positive-number field for legacy consumers. Retain absence as
unknown. The TS decoder must validate syntax/range before rendering strings;
never pass the int64 value through `Number` or count null as zero. Diagnostics
can be unavailable/incompatible without changing authoritative worker phase,
warmup, native-pending state or control targeting.

Use a label such as “Jupiter requests remaining at the last observed response”
and show observation age. These are process metrics that reset after replacement,
not a durable account balance, current quota guarantee or explanation of a429.
Keep missing diagnostics compatible with older workers. If adding a dashboard
display and backend projection in separate releases, both must accept absence.

## Compatibility boundary

This projection uses existing validated capsule metadata and does not need a
new acquisition/parser policy, transport policy, packet/capsule format, native
schema, source recipe or economic protocol. Keep original serialized fixtures,
policy IDs, wire/hash expectations and evidence clocks byte-identical. Give the
optional status object its own revision; do not relabel native protocol18 or
raise response/resource/retention limits. Measure the small status byte addition.
Any worker source change has a new runtime fingerprint and must follow the
ordinary reviewed worker release path **after** the frozen recovery experiment;
it must not silently change that experiment's source identity.

Adding `x-api-gateway-request-id` is a separate forward capture contract. The
current metadata key sets and policies are strict, and the packet diagnostic bag
is not independently schema-validated. New captured headers require explicit
policy/format dispatch or a reviewed original-hash-bound sidecar, privacy/echo
validation, byte charging and replay support. Preserve old decoders and failures.
Do not append a header to the old capsule schema or reinterpret old packets.

Documented null/omitted references are another distinct forward semantic change.
Keep missing mint, null block reference, missing/invalid reference, RPC result
null, RPC error, stale source and invalid clocks separate. Legal unavailability
still supplies no admissible time/mark. Do not expand the expiry-only
`SampleUnavailable` meanings in place, invent a receipt-derived source time,
change `completed`, release an uncertain original-write latch or add retries.

## Offline acceptance for the first slice

- Real synthetic capsules with absent,0,-1,int64 minimum/maximum and ordinary
  positive remaining values project the expected exact decimal strings. Invalid
  signs, negative zero, leading zeros, whitespace, booleans, floats and overflow
  refuse in the explicitly selected diagnostic parser.
- The legacy positive-number field and old status fixtures retain their current
  behavior; a missing diagnostics object remains supported. Unknown diagnostic
  revisions or malformed optional diagnostics cannot authorize Start, advance
  warmup or alter the worker's pending/terminal interpretation.
- TS fixtures cover values beyond safe JS integers without rounding, nullable
  values, stale observations, process replacement and truthful display labels.
  Validate object byte/key/string bounds before conversion or rendering.
- Same original capsule/packet fixtures retain their exact bytes, hashes and
  policy IDs. No new provider request occurs to obtain a display metric. Existing
  same-ID native-retention and recipe reconciliation tests continue passing.
- No key, authenticated RPC URL, arbitrary response header/body or exception text
  enters status or rendered diagnostics. Quota values do not affect admission,
  backoff, future request timing or evolution in this display slice.

## Official contracts rechecked

Jupiter documents a60-second sliding window shared per organisation, signed
remaining values, and reset as an absolute Unix-second time at which one slot
opens. Headers may be absent, including custom-policy successful responses.
Consequently one historical response is not present organisation capacity.
[Rate limits](https://developers.jup.ag/docs/portal/rate-limits.md).

Jupiter documents `x-api-gateway-request-id` for correlation with team logs.
Treat its content as untrusted opaque metadata; the docs do not give UUID syntax
or a safe application length. Their raw response-body logging example is not
appropriate for this project's privacy boundary.
[Response codes](https://developers.jup.ag/docs/portal/responses.md).

Price V3 uses a last-swap-derived reference; an unpriced mint is omitted rather
than represented by a null token entry. Its token creation timestamp is not
source freshness. None of this guarantees a new block on every HTTP poll.
[Price API](https://developers.jup.ag/docs/price/index.md).

Solana specifies estimated block production time, null for an unknown time and
an error for an unavailable block. Helius describes the same method as estimated
production time. No unavailable response can be replaced with local receipt time.
[Solana getBlockTime](https://solana.com/developers/docs/rpc/http/getblocktime),
[Helius getBlockTime](https://www.helius.dev/docs/api-reference/rpc/http/getblocktime).

The public Price YAML still has3155bytes and SHA256
`e914705e100c9d458cc4ac0814190fb6da696c83194b65a66caa5447afa40ca8`,
identical to the December14 documentation receipt. The web reader could not
render it; one bounded, unauthenticated direct documentation GET confirmed it.
No downloaded artifact was stored. No new tool/MCP/skill is needed for this slice.

## Source identities

The four provider/feed files retain the exact December14 hashes recorded in
that plan. Additional reviewed sources:

| Source | SHA256 |
| --- | --- |
| `server/prospective_service.py` | `cc49474f2896133929aed9816006fd3075f7fbb26099b4a2ed6f3498d1884bbf` |
| `src/lib/probes/paper-v6-api.ts` | `aa2f969465238f690100c95a00c579515eaa6a7e26af9434c9cf50342cfacf58` |
| `src/components/probes/PaperV6Dashboard.tsx` | `49666952f1971d58c885149f0224377c3e83c741cfc96beca1d12c493540c0cf` |

The first path is relative to `services/vonneumann/vonneumann`; the frontend
paths are repository-relative. Existing suites were inspected, not executed by
this research-only lane. Proposed assertions above are acceptance requirements,
not passing implementation tests. Request-ID coverage, null prevalence, actual
error distributions and repeated-reference episode durations remain unmeasured.
