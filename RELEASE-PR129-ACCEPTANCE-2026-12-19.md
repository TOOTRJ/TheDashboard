# PR129 production release acceptance — December 19, 2026 MST

[PR129](https://github.com/TOOTRJ/TheDashboard/pull/129) is merged and the
[canonical Dashboard](https://the-dashboard-chi.vercel.app) serves the verified
production release. All eight jobs in
[run50558440206](https://github.com/TOOTRJ/TheDashboard/actions/runs/50558440206)
passed at reviewed head `33bca8c158678335e644625bf73f553ba88d0bfa`.
Normal merge `82b34f4db9ab032d3e2243aaf8b378b05683fc17`, completed at
2026-12-20 01:29:38 UTC / December19 18:29:38 MST, has the identical reviewed
tree. No direct push to main or preview deployment was used.

The release preserves the source profiling and closed-worker preparation,
records the interrupted first actual-host trial, prepares the separately
authorized second operator and defines the finite supervised operating plan.
It also fixes CI lock-observation timing and redistributes two whole SQL test
modules without removing occurrences or raising deadlines. The canonical worker
runtime and native protocol are unchanged by this release.

## Exact production verification

The dedicated Vercel profile/CLI guards verified project `the-dashboard` /
`prj_wFUe9k9USVreOQcmQKNWRAVsx5fH`, team
`team_8iNNxiNjrOseD4gdSCHkQEzF` / `orderoftheredjester`, and connected GitHub
repository `TOOTRJ/TheDashboard` / `1141090963` with production branch main.
Deployment `dpl_Gy65mAj4DDne1Xjg1LEEurpSa2pi` is READY, production and normal Git
source, at the exact main merge. Its canonical alias is
`the-dashboard-chi.vercel.app`. Metadata was observed at
2026-12-20 01:31:36 UTC. Build duration was not collected.

All four anonymous read-only boundary checks pass:

| Request | Result |
| --- | --- |
| GET `/login` | 200 HTML |
| GET `/` | 307 to same-origin login |
| GET `/probes` | 307 to same-origin login |
| GET `/api/v1/test?limit=1` | 401 JSON |

These checks do not repeat signed-in owner/archive browser acceptance or inspect
private runtime logs. The dedicated profile remained owned, regular, non-symlink,
single-link mode0600; no default/shared credential fallback was used.

## Separate worker measurement and remaining blocker

The separately approved replacement Railway trial completed its bounded
measurement and **failed the900-second child deadline**. Its durable parent
verdict and all eight output originals are verified. It reached352/423 economic
entries and retained no complete result. The owned child was killed/reaped and
its process group is absent. Highest observed whole-cgroup peak470,597,632B and
post-trial `oom_kill=0` do not establish complete-recovery memory headroom.
The long scheduling pauses and deadline failure require a proof-preserving
responsiveness/efficiency repair before another qualified successor.

Railway remains on the existing stateless closed maintenance deployment
`6de5c84c-e346-4fd8-bbc4-9cb766cc166e`, with the same0.5CPU/effective499,998,720B/
swap-zero profile. Post-trial scope/health checks verify the expected existing
application instance and source. This web release does not deploy a collecting
worker, issue authority, apply a Supabase migration or submit Start.

The finite MVP still needs full recovery and protocol18 hosted acceptance.
Use the existing seven-day preparation format with an exact database-verified
expiry and no extension; that is not a guarantee of seven days of collection.
Continuous checkpoints and rolling retention remain deferred if the finite
contract qualifies. The two EMA genes and all current proof/resource limits
remain unchanged.

[Release receipt](supabase/audits/2026-12-19-pr129-release.json) ·
[Deadline failure](supabase/audits/2026-12-19-paper-hosted-recovery-deadline.json) ·
[Actual diagnostic detail](services/vonneumann/research/paper18-hosted-quota-20261216/HOSTED-ATTEMPT02-NEGATIVE-DIAGNOSTIC.md) ·
[Current todo](TODO.md).
