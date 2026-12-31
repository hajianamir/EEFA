# Changelog

## 1.0.0 — 2026-12-30 (phase one)

- Deep-research loop completed BEFORE implementation: `docs/RESEARCH_FOUNDATION.md`
  (verified editions/URLs for OECD-NEA/EPRI 2025, IRENA 2024, IEA VALCOE, EN 17463,
  ISO/TS 14076:2025, ICVCM/Verra/GS, BIS Genesis 2.0, IFRS Dec-2024 amends, IPCC AR6,
  WCAG 2.2/EN 301 549). Item flagged **pending verification**: T/SZFCC 013-2025 primary
  text not located publicly — CBDC design follows BIS Genesis instead (brief §13 rule).
- Backend engine + FastAPI API, SQLite repository with Outbox + Audit, roles
  (analyst/reviewer/manager, manager-only approval), SSE Monte Carlo progress,
  DOCX/PDF/XLSX/HTML reports with automated driver narrative.
- Frontend: Next.js App Router + Recharts dashboard, scenario manager, Help Center
  with formulas/standards/glossary, WCAG-oriented design tokens (light/dark).
- Interpretation decisions (brief §13): (1) default discount rate 7% (IEA 2020
  harmonisation) with NEA/EPRI-2025 5% documented; base LCOE excludes carbon price
  unless `carbon_price_t` > 0 (NEA/EPRI medians include 50 USD/t — deviation documented).
  (2) SQLite default with Postgres swap path (brief §4.4 fallback). (3) numpy-financial
  latest requires Python ≥3.13 → native NPV/IRR implementation (verified against
  hand calculations).
- Self-correction loop: fixed year-0 LCOE generation, working-capital recovery
  double-count (balance-sheet check), sculpted-debt sizing on after-tax CFADS.
  All 18 backend tests pass; frontend production build passes.

## 1.1.0 — 2026-12-30 (review restructure: true modularity)

Review feedback addressed: the platform was a single-page UI over one engine file.
- Backend split into 13 packages under `backend/app/modules/` (assumptions, valuation,
  finance, savings, carbon, risk, rov, environmental, operations, climate, decision,
  connectors, reporting) + `MODULES` registry exposed at `GET /api/modules`.
  `engine.py` is now a facade only. New `test_modules.py` verifies every package/API.
- Frontend rebuilt as a multi-page modular app (24 routes): sidebar navigation by
  spec section, one page per module (LCOE/VALCOE/Firm-LCOS, Savings, Carbon/CBDC,
  Finance, Pro-Forma, Environmental, Sensitivity, Monte Carlo, ROV, Dispatch,
  Forecast, Climate, MCDA/Portfolio, Data+GIS, Assumptions, Scenarios, Governance,
  Reports).
- Dynamic behaviour: top-bar Technology + Energy-Carrier selectors (Zustand store)
  drive per-technology parameter sub-forms with technology-specific fields/units/
  defaults (`lib/techMeta.ts`, 14 technologies) and carrier-specific units everywhere
  (MWh/GJ/MWh_th/Sm³/m³). Conditional fields appear contextually (declining-balance
  rate, sculpted-DSCR target, direct-measurement requirement…).
- Help Center rebuilt: 19 full articles (`lib/helpFull.ts`) at `/help/<slug>` — purpose,
  input tables (unit/default/required), all formulas, standards with URLs, worked
  examples with steps, interpretation, limitations; searchable index + glossary.
- Verification: 20/20 pytest, Next production build (24 routes), all routes HTTP 200,
  new-module endpoints (mcda/portfolio/rov/dispatch/forecast/gis/climate/proforma) smoke-tested live.

## 2026-12-30 — Addendum A: Multi-Carrier Energy Coverage & Savings Tab (v1.2.0-addendum)
- 22 carriers as first-class modules (`backend/app/modules/carriers/`): electricity, 6 water sources, natural gas, compressed air, 10 fuels incl. biofuels/SAF, hydrogen (grey/blue/green), heat, cooling. Canonical `CarrierBase` interface (A2) with cited defaults (A7/A11).
- Water source type mandatory — generic `water` rejected with explicit error (A11). Out-of-published-range values warn and are recorded in traces/report appendix.
- New `savings` package: `aggregate_savings()` with finance_ready mapping (NPV/IRR/DSCR), carbon coupling (tCO₂e + revenue), VALCOE coupling; legacy `carrier_savings` retained. Old `savings.py` file replaced by package (name collision resolved deliberately).
- API v1: carriers list/schema/preview/calculate, savings aggregate/save-as-scenario (201)/get/export (XLSX+PDF). `savings.completed` Outbox events; reports gained Multi-Carrier Savings sections in all formats.
- Frontend Savings tab rebuilt: schema-driven multi-carrier cards, unit toggles, debounced live preview, tornado, professional calculation, save-as-scenario, export. 8 new carrier Help articles; `docs/help/carriers/`; STANDARDS/COMPLIANCE/manual updates; milestone record `docs/milestones/addendum-carriers.md`.
- Tests: +19 carrier golden/integration tests → 39 passed. Frontend build success (24 routes).

## 2026-12-30 — Addendum B: Specialized Levelized Cost Metrics (v1.3.0-addendum)
- Six first-class levelized metrics in `backend/app/modules/levelized/` with pure `formulas/`: LCOH-Heat (IEA SHC Task 54 discounted + CRF forms; 18 technologies, 3 temperature grades, mandatory heat-source type), LCOH-H2 (12 pathways, grid/dedicated-renewable selector, mandatory stack-replacement annualization), LCOF (10 fuel pathways, LHV denominator, mandatory carbon source + allocation method with ±0.1% consistency), LCOW (12 water sources — source type mandatory — product-water denominator, CRF/NPC forms), LCOA (9 pathways, on-site vs purchased H2, ASU + Haber-Bosch, CCS lines), LCOEx (Kocher et al. EES 2026 framework; Szargut chemical exergy; chaining from any upstream metric/scenario).
- API v1 under `/api/v1/levelized` (list/schema/preview/calculate/lcoex-from-upstream/save-as-scenario/get/export); `levelized.completed` (+ `lcow.completed`, `lcoh_h2.completed`) Outbox events; saved scenarios inject finance margin lines into cash flow; carbon_ready intensities; Reports gained a Levelized Costs section.
- Frontend: new "Levelized Costs" tab + sidebar group — metric cards, schema-driven inputs with pathway presets and unit toggles, live preview with trace/citations, cross-metric comparison with LCOEx column + chart, LCOEx chaining panel, professional calculation, save-as-scenario, XLSX/PDF export.
- Reference tests: Task 54 goldens reproduced (13.9/11.9 ct/kWh), IEA GHR H2 bands, IRENA ammonia bands, SWRO LCOW band, Kocher Table-1 NG identity, LCOEx electricity identity ±0.1%. Suite: 71 passed. Docs: STANDARDS Addendum B, help articles + `docs/help/levelized/`, compliance rows 18–25, manual regenerated, milestone `docs/milestones/addendum-levelized.md`.

## 2026-12-30 — Phase A remediation: financial core (D1–D15)
- Finance: strict Pydantic schemas (`extra="forbid"`, range validators, unknown-technology rejection); saving-measure CAPEX now enters project cash flow; single CFADS definition with sculpting fixed-point (sized DSCR == reported DSCR); tax-loss carryforward ledger with configurable expiry; real pro-forma income/cash-flow/balance statements balancing to zero every period; construction + IDC, DSRA/MRA, commitment fees, insurance/land/contract O&M, PPA/merchant/capture curves, curtailment/availability, capacity/ancillary revenue, VAT, withholding tax, FX multi-currency, sub-annual periods, mid-year convention, multi-tranche/floating debt, DSCR covenants + equity cure, asset-sale recapture, distinct decommissioning; robust multi-root IRR + XIRR.
- Valuation: LCOE screening explicitly labeled; new bankable post-tax levered LCOE tested against OECD-NEA/EPRI 2025 NOAK nuclear band (56–87 USD/MWh); VALCOE/Firm-LCOE/LCOS either implementable from supplied system values or labeled indicative heuristic with on-screen disclaimers.
- Carriers: delegated driver-consistent monetization/emissions (compressed air = kWh driver; water energy-intensity monetized at electricity tariff, emissions from kWh saved); finance-ready lines carry driver + measure CAPEX.
- Risk: validated sensitivity + two-way/driver analysis; Monte Carlo with copula correlation, histogram counts, VaR/CVaR conventions, NPV/IRR/LCOE/min-DSCR distributions, convergence diagnostics, lognormal guard.
- Carbon: versioned YAML methodology registry validated by JSON Schema; `direct_measurement` must be explicit for removals; methodology-specific buffer/uncertainty caps with warnings; CBDC settlement state machine with escrow, atomic DvP and reconciliation (simulation-labeled).
- Tests: +42 Phase-A regressions; suite 113 passed. Milestone: `docs/milestones/phase-a-financial-core.md` (paused for approval before Phase B).

## 1.4.0 — 2026-12-30 (Phase B: backend hardening, D16–D22)
- Modular backend: `app/core/` layer (settings via pydantic-settings, SQLAlchemy models, engine/session management, JWT/PBKDF2 security, JSON logging, error envelope), `app/repositories.py` (all persistence, secret redaction, single-transaction writes), `app/outbox.py` (real dispatcher: idempotent delivery, backoff, dead-letter), `app/cli.py` (Typer: db upgrade/seed, user create, outbox stats/dispatch, version).
- Persistence: SQLAlchemy 2.x + Alembic initial migration; PostgreSQL primary (`EEFA_DB`), SQLite fallback with WAL/FK; FK CASCADE + indexes on created_at/status/actor/entity.
- Auth: `POST /api/v1/auth/login` (HS256 JWT, PBKDF2 hashes); AuthMiddleware guards all `/api/*`; RBAC from verified claims only — role headers ignored (`X-User-Role` spoofing tested 403); seeded analyst/reviewer/manager/admin users.
- API: unified error envelope with codes/field_errors/request_id (+ legacy `detail` mirror); `/api/v1` aliases (health/ready/auth/projects/audit/outbox); `X-Request-ID` echo; structured JSON logs.
- Single version truth: `backend/pyproject.toml` 1.4.0 feeds FastAPI/health/CLI; frontend package.json mirrors.
- Tests: +16 Phase-B (auth, envelope, dispatcher, dead-letter, redaction, Alembic smoke, CLI version); legacy API tests migrated to real JWT logins. Suite 129 passed; ruff clean; import-linter 4/4 KEPT; coverage 84%. Milestone: `docs/milestones/phase-b-backend-hardening.md`.

## Enforcement programme (post-1.7.0) — Phase A

- **N5/D16**: split finance/valuation/carbon/risk single-file modules into
  packages (formulas/service/schemas/__init__/tests); engine facade unchanged.
- **D9**: build_cashflow validates carrier_savings keys/units against the
  carrier registry (422 on unknown/mismatched); aggregate_savings finance-ready
  keys are now carrier ids (was conflating aliases "water"/"gas").
- **D33**: removed `if False else` MACRS dead branch + redundant proj_cfs pass;
  deleted dead modules/schemas.py shim and modules/_template.py.
- **F6**: coverage tests added; finance/valuation/carbon/risk/carriers packages
  meet ≥85% lines / ≥75% branches. Suite 153 passed.
- Evidence: docs/milestones/phase-A.md. Commit `f1326b0`.

## Enforcement programme (post-1.7.0) — Phase B

- **D21**: `main.py` split into a composition root + `backend/app/routers/`
  package (system/calc/projects/reports/carriers/levelized/schemas/deps);
  import-linter contract forbids routers depending on `app.main`.
- **D20/D11/F5**: strict request models for all nine `/api/*` calculators
  (`extra="forbid"`); `/api/lcoe` requires `technology` (no silent solar_pv
  default) and rejects typo keys with 422.
- **F3**: `/api/monte-carlo` forwards `correlations` and echoes
  `correlations_used` (was silently dropped).
- **F4**: removed vestigial `x_actor`/`x_user_role` header params; actor is
  derived from JWT claims only (no functional spoof existed — corrected
  finding, repositories._actor() already re-derived from JWT).
- **Wired-or-removed**: `scripts/check_wired.py` import-graph reachability
  gate added to the compliance gate (22/23; only D33 open by design).
- **F2**: declared pyyaml/mypy/jsonschema/types-PyYAML; lockfile regenerated.
- Evidence: docs/milestones/phase-B.md. Suite 160 passed. Commit `e054ff4`.

## Enforcement programme (post-1.7.0) — Phase C

- **D23/F8**: ESLint 9 flat config (next/core-web-vitals + typescript) +
  Prettier installed; all 30 inert blanket `eslint-disable-line` comments
  replaced with precise reasoned directives (2 unused removed); `lint`,
  `format`, `test:unit`, `test` scripts added; lint + unit gates in the
  compliance gate.
- **D25**: NumField never propagates NaN (empty/invalid → 0 + aria-invalid
  until valid; blur resyncs).
- **D24**: NumField `error` prop → role="alert" message, aria-invalid,
  aria-describedby association for hint + error.
- **D26 nit**: ResultTable empty-state "No data" row.
- **D28**: Clerk/Auth.js formal deviation recorded (STANDARDS.md +
  CLAIMS_MATRIX row 14) — self-issued JWT+PBKDF2+RBAC instead; offline-first
  rationale documented.
- Render-phase state-reset fixes (dashboard/finance); F9/F10 tracked in
  docs/DEFECTS.md. Evidence: docs/milestones/phase-C.md. Suite: 7 unit tests
  passed (pre-fix 4 failed/3 passed); lint 0 errors; gate 25/26 (D33 by design).
  Commits `712b771` (logic/tooling) + `03b2c11` (Prettier formatting).

## Enforcement programme (post-1.7.0) — Phase D

- **D31/D32/N6**: `.github/workflows/ci.yml` — ubuntu job mirroring the gate
  (ruff/mypy/bandit/pip-audit/import-linter/check_wired/pytest+coverage/npm/
  Playwright+axe/PostgreSQL-16 service smoke, evidence artifacts) and a
  windows-latest start.bat smoke job uploading logs/bootstrap.log.
- **F6 (full_strict)**: per-package coverage bar ≥85% lines / ≥75% branches
  (`scripts/check_coverage.py`, in-gate); levelized 60.2%→88.3% branches,
  savings 62.5%→100% via 28 new branch tests. Suite 194 passed.
- **mypy**: --strict extended to all routers + main + engine (63 handler
  annotations, engine __all__, types-reportlab/types-openpyxl declared).
- **D32**: gate parses COMPLIANCE_REPORT.md test refs (phantom refs fail;
  proving tests in test_phase_d_enforcement.py); F7 phase-E milestone
  required; N7 changelog-hash gate check.
- **N2/F1**: README truth pass (WCAG qualified, "Production-grade" removed);
  CLAIMS_MATRIX renamed to docs/STANDARDS_CLAIMS_MATRIX.md with refs updated.
- **D29/D30**: structured CITATIONS in assumptions.py (parity-tested vs YAML),
  /api/assumptions serves citations, /help/assumptions registry page,
  reports carry citation appendices (no raw JSON dumps).
- **CI shakedown** (runs 52903448205→53024794056, both jobs green):
  setuptools discovery for the editable install; uvloop
  `sys_platform != "win32"` marker restored in the lockfile; CI Node
  20→22 (jsdom@31 engines floor declared); start.bat `npm --prefix`
  Windows ENOENT fixed via pushd; e2e strict-mode locators; axe fixes
  (focusable scroll regions everywhere, Plotly staticPlot, real
  CardTitle headings); Windows smoke relaunches servers in-step
  (child processes die with the bootstrap step's tree on runners).
- **Coverage bar extension** (user-approved): ≥85/75 now also over
  `app/core`, `app/routers`, `app/main.py` (check_coverage.py buckets);
  34 new tests in test_phase_d_coverage_ext.py lift core to 99.2/91.4,
  routers to 99.0/96.1, main to 96.9/83.3. Suite 228 passed.
- Evidence: docs/milestones/phase-D.md. Gate 28/29 (D33 by design). Commit 5c04c55.

## 1.7.0 — 2026-12-30 (Phase E: verification close-out & review readiness)

- Static a11y audit vs claims matrix: skip link, focus rings, describedby,
  chart text alternatives, aria-current all verified in code; nav targets
  raised 38px -> 40px; switch documented against WCAG 2.5.8.
- start.bat hardened after static audit: defined the missing :refreshpath
  subroutine; regenerated backend/requirements.lock (was a stale pre-Phase-B
  freeze missing sqlalchemy/alembic/psycopg/PyJWT/typer — clean-host install
  would have crashed); Python >=3.11 floor check.
- Docs truth pass: ARCHITECTURE.md (Recharts->Plotly, x-user-role->JWT),
  README (Phase-B layout; WCAG claim qualified to PARTIAL evidence status).
- Playwright/axe execution and Windows clean-host run remain environment-
  bound (sandbox egress blocks the browser CDN — verified); tracked in
  docs/CLAIMS_MATRIX.md rows 13-15. E2E spec strings statically re-verified.
- Compliance gate 22/22 PASS; suite 136 passed; live smoke golden NPV intact.

## 1.6.0 — 2026-12-30 (Phase D: standards & compliance, D29–D33)

- **D29** Structured assumptions registry `docs/assumptions/assumptions.yaml`
  (+ JSON schema): all 14 technologies and global constants with full
  citations (standard, edition, locator, retrieved 2026-12-30); parity-tested
  against the code registries — drift fails CI.
- **D30** `docs/CLAIMS_MATRIX.md`: every user-facing claim mapped to
  standard-implemented / labeled-heuristic / simulation evidence (3 rows
  PARTIAL pending external environments).
- **D31** `scripts/check_compliance.py` machine-verifiable compliance gate
  (22 checks incl. live API probe + all quality gates) — exit 0.
- **D32** Quality gates hardened: mypy --strict 0 errors across the entire
  backend (was ~470 errors); bandit 0 findings; pip-audit clean except one
  documented no-fix upstream CVE (pillow); coverage 84%.
- **D33** `docs/BLOCKERS.md` (empty, gate-enforced), per-phase milestone
  docs, `logs/test-loop.log` preserved.
- Fixes: typed `Mapped` SQLAlchemy models (Column→Mapped, schema-identical),
  B110 silent-pass sites now log, justified B311/B105 nosecs.

## 1.5.0 — 2026-12-30 (Phase C: frontend rebuild, D23–D28)
- Mandated stack: Tailwind CSS v4 + shadcn/ui components on Radix (Slot/Label/Select/Switch/Tabs), TanStack Query + Table (v8 pinned), Plotly charts replacing Recharts on all six chart pages (dependency removed), react-hook-form + zod forms (login, LCOE with backend-mirrored ranges).
- Design tokens (CSS variables, light/dark) drive the whole UI; WCAG 2.2 AA work: skip link, focus rings, 40px targets, labelled fields with describedby hints, chart text alternatives, aria-current/alerts.
- Auth UX: `/login` page, JWT-aware API client (`lib/api.ts`) with unified error-envelope parsing and 401 re-login routing, route guard, current-user display from `/api/v1/me`; removed the misleading client-side role switcher (authority is the token role); Monte Carlo SSE uses `?access_token=`.
- Playwright + axe-core E2E spec rewritten for the JWT flow (`npm run e2e`); execution pending a browser environment (recorded honestly, Phase D wires it into the compliance gate).
- Version 1.5.0 across pyproject/frontend/health. Build: 26 routes; typecheck clean; full-stack smoke: login → cashflow NPV matches Phase-A golden; unauthenticated → 401. Milestone: `docs/milestones/phase-c-frontend-rebuild.md`.


## Phase E — 2026-12-30 (defensibility re-audit, D33 closure)

- Re-verified every `docs/VERIFICATION_REPORT.md` verdict against current code:
  final dispositions **0 NOT FIXED / 0 CLAIM FALSE (open)**; N1/N3 closed as
  confirmed-false audit claims. `docs/BLOCKERS.md` cleared → compliance gate
  **29/29** (suite 243 passed).
- Boundary validation hardened (D10): `_require` guards on 8 secondary calc
  endpoints — missing payload keys now return the 422 validation envelope
  instead of unhandled 500s (KeyError/TypeError); unknown kwargs → 422.
  Failing-before 12 → passing-after in `backend/tests/test_phase_e_enforcement.py`.
- Dead code removed (D33): `if False else` branch in `modules/rov.py`;
  `_last_draws_by` NameError band-aid in `finance/service.py`;
  `proj_cfs` placeholder pass rebuilt as a single-pass computation
  (golden NPV 4444961.09 / minDSCR / balance 0.0 unchanged, pinned by tests).
- DEFECTS F2–F5 closure notes recorded (deps declared; correlations forwarded;
  vestigial header params removed; technology required on levelized payloads).
  F9/F10 remain open Low (user-deferred).
- Commit `6ecb804` (Phase E re-audit + enforcement tests); gate 29/29 local; CI evidence recorded in `docs/milestones/phase-e-verification.md`.

## Phase F — 2026-12-30 (frontend typing + effects hygiene, F9/F10 closure)

- **F9 closed:** eliminated all 143 explicit `any` annotations (25 files).
  Typed API boundary: `frontend/lib/types.ts` response interfaces mirroring
  backend JSON, generic `postJSON<T>`/`getJSON<T>`/`postRaw<T>`/`getRaw<T>`
  in `lib/api.ts`, `errMsg()` narrowing for `catch (e: unknown)` blocks;
  duplicated local fetch helpers in the levelized/savings pages migrated to
  the shared typed helpers. `@typescript-eslint/no-explicit-any` raised
  warn→error in `eslint.config.mjs` — `eslint .` clean, `tsc --strict`
  0 errors, vitest 7 passed, production build green.
- **F10 closed:** restructured all 18 `react-hooks/set-state-in-effect` sites
  in 13 files — render-phase state adjustments (React docs pattern) replace
  effect-driven resets; fetch-on-input effects set state only in promise
  continuations with cancellation guards (stale responses dropped, so the
  last-requested inputs always win); the forecast page's series-validation
  message is derived state; the climate page's dead, result-discarding
  `/api/portfolio` probe call was removed. Zero set-state-in-effect disable
  directives remain; remaining exhaustive-deps suppressions are precise
  trigger-only justifications.
- Behaviour preserved throughout (plus two latent fixes surfaced by typing:
  proforma page crash when the cash-flow tab was opened before first fetch
  resolved; stale-response races on rapidly edited inputs). Playwright/axe
  coverage runs in CI as before.
- Commit `e8cda6c` (Phase F typing + effects restructure); gate 29/29 local; CI evidence in `docs/milestones/phase-f-frontend-hygiene.md`.
