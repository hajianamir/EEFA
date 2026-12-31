# Phase B milestone — enforcement programme (auditor Phase B: D20/D21 residuals, F2–F5)

Date: 2026-12-30 · Base: `arena/f3e245a4-eefa` @ `53d973d` (post-Phase-A) ·
Suite: **160 passed** (153 prior + 7 new in `backend/tests/test_phase_b_enforcement.py`) ·
Compliance gate: **22/23** (exit 1 solely D33 — open blockers for Phases C–E
remain in `docs/BLOCKERS.md`, by design).

## Scope executed (per docs/REMEDIATION_PLAN.md Phase B, approved by user)

### D21 — router split (composition root)
`backend/app/main.py` reduced to a composition root (settings/logging,
middleware, lifespan, router mounting). Routes grouped under
`backend/app/routers/`:
- `system.py` (health/ready/login/me/registries), `calc.py` (all `/api/*`
  calculators), `projects.py`, `reports.py`, `carriers.py` (Addendum A),
  `levelized.py` (Addendum B), `schemas.py` (request models),
  `deps.py` (JWT-derived `actor_name()`, `require_role`, `emit`).
- New import-linter contract: routers must not depend on `app.main`.

### D20/D11 — strict HTTP-boundary schemas; F5 — silent defaults removed
New strict request models in `routers/schemas.py` (`extra="forbid"`):
`CashflowIn`, `LcoeIn`, `ValcoeIn`, `FirmIn`, `LcosIn`, `CarbonIn`, `CbdcIn`,
`MonteCarloIn`, `SensitivityIn`. All nine calc endpoints rewired to them.
- `/api/lcoe` now **requires** `technology` (was silently defaulting to
  `solar_pv`) and rejects unknown/typo keys with 422.
- `CashflowIn` requires `technology`; typo keys rejected by strict
  `FinanceInput` (already true pre-fix — regression-guarded by test).
- Defaults that remain (discount_rate 0.07, carbon_price_t 0.0) are explicit
  model fields with documented provenance, not silent fallbacks.

### F3 — Monte-Carlo correlations forwarding
`/api/monte-carlo` now forwards `correlations` to the engine and echoes
`correlations_used` in the response (was silently dropped). Live proof:
`correlations_used = {'capex_usd_kw|electricity_price_usd_mwh': 0.9}`.

### F4 — dead actor-header params removed (corrected finding)
Audit recon proved there was **no functional spoof**: `repositories._actor()`
re-derives the actor from JWT claims whenever authenticated. The residue was
vestigial `x_actor`/`x_user_role` header parameters on several routes; these
are removed in the split (`deps.actor_name()` reads JWT claims only). The
pre-existing spoof test is retained as an invariant guard.

### check_wired.py — wired-or-removed enforcement
`scripts/check_wired.py` builds the static import graph of `backend/app`
and fails listing any module unreachable from `app.main`/`app.cli` (test dirs
excluded). Wired into the compliance gate (`D-wired`). One checker bug found
and fixed during bring-up (relative-import base for package `__init__`).

### F2 — dependency declarations
`backend/pyproject.toml` now declares `pyyaml` (runtime) and dev extras
`mypy`, `jsonschema`, `types-PyYAML`. `backend/requirements.lock` regenerated
from the project venv (85 pins; dev-only gate tools excluded, documented).

## Evidence
- Pre-fix (new suite, before changes): **5 failed / 2 passed** — failures were
  the intended defects (correlations dropped, LCOE technology default, LCOE/
  carbon typo keys accepted, `check_wired` absent); passes were the actor
  invariant guard and the already-strict cashflow schema.
- Post-fix: **160 passed** full suite; ruff F/E9 clean; mypy --strict clean
  over core + calculation packages + new `routers/schemas.py`/`deps.py`;
  import-linter 4 contracts kept (+1 new); bandit 0 findings.
- Live smoke (restarted backend): `/api/health` → 1.7.0; Monte-Carlo
  correlations echoed; LCOE typo key → 422; LCOE missing technology → 422;
  valid LCOE → 200. Goldens unchanged (NPV 4444961.09, minDSCR 2.1580460687691394).

## Deferred (recorded, not waived)
- Legacy router handler bodies (pre-split `main.py` code) are not yet under
  mypy --strict (133 pre-existing findings, mostly `no-untyped-def`); the two
  *new* router files are strict-clean. Full router typing → Phase D.
- `full_strict` branch-coverage shortfalls in levelized/savings → Phase D.
- `.github/workflows/` CI → Phase D (D33 still fails by design until then).
