# Public bootstrap composition result — December 19, 2026

The single reviewed local attempt completed with all eight exact-proof checks true. The owned child exited normally with code 0, was reaped, and its process group was absent; no kill or automatic retry was needed. The final result passed an independent typed schema/order review, the before/after source pins matched the current checkout, and no second measurement was run. The machine-readable selected metadata is in `SUMMARY.json`.

This result covers the public synthetic **915 marks, 915 packet originals plus one causal seal (916 source originals), 917 recipes, eight accounts, one bootstrap entry and zero held positions** described in the frozen plan. The same actual `SourceRecipeReader` served the restored feed and replayed economic entry. Exact original entry, head, state, history, source history and source series bytes matched; shared-reader identity and the final retained-cache bound passed. The economic reference was generated synchronously from the same candidate, with separately fixed released source goldens. It does not replace the independent released 39-entry held-position correctness test.

| Stage | Wall seconds | CPU seconds | Heartbeat ticks | Maximum scheduler gap | Lag above 10 ms period |
| --- | ---: | ---: | ---: | ---: | ---: |
| Setup and synchronous reference | 8.445762 | 8.050539 | Not measured | Not measured | Not measured |
| Actual source store and feed restoration | 30.914628 | 16.429336 | 2,837 | 24.418500 ms | 14.418500 ms |
| Actual original parser and bootstrap replay | 2.494456 | 1.591508 | 228 | 33.714750 ms | 23.714750 ms |

Parent elapsed time, including process startup, setup/reference, recovery, shutdown, source recheck and cleanup, was **42.719007 seconds** within the 180-second parent bound. The child's cooperative checks retained the 175-second deadline. The heartbeat included the initial and final tails of each measured phase; these are local observed maxima, not a hard latency guarantee or a comparison against an old whole-pilot stall.

One unchanged default RecoveryBudget covered source restoration, original parsing and economic replay. Its elapsed time was **33.414624 seconds**; it counted **12,669,812 fetched original bytes, 961 pages and one replay attempt**, with no limit reason. Setup/reference was excluded from that budget and remained inside the overall parent and child deadlines. Source/store reads owned their accounting; the single in-memory economic original was charged once. These in-memory adapter counts are not measurements of production database pagination or network latency.

Whole-child peak RSS was **115,245,056 bytes** on macOS, including setup/reference allocations. It is not a recovery-only allocation delta or a projection of Linux/Railway memory. The source reader held 917 derived artifacts at the source-phase boundary, then retained two after bootstrap. The final bounded-cache assertion therefore does **not** mean that at most three artifacts existed during cold source restoration.

The frozen runtime fingerprint was `a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e` over 143 worker source files and 2,162,536 bytes. The original frozen script, pure guards and plan remained unchanged:

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| `profile.py` | 22,483 | `712dac5de30db0df165f0ef6700e276e0dd094125e120358925ddb43d5e76e68` |
| `test_profile.py` | 10,004 | `54bf60b74390a29bef09612cb5756e4c9123fb0872417c0b2d3868bbc60ac484` |
| `README.md` | 7,669 | `357dec31cfd6525b850223ca76dc65f25cf99f907e7c79f88a8e512935bacf19` |
| Exclusive attempt receipt | 1,772 | `dd4229332802e71ccc04cf13f6a4b9771fa9f08134d4417c1ceefeb301402e77` |
| Final result receipt | 4,876 | `35de9f636aa66491b55b62f07a7a270238110600a03f3bf253938d7568c1a76b` |

The two complete metadata receipts remain in the task-owned `/private/tmp/dashboard-cooperative-bootstrap-profile-20261219-attempt01` directory. `SUMMARY.json` includes the exact candidate/source-support pins, limits, cleanup verdict and selected phase metadata; it contains no capsule bodies, state dictionary, credentials or private pilot originals. The public old profiler and its old source manifest were preserved.

The separate pure supervisor/schema/heartbeat guard suite passed **11 tests in 0.029 seconds** before this attempt. It created no fixture, started no process, and changed no worker source.

This successful bootstrap composition is evidence that these actual shared recovery paths yield to the scheduler while preserving this public fixture's exact results. It does **not** qualify native authentication, a full service recovery, any held-position or Stop behavior, the retained 423-entry pilot, Railway's CPU/RAM quota, the cumulative 900-second hosted acceptance requirement, profitable evolution, live trading, or a fresh production Start. The failed hosted trial remains separate negative evidence. A later target trial requires its own reviewed exact-source plan and authorization; these local timings must not be extrapolated to it.
