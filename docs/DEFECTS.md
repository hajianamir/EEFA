# DEFECTS — findings from the 2026-12-30 independent verification audit

Evidence standard: file + line + live-run output (see `docs/VERIFICATION_REPORT.md`).
Status: OPEN until closed by a failing-before/passing-after test + gate evidence.

| ID | Title | Evidence | Severity |
|---|---|---|---|
| F1 | Phase E milestone claims README WCAG line was qualified; edit was lost (same-file parallel-edit race) | `git show b9b7ea9:README.md` and `git show 2bbd1bb:README.md` both show unqualified line 39/41; current README:41 identical | Medium (false completion claim) **Closed Phase D:** README WCAG line qualified (axe CI-bound, STANDARDS_CLAIMS_MATRIX row 13); `git show` verification in milestone. |
| F2 | PyYAML (runtime), mypy + jsonschema (dev) undeclared in `backend/pyproject.toml`; present in sandbox venv only because installed manually in Phase D | `grep -ciE "yaml\|jsonschema\|mypy" backend/pyproject.toml` → 0; `pip show` lists all three in `.venv`; `carbon.py:28` comment asserts "PyYAML is a backend dependency" | High (clean-env breakage) |
| F3 | `POST /api/monte-carlo` drops the `correlations` parameter (engine supports copula; API doesn't forward) | `main.py:179-182` — no `correlations=` argument; `risk.py:229` accepts it | Low |
| F4 | Vestigial `x_user_role`/`x_actor` header params on routes (dead parameters; some endpoints pass raw `x_actor` toward emit). **Correction during Phase B:** no functional spoof exists — `repositories._actor()` overrides with the JWT username whenever authenticated (`repositories.py:40-42`), verified by test. Residue is dead-parameter cleanup only. | `main.py` route signatures (11 sites); `repositories.py:40-42` | Low (code hygiene) |
| F5 | `/api/lcoe` (+valcoe/firm) silently default `technology="solar_pv"` when omitted | `main.py:144` `p.get("technology", "solar_pv")` | Low |
| F6 | Calc-module coverage below DoD ≥85% lines / ≥75% branches | Live coverage run 2026-12-30: lcof.py 37%, lcoa.py (formulas) 40%, lcoex.py (formulas) 45%, risk.py 74%, valuation.py 79%; pyproject gate is 70% total | Medium **Closed Phase D:** scripts/check_coverage.py gate (≥85/75 on 7 calc packages); levelized 97.0/88.3, savings 100/100 after branch tests. |
| F7 | Compliance gate milestone check requires A–D docs only, not phase-E | `scripts/check_compliance.py` `check_milestones()` names list | Low **Closed Phase D:** check_milestones() now requires phase-e-verification doc. |
| F8 | 10 inert `eslint-disable` comments in frontend source; ESLint not installed. **Closed Phase C (enforcement):** ESLint 9 flat config (`eslint.config.mjs`, next/core-web-vitals + typescript) + Prettier installed; all 30 blanket `eslint-disable-line` comments replaced with precise, reasoned directives (2 genuinely unused removed, proven by `reportUnusedDisableDirectives`); `npm run lint` exit 0 wired into compliance gate | `npm run lint` → 0 errors (143 warnings = F9) | Low |
| F9 | Frontend API-boundary typing debt: 143 explicit `any` (lint warnings) where the UI mirrors loosely-typed backend JSON; `@typescript-eslint/no-explicit-any` downgraded to `warn` in `eslint.config.mjs` with rationale (backend strict schemas are the runtime contract). Full typing refactor deferred — Phase D candidate | `npx eslint . -f json` → 143× no-explicit-any, 0 other warnings | Low |
| F10 | `react-hooks/set-state-in-effect` suppressions (18 sites): fetch-on-trigger and selection-reset effects set state synchronously; bounded by trigger deps (no self-dependency loops) but not yet restructured to render-phase adjustments (dashboard + finance reset effects were restructured in Phase C). Precise reasoned disables in place; refactor tracked for a later phase | `grep -rn set-state-in-effect frontend/app` → 18 sites, each with inline justification | Low |

Closed defects from earlier audits live in `docs/VERIFICATION_REPORT.md` verdicts
and `docs/milestones/`.
