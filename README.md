# The Dashboard

The Dashboard is a Next.js application with an evolutionary paper-trading worker
and a Nestegg retirement calculator. The repository is still undergoing its
correctness and reliability audit. Read [AGENTS.md](AGENTS.md) before operating
cloud tools: another project uses the same local and cloud accounts.

## Nestegg (retirement calculator)

The feature at `/nestegg` is documented in [README-NESTEGG.md](README-NESTEGG.md).
Its remaining financial-model, export-quality and broader audit items are listed
in [TODO.md](TODO.md). Completed account/session privacy repairs retain their
accepted scope; existing financial outputs are not independently accepted
projections.

## Current implementation status — December 2, 2026

Vercel hosts the authenticated dashboard, Supabase stores application data and
the paper ledger, and Railway hosts the Python worker. PR122 is merged and its
eight exact-head CI jobs pass. The reviewed and merged implementation trees match;
the later documentation-only PR124 production deployment is verified READY from
merge `3c40f44e…` on the canonical alias. Protocol 18 is installed with base 16/forward 17
preserved. Native accounting now includes an installed 3-MiB terminal partition
and a fitting conditional Stop at each admitted economic head; the former
private reservation proposal is superseded.

The new Railway paper deployment passed idle/source/configuration acceptance,
nine public HTTPS checks and two 60-second startup resource samples. It uses one
0.5-vCPU/500,000,000-byte replica. The owner Start→sample→Stop canary and deliberate
same-deployment stopped pre-seed recovery are accepted: 3 sources/3 marks,
2 controls, head 0, 47,874 accounted bytes and unchanged originals/configuration.
Public-parser replay corroborates 2 observed warmup minutes. UI progress and the
refreshed stopped/no-error view are user-reported; start Worker phase and HTTP
responses were not captured for that canary. The qualifying baseline was saved
while stopped; seeded/held-state recovery remains open.

**Supervised warmup is active at the December 2, 22:11:25 UTC checkpoint.** New
native Start sequence 9 was accepted at 21:59:35 UTC (14:59:35 MST). The user
reported warming up, 6 of 915; independent replay later found 13 observed minutes,
24 rolling marks, 27 retained sources/mark recipes including three canary
originals, head 0/open and 419,074 accounted bytes, with no gap, new Stop,
economic entries or rejections. HTTP status/browser request ID were not captured.
User-requested hourly read-only monitoring is limited to 20 checks, stays quiet
during normal warmup and stops on qualification/problem without worker controls.

The retired expired login is closed and prior history is retained. The fresh
finite pilot login expires **December 8, 2026 at 07:22:01 UTC** (00:22:01 MST),
with no automatic renewal. [Current release evidence](RELEASE-PR122-ACCEPTANCE-2026-12-01.md).

The prospective two-EMA model still needs 915 complete qualifying warmup minutes
plus a full 60-minute evaluation (at least 975 minutes/16h15m, plus alignment/gaps),
then actual replacement and the following generation. The elapsed lower bound
from this Start is December 3 at 07:14:35 MST; it is not a completion forecast.
The 1,024 recovery-entry limit counts economic journal entries, not warmup source samples;
actual full-window production fit at the intended 30-second cadence is unproved.
No production qualification, profitability or unattended continuity is claimed.
Fast checkpoint/source-cache work remains unshipped research; this release uses
bounded verified replay of original evidence.

This personal app uses one production Supabase database and one Vercel project.
Reviewed pull requests and offline checks precede merges; only `main` deploys to
Vercel production. Branch previews remain disabled. Railway releases separately
target the pinned Dashboard worker. Private worker credentials remain in that
service; browser variables never carry them. Other projects, shared profiles and
account-wide billing remain outside this release.

See [TODO.md](TODO.md) for the current ordered checklist,
[MVP-READINESS.md](MVP-READINESS.md) for acceptance details,
[CONFIGURATION-PREFLIGHT.md](CONFIGURATION-PREFLIGHT.md) for exact target evidence,
and [RAILWAY-SETUP.md](RAILWAY-SETUP.md) for worker configuration. Data/cost
research and the broader dashboard audit can proceed while genuine qualifying
time elapses. Live funding, signing, swaps and activation require separate
authorization.

## Getting Started

Use Node.js 24, as selected by `package.json`, and the checked-in npm lock. Keep
runtime selection local; do not globally upgrade or change shared CLI profiles.

For the frontend, check port 3000 before starting a process and track only the
process you start:

```bash
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

Routes are under `src/app`. Private environment files and `ssl/` are ignored.
Use explicit project-specific configuration from the preflight report; a local
`.env` does not configure Railway or Vercel. Local development uses the same authorized production database; use offline
fixtures for destructive or synthetic integration tests. Automatic branch previews
are disabled by the production-only deployment policy. Do not copy worker/admin secrets into browser variables.

The Python worker targets Python 3.12 and hash-locked dependencies in
`services/vonneumann/requirements.txt` and `requirements-dev.txt`. Use a dedicated
virtual environment outside the source checkout; the worker tests must not load
private dotenv settings. [Offline research](services/vonneumann/OFFLINE-RESEARCH.md)
and the [isolated PostgreSQL harness](services/vonneumann/tests/postgres/README.md)
document reproducible local work. Starting a local process or decoding a
checkpoint does not grant a hosted lease or permission to trade.

## Verification and remaining acceptance

The frontend's local checks are:

```bash
npm run test:frontend
npm run typecheck
npm run lint
npm run check:advisories
npm run check:build
```

A build needs explicit Supabase client **and server** configuration because API
modules construct the server client during page-data collection. `check:build`
copies only tracked frontend/build inputs into a new owned temporary directory,
installs the lock without lifecycle scripts and builds with fixed fake keys and
the reserved `dashboard-ci.invalid` URL. It excludes private environment files,
cloud/agent configuration and existing dependencies/build outputs. New frontend
source must be staged before this tracked-input check. The checkout's `.next`
and other-agent files remain untouched.

Run Python tests with `PYTHON_DOTENV_DISABLED=1` and
`PYTHONPATH=services/vonneumann` in the isolated worker environment. From this
repository root, use that environment's Python executable:

```bash
/path/to/dashboard-worker-venv/bin/python scripts/check-worker.py offline
/path/to/dashboard-worker-venv/bin/python scripts/check-ci.py
```

The worker wrapper requires the hash-locked CPython 3.12.14 environment and
sanitizes its own child before discovering worker and helper tests. Ordinary
offline regressions report SQL skips rather than claiming integration acceptance.
Real PostgreSQL cases require the reviewed native wheel bundle and `scripts/check-worker.py postgres
--allow-isolated-postgres` and the reviewed owned fixture setup. Their passing
results establish the tested scope, not hosted source, COMMIT, quota or latency
acceptance. [CI gates and isolation](CI-VERIFICATION.md) document the three
independent verification gates, eight required jobs and their first-run acceptance requirement. Actual browser
acceptance and broader audit closeout remain separate QA work.

## Release boundaries

Use `codex/` branches and reviewed pull requests to `TOOTRJ/TheDashboard` through
the repository's scoped GitHub helper. Reverify exact GitHub, Vercel, Supabase and
Railway identities before consequential operations. Use only the dedicated
Dashboard Vercel profile; retain the other agent's credentials, tools and processes.

A dashboard Git deployment does not deploy or activate the Python worker.
The next production gate is native closing/terminal reserve and exact capacity
accounting, followed by a reviewed supervised observation window, real v6
replacement and seeded-model recovery. Gap succession, checkpoint/retention and
finite renewal complete unattended continuity later. Prepare forward migration
verification and a closed compatible rollback before any authorized installation.
Gene expansion, optimizer changes and real execution follow their separate
research and authorization gates. Historical laboratory plans do not supersede
[the active TODO](TODO.md#active-production-paper-plan--november-17-2026).
