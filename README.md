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

## Current implementation status — December 14, 2026

Vercel hosts the authenticated dashboard, Supabase stores application data and the
paper ledger, and Railway hosts the Python worker. PR122's maintained protocol 18
implementation passed its eight-job acceptance. PR126's reviewed tree passed all
eight jobs and was independently verified on the exact Vercel production project.

**The first production evolution milestone is verified.** Full original-byte
forensic replay reproduced all 423 economic entries: eight candidates completed
one common 60-minute evaluation, selection produced eight offspring, and the
following generation committed an evaluating decision. The source and model still
use only the two integer EMA genes. [Postmortem](PAPER-PILOT-POSTMORTEM-2026-12-09.md) ·
[Safe acceptance receipt](supabase/audits/2026-12-09-paper-pilot-replay.json).

**The finite paper run is now closed.** It stopped on December 3 at 09:18 MST under
its recovery safety checks; its authorization expired December 8. All original
history, eight accounts and two open paper positions remain retained. A healthy
Railway process is not a collecting run. The previous hourly monitor ended on a
December 2 source-gap problem. No successor run or automatic restart is active.

The gap came from 36 complete samples with old source-reference times plus one
separate failed attempt; later coverage reached 1,037 consecutive eligible minutes.
The native ledger reached its planned full-replay headroom cutoff. The recent
source-minute counter is not cumulative saved observations or evidence of a
reseed. The dashboard update clarifies those units and the recovery-close message.

An independent owner archive reader and view now have local native/compiled
browser acceptance, including expired writers, retained positions, ancestry,
retirement transfers and cancellation. Its guarded migration and actual owner
production acceptance remain separate release gates.
[Archive contract](PAPER-OWNER-ARCHIVE-2026-12-14.md).

The local source-only checkpoint repair measured a 328.8-MB fresh decoder peak,
compared with the separate earlier 564.0-MB experiment. It remains unshipped:
portable source packaging, joined recovery and actual target-quota operation are
not accepted by that result. It does not change the retained-prefix cutoff.
Dedicated provider replacements and user-confirmed old-key retirement are
complete. Continuous operation, hosted seeded/held recovery, resource/cost tails
and empirical strategy edge remain open. Scenario fills are uncalibrated; no
profitability or live execution acceptance is claimed.

This personal app uses one production Supabase database and one Vercel project.
Reviewed pull requests and offline checks precede merges; only `main` deploys to
Vercel production. Branch previews remain disabled. Railway has no linked Git
source and releases separately to the pinned Dashboard service. Its 0.5-vCPU/
500,000,000-byte replica and NEVER restart policy remain unchanged. Other projects,
shared profiles and account-wide billing remain outside this release.

See [TODO.md](TODO.md) for the current dependency order,
[MVP-READINESS.md](MVP-READINESS.md) for acceptance limits,
[CONFIGURATION-PREFLIGHT.md](CONFIGURATION-PREFLIGHT.md) for exact target evidence,
and [RAILWAY-SETUP.md](RAILWAY-SETUP.md) for worker configuration. Live funding,
signing, swaps and activation require separate authorization.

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
