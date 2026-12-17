# Semver advisory repair — December 16, 2026

PR128's first CI run49971347022 stopped at the dependency advisory gate. A new
[reviewed advisory](https://github.com/advisories/GHSA-rfgr-cjwv-66j6), published
December15, covers synchronous range-parsing denial of service in semver.
The official fixes are [6.3.2](https://github.com/npm/node-semver/releases/tag/v6.3.2)
and [7.8.6](https://github.com/npm/node-semver/releases/tag/v7.8.6). No exploitation
of this Dashboard application is claimed.

The repair changes only version, official tarball URL and SHA512 integrity at
four existing lockfile nodes: root6.3.1→6.3.2, TypeScript-ESTree7.8.5→7.8.6,
is-bun-module7.7.3→7.8.6 and optional-production sharp7.8.5→7.8.6. All seven parent
ranges remain satisfied. Package manifests, paths, dependency/engine/optional
metadata, existing overrides and advisory policy remain unchanged. Unrelated
Next/SWC libc metadata changes proposed by npm were excluded.

Independent structural/range review passes. A clean isolated npm ci with
lifecycle scripts disabled preserves the reviewed lock hash and passes both
full and production advisory gates: zero findings and zero exceptions. The
new exact-head eight-job CI, ordinary frontend checks and production deployment
acceptance remain release gates; the failed first run is preserved as evidence.
The worker recovery gate remains failed and requires its separate repair.
