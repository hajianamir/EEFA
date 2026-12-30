# EEFA Remediation Plan — closing the verified residue

Date: 2026-12-30 · Source: `docs/VERIFICATION_REPORT.md` (19 FIXED, 15 PARTIALLY
FIXED, 1 NOT FIXED, F1–F8). **Status: PAUSED FOR APPROVAL** (enforcement
sequence step 4). No code changes until approved. Phase letters follow the
auditor's sequence (A: financial core + N5 · B: backend · C: frontend ·
D: compliance/CI · E: defensibility), not the earlier internal phase naming.

Global rules (auditor §4.1/§7): wired-or-removed (dead code rejected by
`scripts/check_wired.py`), claim-or-delete, evidence-or-reject (a defect closes
only with a test that fails before the fix + full-suite re-run + log line in
`logs/test-loop.log`), milestone report + pause after each phase, every commit
message carries the defect ID, CHANGELOG entry per fix with commit hash.

---

## Phase A — Financial core residuals (D9, D33-part, N5, F6-part)

| Item | Exact change | Proving test (must fail before, pass after) |
|---|---|---|
| N5/D16 package split | Convert `modules/finance.py` → `modules/finance/{__init__,formulas,schemas,service}.py`, same for `valuation/`, `carbon/`, `risk/`; move defect tests into per-package `tests/` (keep `backend/tests` green via re-export); `engine.py` facade re-exports from packages (drop `import *`); keep import-linter contracts green; behavior byte-identical (golden NPV 4,444,961.09 unchanged) | Existing 136 tests pass unchanged + new `tests/test_wiring_packages.py` asserting package layout + `engine.build_cashflow is finance.service.build_cashflow` identity |
| D9 carrier_savings validation | In `finance.build_cashflow`: validate each `carrier_savings` key ∈ `CARRIER_REGISTRY`; require `unit` field matching carrier canonical unit when supplied; unknown carrier → `ValueError` (422 envelope) | `test_d9_unknown_carrier_key_rejected`, `test_d9_unit_mismatch_rejected` (both fail today: unknown key silently accepted) |
| D33 finance cleanups | Remove `if False else` (`finance.py:327`); delete redundant first-pass `proj_cfs` loop + `*0 placeholder`; replace NameError band-aid with initialized `draws_by/fees_by` | Golden tests unchanged (NPV/IRR/balance identical); ruff clean; grep-empty for `if False` |
| F6 (finance/valuation/risk coverage) | Add branch tests: valuation firming-model path + capacity_value guards; risk triangular/uniform/lognormal draws, copula PSD failure, two-way/driver edge cases; finance MACRS/declining/bonus paths | Coverage on `modules/{finance,valuation,risk,carbon}` ≥85% lines / ≥75% branches measured and gated (see Phase D gate tightening) |

Milestone A exit: full suite green, goldens unchanged, coverage targets for
finance/valuation/risk/carbon met, `docs/milestones/phase-A-enforcement.md`.

## Phase B — Backend hardening residuals (D10, D20, D21, D19-residual, F2, F3, F4, F5)

| Item | Exact change | Proving test |
|---|---|---|
| D21/D20 routers + schemas | Split `main.py` (829 lines) into `app/routers/{calc,projects,reports,carriers,levelized,governance}.py` + thin composition root; `CalcIn` replaced by per-endpoint Pydantic request models (strict, unit-aware) for cashflow/lcoe/valcoe/monte-carlo/sensitivity; response models for health/login/project | API contract tests: unknown key → 422 envelope on every calc endpoint; OpenAPI snapshot test; existing probe (gate) green |
| F4 actor integrity | Remove all `x_user_role`/`x_actor` header params from routes; audit actor always from JWT claims (`_actor_name()`), delete header fallbacks | `test_d19_actor_header_spoof_rejected` (forged x-actor does not appear in audit rows) — fails today on carrier aggregate/export |
| F3 correlations forwarding | `/api/monte-carlo` accepts `correlations` and forwards to `risk.monte_carlo` | `test_d13_api_correlations_forwarded` (seeded correlated run via API differs from independent — deterministic assertion on `correlations_used`) |
| F5 silent technology default | `/api/lcoe|valcoe|firm-lcoe` require explicit `technology` (422 when absent) | `test_d11_lcoe_requires_technology` |
| F2 undeclared deps | Add `pyyaml>=6` to runtime deps; `mypy`, `jsonschema`, `types-PyYAML` to dev extras; regenerate `requirements.lock`; verify clean-venv install path (`pip install -e backend[dev]` → gate imports OK) | `test_d32_clean_env_imports` (subprocess: fresh venv, import app + run gate `--skip-gates` registry checks) — or CI-based proof in Phase D |
| check_wired.py | New `scripts/check_wired.py`: AST-import graph over `backend/app` asserting every `core/*`, `repositories`, `outbox`, every `modules/*` package is reachable from `app.main` import graph; fail listing orphans. Wire into compliance gate | `test_check_wired_detects_orphan` (temp package injected → checker exits 1; real tree exits 0) |
| D18 live-PG evidence | CI service-container PostgreSQL job (Phase D) runs alembic + smoke vs real PG | CI job green (artifact log) |

Milestone B exit: routers split, strict boundary schemas, check_wired in gate,
`docs/milestones/phase-B-enforcement.md`.

## Phase C — Frontend residuals (D23-rest, D24-rest, D25, D28-execution)

**Decision required (Q2):** Clerk/Auth.js adoption vs formal deviation.
Recommendation: **deviation** — EEFA is an offline single-machine Windows app;
Clerk is an external SaaS (account, network, vendor lock-in) and contradicts
`start.bat` offline-first design. Record deviation in STANDARDS + CLAIMS_MATRIX
(JWT+PBKDF2+RBAC implemented instead), delete any mandate language. If the
approver insists on Auth.js (self-hostable), scope it as a separate workstream.

| Item | Exact change | Proving test |
|---|---|---|
| ESLint/Prettier (D23) | Add eslint (flat config, next/core-web-vitals + typescript) + prettier; `lint` script; remove/replace 10 inert `eslint-disable` comments (F8) | `npm run lint` exit 0 in gate/CI |
| D24 aria-invalid | `NumField` gains `error?` prop → `aria-invalid`, `aria-describedby` includes error id, `role="alert"` per-field summary | Playwright test asserting attributes (CI) + unit render test |
| D25 NaN guards | `NumField.onChange`: empty/invalid → `0` with `aria-invalid` until valid; never propagate NaN | Component test: clearing field yields 0, not NaN; submit validation error shown |
| D26 nit | `ResultTable` empty-state row ("No data") | Render test |
| npm scripts | Add `test` (= `e2e`), `lint`; keep `e2e` alias | `npm run test` executes spec in CI |
| D28 execution | Playwright+axe run in CI (Phase D workflow) producing zero-violation evidence + screenshots artifact (N6) | CI axe job green; screenshots in artifacts |

Milestone C exit: lint/typecheck/e2e green locally-except-browser (CI proves
browser), `docs/milestones/phase-C-enforcement.md`.

## Phase D — Compliance/CI completion (D29-rest, D30-direction, D31, D32, N2, N6, N7, F1, F6, F7)

| Item | Exact change | Proving test |
|---|---|---|
| ci.yml (D31/D32/N6) | `.github/workflows/ci.yml`: ubuntu job — pip install lockfile+dev, ruff, mypy --strict, bandit, pip-audit, pytest+coverage gate, import-linter, check_wired, check_compliance, npm ci/lint/typecheck/build, Playwright install + `npm run test` (axe), upload screenshots/logs artifacts; windows-latest job — run `start.bat`, wait health, curl smoke, upload `logs/bootstrap.log` (DoD #9 evidence) | Workflow green on the PR (this is the evidence; no local equivalent can substitute) |
| Coverage bar (F6/D31) | Raise gate: fail_under per calc modules ≥85% lines / ≥75% branches (separate coverage config/report for `app/modules/{finance,valuation,risk,carbon,carriers,levelized,savings}`); add missing tests (levelized formulas lcof/lcoa/lcoex edge paths first) | Gate check fails at current 37–79% hotspots, passes after tests |
| check_compliance++ (D32) | Parse `COMPLIANCE_REPORT.md` D-rows → referenced test names must exist (`def test_…` grep/AST) and pass; add check_wired + coverage-bar checks; require phase-E milestone doc (F7) | `test_d32_gate_rejects_phantom_test_reference` (fixture report with fake test → exit 1) |
| Claims hygiene (N2/F1) | README: qualify WCAG line (pending axe execution→ then unqualify only with CI evidence), remove/justify "Production-grade"; rename/alias `CLAIMS_MATRIX.md` → also publish as `docs/STANDARDS_CLAIMS_MATRIX.md` (symlink not possible in git — duplicate with parity test, or rename + update references); COMPLIANCE_REPORT rows updated to enforcement verdicts | Gate claims check (extended) green; grep-proof no unqualified WCAG claim while row 13 PARTIAL |
| D29/D30 UI sources | Add `/help/assumptions` registry page rendering YAML citations (standard/edition/locator/retrieved/status) from the API; reports include citation appendix (not raw JSON only) | E2E/axe test visits page; API test asserts citation fields |
| N7 changelog | Append enforcement entries per fix with defect ID **and commit hash** | Gate grep check |
| F1 | Fix README WCAG line (the lost Phase E edit) — claim-or-delete per above | grep-proof |

Milestone D exit: CI green incl. Playwright + Windows job evidence,
`docs/milestones/phase-D-enforcement.md`.

## Phase E — Defensibility verification (auditor §4.2 Phase E + DoD #10)

For each UI-producible calculation, scripted end-to-end proofs:
1. **Traceability** — saved scenario → stored inputs → recompute equals displayed result (API test per module family).
2. **Source visibility** — every default rendered with citation (registry page + export sheets; test asserts no default lacks `source`).
3. **Reproducibility** — scenario ID round-trip (GET scenario → rerun → identical indicators) incl. carriers + levelized chains.
4. **Auditability** — reference-value suite vs published anchors (NEA 2025 band, IRENA ranges, Szargut table, textbook NPV/IRR cases) all green.

Milestone E exit: `docs/milestones/phase-E-enforcement.md` + updated
VERIFICATION_REPORT showing zero NOT FIXED / zero CLAIM FALSE on D1–D33+N1–N7
(mid-course re-audit), README final truth pass.

## Definition-of-Done mapping (auditor §8)

| DoD | Closed by |
|---|---|
| 1–2 Verification zero-open | This plan + Phase E re-audit |
| 3 check_wired exit 0 | Phase B |
| 4 check_compliance exit 0 (claims backed) | Phase D (extended gate) |
| 5 coverage ≥85/75 calc modules | Phases A + D |
| 6 ruff/mypy/bandit/pip-audit | Already green; preserved + CI |
| 7 lint/typecheck/test (Playwright+axe) | Phases C + D (CI execution) |
| 8 npm audit | Already 0; CI re-verifies |
| 9 start.bat clean Windows + log | Phase D windows CI job |
| 10 defensibility 1–4 | Phase E |
| 11 README truth | Phases C/D |
| 12 CHANGELOG defect+hash | Phase D (+ per-phase commits) |
| 13 milestones w/ evidence | Per-phase enforcement milestones |
| 14 ci.yml passing | Phase D |
| 15 test-loop convergence | Continuous (already; CI logs appended) |

## Open decisions for approval

- **Q-Clerk:** deviation (keep JWT, documented) vs adopt Auth.js vs adopt Clerk. (Rec: deviation.)
- **Q-Packages:** full per-module package split for finance/valuation/carbon/risk (Phase A as tabled) vs finance-only pilot. (Rec: full — auditor-mandated, tests de-risk it.)
- **Q-Coverage:** enforce 85/75 on calc modules in gate+CI (tests required for lcof/lcoa/lcoex paths) vs keep 70% total. (Rec: enforce.)
- **Q-WindowsCI:** windows-latest `start.bat` job in ci.yml (slower, proves DoD #9) vs manual host verification later. (Rec: include; it is the only scalable proof.)
