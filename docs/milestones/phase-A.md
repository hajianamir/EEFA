# Phase A milestone — enforcement programme (auditor Phase A: D1–D15 residuals + N5)

Date: 2026-12-30 · Base: `main` @ `c989412` (v1.7.0) · Suite: **153 passed**
(136 legacy + 17 new) · Compliance gate: 21/22 (D33 fails by design — open
blockers for Phases B–E remain in `docs/BLOCKERS.md`).

## Scope executed (per docs/REMEDIATION_PLAN.md Phase A, approved by user)

### N5/D16 — package split (finance, valuation, carbon, risk)
Each single-file module is now a package with `formulas.py` (pure calc),
`service.py` (entry points), `schemas.py` (strict boundary contracts),
`__init__.py` (public re-exports preserving the old import surface), and
`tests/` (new enforcement tests, wired into pyproject `testpaths`):
- `finance/`: formulas (discounting/IRR/XIRR/debt/depreciation/_LossLedger),
  service (`build_cashflow`), schemas (`FinanceInput` moved here from
  `modules/schemas.py`).
- `valuation/`: formulas (LCOE/bankable/VALCOE/firm/LCOS), service
  (`lcoe_for_technology`), schemas (`LcoeInputs`, `LcosInputs` — now actually
  validating inside `lcoe()`/`lcos()`; legacy `ValueError` guards retained).
- `carbon/`: repository (YAML registry loader — genuine data access),
  formulas (CBDC state machine + MRV), service (`carbon_credits`, now
  boundary-validated by `CarbonCreditsInput`), schemas.
- `risk/`: repository (effective-base resolution), formulas (copula/draws/
  VaR helpers), service (sensitivity/two-way/driver/Monte Carlo), schemas
  (`DistributionSpec` shape gate before semantic validation).
Pure-move validated first: all 136 legacy tests passed unchanged after the
split (golden NPV identical: 4,444,961.09). Two import slips found by tests
(`SCREENING_LABEL`, `DEPRECIATION_METHODS`) fixed; ruff F821 sweep clean.

### D9 — carrier_savings dimensional validation (+ production bug found)
- `build_cashflow` now rejects unknown carrier keys and `unit` mismatches
  against `CARRIER_REGISTRY` canonical units (clear `ValueError` → 422
  envelope; verified live via API). `levelized:<metric>` injected lines remain
  allowed (driver-consistent by construction).
- **Production bug exposed:** `savings.aggregate_savings` emitted
  finance-ready keys `"water"`/`"gas"` (group aliases conflating distinct
  carriers, incl. the explicitly-forbidden generic "water"). Fixed:
  `_finance_key` now returns the carrier id; finance lines are per-carrier.
- Legacy tests updated where they encoded the defective contract:
  `test_phase_a.py::test_d1_measure_capex_later_year` key `"x"`→`"electricity"`;
  `test_carriers.py` alias set → `{"electricity","water_seawater","gas_natural"}`.
  Intent of both tests unchanged.

### D33 — finance cleanups
Removed `if False else` dead branch in MACRS depreciation; removed redundant
first-pass `proj_cfs` computation (placeholder append replaced by zeros filled
in the precise pass). `proj_cfs` itself was **not** dead (auditor claim
refuted in VERIFICATION_REPORT) — the wart was the duplicated computation.

### Dead code removed (wired-or-removed)
`backend/app/modules/schemas.py` shim (zero importers after the move) and
`backend/app/modules/_template.py` (scaffolding stub, imported nowhere).

## Evidence
- Failing-before: D9×2 + D33 tests failed on pre-fix code (3 failed / 14 passed in new suites).
- Full suite after: **153 passed**; ruff clean (gate scope); mypy --strict clean
  (38 files incl. new packages + their tests); import-linter 4/4 KEPT.
- Live smoke (restarted backend): health 1.7.0; golden NPV 4,444,961.09 /
  minDSCR 2.1580460687691394 / balance 0.0; D9 unknown-carrier → HTTP 422 envelope.
- Coverage (lines/branches, package aggregates): finance 91.6/77.2 ✓,
  valuation 95.2/83.3 ✓, carbon 96.4/81.8 ✓, risk 90.0/76.1 ✓,
  carriers 95.4/87.8 ✓. Below bar (Phase D): levelized branches 60.2%
  (lcof/lcoa/lcoex formulas), savings branches 62.5%.

## Deviations recorded
- Legacy defect tests remain centralized in `backend/tests/` (they exercise the
  engine facade); per-package `tests/` hold the enforcement suites. All suites
  run in the gate.
- No per-module `migrations/` or `repository.py` for finance/valuation/risk:
  the DB schema is a single Alembic chain (`backend/alembic`), and these calc
  modules have no persistence of their own (carbon's `repository.py` is the
  registry loader). Auditor's per-module-migrations letter would fragment one
  schema; recorded here as an intentional deviation.
- `modules/schemas.py` deleted rather than kept as a shim (wired-or-removed).

## Gate state
`scripts/check_compliance.py`: 21/22 PASS (expected failure: D33 BLOCKERS —
Phases B–E items still open). Recorded in `logs/test-loop.log`.

**Paused at milestone gate per enforcement sequence — Phase B awaits approval checkpoint.**
