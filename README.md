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

## Current implementation status — 2026-11-20

Vercel hosts the authenticated dashboard, Supabase stores application data and the
paper ledger, and Railway hosts the Python worker. PR121's reviewed reliability
and finite-renewal code is merged and deployed; all eight exact-head CI jobs pass.
The replacement run passed the actual owner Start/Stop/provider-original canary
and a same-image stopped-source restart. Its retained prefix is 2 sources, 1 mark,
2 controls, head 0, and no economic entries. The old stopped run and its history
are preserved; its exact retired database login is now closed.

**Continuous collection remains stopped pending native closing/Stop capacity
reservation and its acceptance tests.** The representative seeded planning scenario
is 58.40 MiB/hour at ideal 20-second intervals; the current cap does not reserve
terminal work. A private 3 MiB proposal is not installed or fully proved. After
that gate, the prospective two-EMA model needs 915 complete qualifying warmup
minutes plus a full 60-minute evaluation before the first replacement. No
production v6 evaluation, replacement, profitability or unattended acceptance is
claimed. [Release evidence](RELEASE-PR121-ACCEPTANCE-2026-11-20.md).

This personal app uses one production Supabase database and one Vercel project.
Reviewed pull requests and offline checks precede merges; only `main` deploys to
Vercel production. Branch previews are disabled. Railway releases separately
target the pinned Dashboard worker. Private worker credentials remain in that
service; browser variables never carry them. The finite pilot role expires
November 27, 2026 at 20:51:42.328016 UTC and has no automatic renewal.

See [TODO.md](TODO.md) for the active ordered checklist,
[MVP-READINESS.md](MVP-READINESS.md) for acceptance details,
[CONFIGURATION-PREFLIGHT.md](CONFIGURATION-PREFLIGHT.md) for target/release evidence,
and [RAILWAY-SETUP.md](RAILWAY-SETUP.md) for worker configuration. Data/cost research
and the broader dashboard audit can proceed alongside the capacity gate.
Live funding, signing, swaps and activation require separate authorization.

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
