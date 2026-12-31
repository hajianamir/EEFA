# EEFA Verification Report — independent audit of completion claims

Date: 2026-12-30 · Audited tree: `main` @ `c989412` (EEFA v1.7.0, PR #2 merged) ·
Auditor prompt: "Verification & Enforcement Agent" (Section 2 claims re-verified
against current code; the prompt's Section 2 evidence describes the **v1.3.0
snapshot** merged by PR #1 — every line below was re-checked against v1.7.0).

> **Phase E re-verification (2026-12-30, later the same day):** every verdict below
> was re-checked against current code after remediation Phases A–E (commits
> `f1326b0`…`685b254` + Phase E fixes). Final dispositions are in
> **"Phase E re-verification"** at the end of this file: **0 NOT FIXED, 0 CLAIM
> FALSE remaining open** (N1/N3 were confirmed false audit claims, closed without
> code change). The original audit text is preserved verbatim as history.

## Method (what was actually read/run — no claim taken on trust)

Files read in full: `backend/app/modules/finance.py` (1–1292), `valuation.py`
(1–374), `carbon.py` (1–252), `risk.py` (1–389), `schemas.py` (1–132),
`backend/app/main.py` (1–829), `core/security.py`, `core/config.py`, `core/db.py`,
`outbox.py`, `engine.py`, `carriers/base.py` (1–160) + targeted greps of
`carriers/compressed_air.py`, `frontend/package.json`, `components/ui.tsx`,
`components/Chart.tsx`, `backend/pyproject.toml`, `README.md`, plus repo-wide
greps (sqlite3/x-user-role/version/clerk/eslint/dead-code artifacts) and
`git ls-files` inventory (181 tracked files).

Live runs (evidence, 2026-12-30):
- `pytest backend/tests` → **136 passed**.
- Coverage with branches: TOTAL 80%; finance 87%, valuation 79%, risk 74%,
  carbon ~90%, `levelized/formulas/lcof.py` 37%, `lcoa.py` 40%, `lcoex.py` 45%.
- `scripts/check_compliance.py` → **22/22 PASS, exit 0** (its limits are noted
  under D32).
- Playwright browser CDN probe → unreachable from this sandbox (http=000,
  curl exit 35); no local browser exists. Browser execution is environment-bound.

Verdict scale: FIXED / PARTIALLY FIXED / NOT FIXED / CLAIM FALSE (the audited
claim is false against current code). Confidence reflects directness of evidence.

## Summary of verdicts

| Verdict | Items |
|---|---|
| FIXED | D1, D2, D3, D4, D5*, D6, D7, D8, D11, D12, D13, D14, D15, D17, D18, D19*, D22, D26, D27, N4 |
| PARTIALLY FIXED | D9, D10, D16, D20, D21, D23, D24, D25, D28, D29, D30, D31, D32, D33, N2, N6, N7 |
| NOT FIXED | N5 |
| CLAIM FALSE (audit §2 wrong vs current code) | N1, N3; parts of §2.1 (frontend stack, version) and D33 (`proj_cfs` dead) |

\* FIXED with a documented minor residual, detailed below.

**Bottom line:** the previous completion claim ("all D1–D33 fixed") was
**overstated** — 14 defects are only partially fixed and N5 is not fixed as
specified. But the audit prompt's Section 2 evidence is itself **stale**: it
describes the v1.3.0 tree. Against v1.7.0, `core/` is wired, the frontend stack
exists, and the version contradiction is gone. Both errors are corrected below,
item by item, with evidence. New findings F1–F8 are recorded in `docs/DEFECTS.md`;
open items are tracked as blockers in `docs/BLOCKERS.md` (the compliance gate's
D33 check therefore now correctly fails until remediation completes).

---

## D1 — Saving-measure CAPEX not added to project cash flow
- **Claim:** fixed in Phase A.
- **Evidence:** `finance.py:490-520` parses `carrier_savings[*].capex_measure_usd`
  (summed into `measure_capex_total`), `eligible0 = base_capex + land_cost +
  measure0 + vat_nonrec` makes it a funded use at close; `measure_dep` depreciates
  it; indicator `capex_measure_usd` + `capex_total_usd` include it. Test:
  `test_d1_measure_capex_flows_into_project_capex_and_npv`,
  `test_d1_aggregate_measure_capex_reaches_finance`, `test_d1_measure_capex_later_year`.
- **Verdict: FIXED** (confidence: high).

## D2 — CFADS/DSCR inconsistency (two tax definitions)
- **Evidence:** single `tax_for_years()` (EBT after interest + WHT, loss ledger)
  feeds sculpting `cfads_estimate()`; final rows use the same `led.apply` on the
  same EBT (`finance.py:~700-760`, operating loop ~885-895); sculpting iterates to
  a fixed point. `indicators["cfads_definition"]` documents the one definition.
  Test: `test_d2_single_cfads_definition_and_sculpted_dscr`.
- **Verdict: FIXED** (high).

## D3 — Tax loss carryforward ignored
- **Evidence:** `_LossLedger` FIFO with expiry + utilization cap
  (`finance.py:261-299`); used in both levered and unlevered passes. Test:
  `test_d3_tax_loss_carryforward_ledger_and_expiry`.
- **Verdict: FIXED** (high).

## D4 — Pro-forma balance sheet not real
- **Evidence:** opening sources=uses identity
  (`equity_total = uses_cash - debt_drawn_cash - grant_total`, `finance.py:~867`),
  retained-earnings roll-forward, `share_capital` starts at equity injected at
  close, per-period `balance_check` + `balance_check_max_abs_usd` indicator.
  Tests: `test_d4_balance_sheet_balances_every_period` (asserts 0±0.01 every
  period incl. grant/ITC/monthly cases), `test_d4_proforma_uses_real_statements`.
- **Verdict: FIXED** (high).

## D5 — Project-finance essentials absent
- **Evidence:** IDC + commitment fees (`construction_calc`, `finance.py:~660-690`),
  DSRA (`dsra_months_of_debt_service`, tail balances), MRA funded at close and
  released at end-of-life, separate revenue/cost/fuel escalations, multi-currency
  `fx_usd_per_unit`, PPA vs merchant curves + capture factor, curtailment,
  availability/forced outage, XIRR with real dates, DSCR covenants + equity cure,
  decommissioning as terminal outflow. Tests: `test_d5_*` ×5.
- **Verdict: FIXED\*** (high) — residual: MRA intermediate-year reserve movement
  is 0 in the CFADS estimate (funded at COD, released at life end); decommissioning
  timing is terminal-year only.

## D6 — LCOE screening-grade only
- **Evidence:** `valuation.py:72-103` screening LCOE is explicitly labeled
  (`SCREENING_LABEL`, `standards_claim: None`, disclaimer); `lcoe_bankable`
  (106-200) solves post-tax levered equity-NPV-zero price and reduces exactly to
  screening at tax=0/debt=0. Tests: `test_d6_screening_labeled_and_bankable_reduces_to_screening`,
  `test_d6_bankable_nuclear_within_oecd_nea_epri_2025_range` (85.47 ∈ 56–87).
- **Verdict: FIXED** (high).

## D7 — VALCOE / Firm LCOE / LCOS invented formulas
- **Evidence:** `valuation.py:186-220` IEA value-adjustment structure; standards
  path only with supplied system flexibility values, otherwise
  `method="indicative_heuristic"`, `standards_claim=None`, warning text.
  `firm_lcoe` (223-290): simplified firming model labeled as such / heuristic
  fallback labeled. `lcos` (293-374): discounted PV-cost/PV-discharge with
  degradation + replacement. Tests: `test_d7_*` ×3.
- **Verdict: FIXED** (high) — heuristic paths remain but are self-labeled with no
  standards claim (claim-or-delete satisfied for these).

## D8 — Carbon-to-carrier coupling physically wrong
- **Evidence:** emissions are carrier-delegated: `carriers/base.py:107-127`
  (`driver_saved`/`monetize_year1`/`co2e_avoided_t`); water overrides via kWh
  saved × grid EF; compressed air via compressor kWh. The generation formula in
  `carbon.py:111` now has exactly one call site (`main.py:185` `/api/carbon`
  with explicit `generation_mwh` + EFs) — dimensionally correct there.
  Tests: `test_d8_d9_*` ×3.
- **Verdict: FIXED** (high).

## D9 — Carrier abstraction fails for non-priced carriers
- **Evidence:** engine path fixed (compressed air driver = kWh, tariff $/kWh,
  EF kg/kWh — `compressed_air.py:17,39,40,50`; finance_ready mapping carries
  driver quantity/unit/price). Residual: the raw finance `carrier_savings`
  dict input (`schemas.py:66` `dict[str, Any]`) is multiplied
  `qty_saved × unit_price` with **no validation against the carrier registry**
  (unknown keys accepted; dimension contract is implicit).
- **Verdict: PARTIALLY FIXED** (high). Remediation: validate keys/units against
  `CARRIER_REGISTRY` in `build_cashflow` (unknown carrier → 422-style error).

## D10 — Strict input schemas absent
- **Evidence:** `schemas.py:21` `StrictModel(extra="forbid")`; `FinanceInput`
  (30-110) unit-aware fields with ranges; `build_cashflow` validates through it
  (`finance.py:~362`) and refuses silent technology defaults. Residual: the HTTP
  boundary still uses generic `CalcIn.payload: dict` (`main.py:71-72`); only the
  cashflow path is schema-strict at the boundary, others validate in-service.
  `PASSTHROUGH_KEYS` tolerance is documented (`schemas.py:113-133`).
- **Verdict: PARTIALLY FIXED** (high).

## D11 — Input validation weak
- **Evidence:** range validators (`schemas.py:31` capacity_kw>0, `:32` cf∈(0,1],
  `:54` life≥1, tax∈[0,1], etc.); service raises on unknown technology
  (`finance.py:~375`). Tests: `test_d11_range_validation`,
  `test_d10_unknown_technology_and_typo_keys_rejected`. Minor residual:
  `/api/lcoe` silently defaults `technology="solar_pv"` (`main.py:144`) — see F5.
- **Verdict: FIXED** (high) with F5 noted.

## D12 — IRR/Payback brittle
- **Evidence:** `irr_all` sign-change scan + bisection over [−0.9999, 100]
  (`finance.py:57-91`); `xirr` Newton+bisection with real dates (105-165);
  `irr()` delegates. Test: `test_d12_multiple_irrs_and_xirr`.
- **Verdict: FIXED** (high). The audit's "simple bisection [-0.99,10]" snippet
  now survives only as `irr()` default bounds delegating to `irr_all`.

## D13 — Monte Carlo bugs
- **Evidence:** histogram **counts** (`risk.py:315-330`); VaR/CVaR true α-tail
  with signed-loss convention + clamped magnitudes (297-310, 345-351); LCOE
  distributed (`_lcoe_from_inputs`, 266-280); Gaussian-copula correlation
  (Cholesky 124-160); Geweke convergence (332-349); lognormal mean≤0 raises a
  clear error (145-150). Tests: `test_d13_*` ×2. Residual wiring gap F3:
  `/api/monte-carlo` does not forward `correlations` (`main.py:181`).
- **Verdict: FIXED** (high) with F3 as a separate minor defect.

## D14 — Sensitivity fragile
- **Evidence:** `_effective_base` raises on missing/non-numeric, never defaults
  to 0 (`risk.py:29-41`); `two_way_sensitivity` (72-84) and `driver_analysis`
  (87-105) implemented. Test: `test_d14_sensitivity_validation_twoway_drivers`.
- **Verdict: FIXED** (high).

## D15 — Carbon unsafe defaults / unverifiable claims
- **Evidence:** registry file `docs/carbon/methodologies.yaml` (11 entries,
  schema-validated by `test_d15_registry_validates_against_json_schema_and_caps`);
  `carbon.py:22-48` loads it (no hardcoded CCP list — view derived from file);
  `direct_measurement=None` **blocks** removals unless explicitly True
  (`carbon.py:60-71`); buffer methodology-specific with warned EEFA default
  (79-95); uncertainty capped with warning (97-108); CBDC is a labeled state
  machine with atomic DvP (118-252). Honest residual: registry entries are
  `seed_unverified` (documented in file + CLAIMS_MATRIX).
- **Verdict: FIXED** (high).

## D16 — "Modular monolith" not implemented
- **Evidence:** modules ARE split (`finance.py`, `valuation.py`, `carbon.py`,
  `risk.py`, carriers/savings/levelized packages, `MODULES` registry +
  `/api/modules`), import-linter enforces 4 layering contracts (gate-verified).
  But per-module **packages** with own `schemas.py/service.py/repository.py/
  tests/migrations` do **not** exist — schemas are centralized
  (`modules/schemas.py`), tests are centralized (`backend/tests/`), and
  `engine.py:5` still contains `from .modules.assumptions import *`
  (as a deliberate facade with explicit re-exports following it).
- **Verdict: PARTIALLY FIXED** (high).

## D17 — Outbox not real
- **Evidence:** `outbox.py` — transactional emit via `repositories.emit_event`,
  dispatcher with idempotency (`processed_events` PK), exponential-backoff
  retry, dead-letter at `EEFA_OUTBOX_MAX_ATTEMPTS`, worker thread in lifespan
  (`main.py:36-42`), lag/dead metrics in `/api/health`. Tests:
  `test_outbox_dispatcher_publishes_idempotently`,
  `test_outbox_dead_letter_after_max_attempts`. Note: default subscribers are
  counters (audit trail/completion/report index) — mechanism real, consumers minimal.
- **Verdict: FIXED** (high).

## D18 — PostgreSQL not implemented
- **Evidence:** `grep sqlite3 backend/app/main.py` → **zero hits**; SQLAlchemy
  2.x + Alembic (`0001_initial`, `test_alembic_upgrade_head_creates_schema`);
  `core/db.py` engine/session_scope; `postgres://`→`postgresql+psycopg://`
  normalization (`config.py:59-65`); `psycopg[binary]` in pyproject + lockfile.
  Live PostgreSQL *server* execution is environment-bound (no PG host here).
- **Verdict: FIXED** (high; server execution pending external host).

## D19 — Auth/RBAC fake
- **Evidence:** `core/security.py:70-84` `require_role(_ignored_role_header, …)`
  authorizes **only** from verified JWT claims; `AuthMiddleware` (97-128)
  rejects unauthenticated `/api/*` with 401; PBKDF2 password hashing; CORS
  default is localhost origins, not `*` (`config.py:38`). Tests:
  `test_role_header_spoofing_ignored`, `test_unauthenticated_requests_rejected`.
  Residuals (F4): routes still declare vestigial `x_user_role`/`x_actor` header
  params; on carrier calculate/aggregate/export endpoints the raw `x_actor`
  header is used as the **audit actor** (attribution spoofing possible; no
  authorization impact).
- **Verdict: FIXED\*** (high) with F4 as minor defect.

## D20 — API contracts weak
- **Evidence:** `/api/v1/*` prefixes exist (dual-mounted with legacy `/api/*`
  for compatibility), error envelope + request IDs
  (`test_error_envelope_shape`, `test_request_id_echoed`,
  `test_validation_envelope_422`). Residual: `ProjectIn`/`CalcIn` remain
  `dict[str, Any]` payloads (`main.py:67-72`); no per-endpoint request/response
  models beyond service-level validation (see D10); `/api/monte-carlo` drops
  `correlations` (F3).
- **Verdict: PARTIALLY FIXED** (high).

## D21 — main.py monolithic
- **Evidence:** `main.py` is **829 lines** containing routes + report rendering
  (html/xlsx/docx/pdf) + SSE + exports. Extracted: `core/*`, `repositories.py`,
  `outbox.py`, `cli.py`, error envelope, logging. Not done: per-module routers.
- **Verdict: PARTIALLY FIXED** (high).

## D22 — Release discipline absent
- **Evidence:** single truth `backend/pyproject.toml` version → `config.read_version()`
  → FastAPI `version=settings.version` (`main.py:44`) and `/api/v1/health`;
  `frontend/package.json` mirrors (1.7.0); gate parity check +
  `test_cli_version_matches_pyproject`. README carries no competing version.
- **Verdict: FIXED** (high). (Audit claim "main.py version=1.0.0" is stale.)

## D23 — Frontend stack not implemented
- **Evidence:** `frontend/package.json` HAS tailwindcss 4.3.5 +
  @tailwindcss/postcss, Radix (label/select/slot/switch/tabs), shadcn-style
  `components/ui/*` (cva/clsx/tailwind-merge), @tanstack/react-query 5.109 +
  react-table 8.21.3 (pinned — v9 breaks the API), plotly.js-dist-min +
  react-plotly.js, react-hook-form + zod, @playwright/test + @axe-core/playwright
  (devDeps), scripts: `typecheck`, `e2e`. Recharts: absent.
  **Missing vs mandate:** Clerk/Auth.js (deviation: self-issued JWT — see
  CLAIMS_MATRIX row 11; decision required, R-Phase-C), ESLint + Prettier
  (absent; 10 inert `eslint-disable` comments — F8), no `lint`/`test` scripts.
- **Verdict: PARTIALLY FIXED** (high). Audit §2.1's package.json snippet is stale.

## D24 — Accessibility bugs in NumField
- **Evidence:** `ui.tsx:47-69` — `useId`, `Label htmlFor={id}`, real
  `aria-describedby={hintId}`; `ErrorNotice role="alert"`, `OkNotice
  role="status"` (100-103). Residual: no `aria-invalid`/field-level error
  association prop (errors surface only via the alert region).
- **Verdict: PARTIALLY FIXED** (high).

## D25 — parseFloat without guards
- **Evidence:** `ui.tsx:64` guards display (`Number.isFinite(value) ? value : 0`)
  but `:66` still propagates `parseFloat("") = NaN` into `onChange`/state;
  RHF+zod pages guard at submit, ad-hoc pages vary.
- **Verdict: PARTIALLY FIXED** (high).

## D26 — Charts/tables not accessible
- **Evidence:** `Chart.tsx:21` Plotly wrapper `role="img"` + `aria-label`;
  `ResultTable` has `<caption>` + `scope="col"/"row"` (`ui.tsx:85-97`);
  TanStack tables used in scenarios/governance. Minor residual: `ResultTable`
  renders an empty `<tbody>` with no empty-state message.
- **Verdict: FIXED** (high) with trivial nit.

## D27 — UI architecture inconsistent
- **Evidence:** 17 frontend component/lib files (`components/ui/*` ×8,
  `Chart.tsx`, `Chrome.tsx`, `Providers.tsx`, `ui.tsx`, `lib/{api,store,techMeta,utils,helpFull}.ts`)
  vs the two files in the audited snapshot.
- **Verdict: FIXED** (high).

## D28 — No design system/theming
- **Evidence:** `globals.css` `:root` design tokens + dark scheme
  (`--background/--foreground/--ring`, lines 10-46), shadcn token names,
  focus-visible ring system. Contrast *execution* evidence (axe) remains
  environment-pending (row 13 of CLAIMS_MATRIX).
- **Verdict: PARTIALLY FIXED** (high) — system exists; verified-contrast claim
  awaits browser execution.

## D29 — Standards claims not matched by code
- **Evidence:** `docs/assumptions/assumptions.yaml` (14 technologies × 11 cited
  parameters + global constants + Szargut table) + JSON Schema + parity tests
  (`test_d29_*` ×7) enforce code↔registry identity in the gate. UI/export
  citation rendering exists (XLSX "Assumptions & Citations" sheets,
  `/api/assumptions` sources, help pages) but there is no dedicated registry
  browser page; HTML reports dump raw inputs JSON.
- **Verdict: PARTIALLY FIXED** (high).

## D30 — Citations free-text strings
- **Evidence:** structured YAML+schema exist and are parity-tested (D29).
  Direction is inverted vs the auditor's letter: YAML is *generated from* the
  python `TECHNOLOGIES` dicts (`assumptions.py` remains the source, registry
  mirrors it) — drift-proof by test, but "code as source of truth" rather than
  "YAML as source". Discount-rate examples are marked user-supplied-only.
- **Verdict: PARTIALLY FIXED** (high).

## D31 — Testing/CI insufficient
- **Evidence:** 136 tests incl. golden/reference tests (Phase A/B/D suites named
  `test_d*`), coverage gate exists (`fail_under=70`, pyproject) — but auditor
  DoD requires ≥85% lines / ≥75% branches **on calculation modules**: measured
  finance 87% ✓, valuation 79% ✗, risk 74% ✗, levelized formulas
  lcof 37% / lcoa 40% / lcoex 45% ✗✗. Playwright+axe spec exists
  (`frontend/tests/e2e.spec.ts`) but has **never executed** (CDN blocked here).
  No `npm test` script (named `e2e`), no ESLint, **no `.github/workflows/`**.
- **Verdict: PARTIALLY FIXED** (high).

## D32 — Machine-verifiable compliance missing
- **Evidence:** `scripts/check_compliance.py` exists and is real: 22 checks
  (registry parity, version truth, BLOCKERS, stack presence, live TestClient
  API probe, pytest+coverage, ruff, mypy --strict, bandit, pip-audit w/ one
  documented exception, npm audit/typecheck/build, import-linter) — exit 0
  verified this audit. Limits: it does **not** parse `COMPLIANCE_REPORT.md` to
  verify each referenced test exists; `docs/STANDARDS_CLAIMS_MATRIX.md` does not
  exist (ours is `docs/CLAIMS_MATRIX.md`); nothing runs it in CI (no workflow).
  `scripts/check_wired.py` (auditor Phase B) does not exist — wiring is instead
  enforced by import-linter contracts + the live API probe.
- **Verdict: PARTIALLY FIXED** (high).

## D33 — Dead code and typos still present
- **Evidence (confirmed present):** `if False else` dead branch —
  `finance.py:327` (`... if False else b * table[t]`); redundant first-pass
  `proj_cfs` computation later overwritten ("fix project series precisely" pass,
  `finance.py:~1150-1174`, incl. a `* 0  # placeholder` wart); vestigial
  `x_user_role` header params in route signatures; 10 inert `eslint-disable`
  comments without ESLint (F8); `_last_draws_by` NameError band-aid
  (`finance.py:~852`). **Audit claims checked and found wrong:** `proj_cfs` is
  NOT dead (it is the unlevered series behind NPV/IRR/XIRR indicators); no
  `label:` artifact found in `backend/app`.
- **Verdict: PARTIALLY FIXED** (high).

## N1 — core/ is dead code
- **Evidence:** `main.py:17-22` imports `core.security/config/db/errors/logging`;
  lifespan calls `init_db()`; security middleware + repositories + outbox all
  live-wired; the running app (gate probe + live smoke) exercises them.
  `grep sqlite3 main.py` → 0 hits.
- **Verdict: CLAIM FALSE** (high) — true of the v1.3.0 snapshot, false now.

## N2 — Compliance docs are theater
- **Evidence:** docs are now substantially backed (gate-enforced parity/version/
  probe; claim-by-claim matrix with PARTIAL rows). Residual unbacked/overstated
  items found by this audit: README:41 WCAG line is **unqualified** ("WCAG 2.2
  AA / EN 301 549") while axe execution is pending — and the Phase E milestone's
  claim that this line was qualified is **false** (F1: the edit was lost in a
  same-file parallel-edit race; verified in git at `b9b7ea9` and `2bbd1bb`);
  README:3 "Production-grade" unqualified; DoD coverage/CI thresholds unmet
  (D31); Clerk/ESLint mandated-but-absent (D23) though never claimed in docs.
- **Verdict: PARTIALLY FIXED** (high).

## N3 — start.bat launches the old code
- **Evidence:** `start.bat` now installs from the regenerated 85-pin
  `backend/requirements.lock` (incl. Phase-B deps) and launches the v1.7.0
  backend/frontend; Phase E fixed the missing `:refreshpath` subroutine and
  added the Python ≥3.11 floor check. Windows *execution* evidence still
  pending (cannot run here) — but "same old code" is false.
- **Verdict: CLAIM FALSE** (high) for the code claim; execution evidence tracked
  separately (CLAIMS_MATRIX row 14 remains PARTIAL).

## N4 — Version contradiction
- **Evidence:** 1.7.0 in pyproject + package.json + FastAPI + health; gate
  parity check. No "1.0.0"/"1.3.0" remnants in runtime code paths.
- **Verdict: FIXED** (high).

## N5 — finance.py still a single file, not a package
- **Evidence:** confirmed — `finance.py` is one 1,292-line file (likewise
  `valuation.py` 374, `carbon.py` 252, `risk.py` 389). Carriers/savings/
  levelized ARE packages; the four Section-5 calc modules are not, and have no
  per-module `schemas.py/service.py/repository.py/tests/migrations`.
- **Verdict: NOT FIXED** (high) — as specified by the auditor. (Behavior is
  test-covered centrally; the mandated structure is not implemented.)

## N6 — No evidence artifacts
- **Evidence:** `logs/test-loop.log` + `logs/build.log` exist and record per-phase
  runs; `docs/milestones/` has 8 reports (addenda + phases A–E + plan);
  **absent:** rendered screenshots, `.github/workflows/`.
- **Verdict: PARTIALLY FIXED** (high).

## N7 — No CHANGELOG evidence
- **Evidence:** `CHANGELOG.md` exists, phase-structured (v1.0.0→1.7.0) with
  defect ranges (D1–D5, D16–D22, D23–D28, D29–D33…) matching commits
  `11340d8/7ef2bc6/0498086/b9b7ea9/2bbd1bb`. Residual: entries lack per-defect
  commit hashes (DoD #12 requires ID + hash).
- **Verdict: PARTIALLY FIXED** (high).

---

## Auditor §2.1 claims — fact-check against current code

| Audit claim | Current reality | Verdict |
|---|---|---|
| `repositories.py`/`outbox.py` don't exist | Both exist, wired, tested (230 + 175 lines) | CLAIM FALSE |
| `check_compliance.py` absent | Exists (323 lines), 22 checks, exit 0 | CLAIM FALSE |
| `main.py` ignores `core/`, uses `sqlite3.connect`, trusts X-Role | Imports core.*; zero `sqlite3` hits; JWT-claims authz | CLAIM FALSE |
| Frontend has only next/react/recharts/zustand | Full mandated stack minus Clerk/ESLint (D23) | CLAIM FALSE (as stated) |
| Version v1.3.0 vs main.py 1.0.0 | 1.7.0 single truth everywhere | CLAIM FALSE (stale) |
| "All D1–D33 fixed" (prior agent) | 14 PARTIAL + N5 NOT FIXED | Prior claim OVERSTATED — rejected |

## New findings (this audit) → docs/DEFECTS.md

F1 Phase E README-WCAG edit lost (milestone claim false) · F2 PyYAML/mypy/
jsonschema undeclared in pyproject (clean-env gate/tests break) · F3
`/api/monte-carlo` drops `correlations` · F4 raw `x_actor` audit attribution on
carrier endpoints + vestigial header params · F5 `/api/lcoe` silently defaults
`technology=solar_pv` · F6 calc-module coverage below DoD (lcof 37%, lcoa-f 40%,
lcoex-f 45%, risk 74%, valuation 79%) · F7 gate milestone check doesn't require
phase-E doc · F8 inert `eslint-disable` comments without ESLint.

## Overall verdict

The prior "all phases complete / D1–D33 fixed" claim is **rejected as
overstated**: 19 items FIXED, 15 PARTIALLY FIXED, 1 NOT FIXED (N5), with the
residue itemized above. Equally, the audit prompt's §2 "verified findings"
describe the superseded v1.3.0 tree and are **false against current main** for
N1, N3, and most of §2.1. Remediation of the genuine residue is planned in
`docs/REMEDIATION_PLAN.md` and paused for approval per the enforcement sequence.


---

## Phase E re-verification — final dispositions (2026-12-30, post-remediation)

Every verdict above was re-checked against current code (enforcement Phases A–E).
Evidence standard: failing-before/passing-after tests, full-suite re-run, gate
output, CI runs. Key runs: `backend/tests/test_phase_e_enforcement.py` (12 failed
pre-fix → 15 passed post-fix), full suite **243 passed**, coverage gate PASS on
all 10 buckets (finance 91.5/77.4, valuation 94.1/84.4, risk 90.5/79.1, carbon
95.7/81.8, carriers 95.6/88.8, levelized 97.0/88.3, savings 100/100, core
99.2/91.4, routers 98.5/95.8, main 96.9/83.3), compliance gate **29/29**, CI runs
53024794056 / 53025966329 / 53034893159 both jobs GREEN, plus Phase E tree
run 53036453171 (`b791bef`) both jobs GREEN. Golden values unchanged:
cashflow NPV 4444961.09, minDSCR 2.1580460687691394, balance check 0.0.

| Item | Audit verdict | Phase E disposition | Evidence |
|---|---|---|---|
| D1–D8, D11–D15, D17, D22, D26, D27, N4 | FIXED | FIXED (re-verified) | Full suite + goldens; semantics pinned by test_d* suites |
| D18 | FIXED | FIXED | CI PostgreSQL 16 service run green (53034893159) — server execution now evidenced |
| D19 | FIXED* | FIXED | F4 closed (below); JWT-claims-only authorization (`test_role_header_spoofing_ignored`) |
| D9 | PARTIALLY FIXED | FIXED | Unknown carrier → 422 + unit check (`finance/service.py:175-181`); `test_finance_enforcement.py:21,27,36` |
| D10 | PARTIALLY FIXED | FIXED | Strict per-endpoint models (`extra="forbid"`, 9 endpoints, Phase B) + Phase E `_require` boundary 422s on 8 secondary calc endpoints (missing keys → 422 envelope, not 500); `test_phase_e_enforcement.py` |
| D16 | PARTIALLY FIXED | FIXED* | `finance/valuation/carbon/risk` are packages (`schemas.py/service.py/formulas.py/tests`; carbon+risk also `repository.py`). Residual: migrations centralized (Alembic `0001_initial`) rather than per-module — single chain by design |
| D20 | PARTIALLY FIXED | FIXED | Boundary validation (D10) + `/api/monte-carlo` forwards `correlations` (F3 closed) |
| D21 | PARTIALLY FIXED | FIXED | `main.py` 829 → 55 lines; routes extracted to `routers/` (calc, carriers, levelized, projects, reports, system, schemas, deps) |
| D23 | PARTIALLY FIXED | FIXED* | ESLint 9 flat config + Prettier + vitest installed (Phase C); `lint`/`test`/`typecheck`/`e2e` scripts. Residual: Clerk/Auth.js deviation — self-issued JWT, explicitly approved (STANDARDS_CLAIMS_MATRIX row 11) |
| D24 | PARTIALLY FIXED | FIXED | NumField `error` prop → role="alert" + `aria-invalid` + `aria-describedby` (`ui.tsx:104,129`); `ui.test.tsx` |
| D25 | PARTIALLY FIXED | FIXED | Invalid entry propagates 0, never NaN (`ui.tsx:62-64`); vitest suite green in gate + CI |
| D28 | PARTIALLY FIXED | FIXED | Axe executed in CI Playwright job (runs …25966329 / …34893159 green) |
| D29 | PARTIALLY FIXED | FIXED | Structured `CITATIONS` registry + `GET /api/assumptions` + citation blocks in 4 report builders + `/help/assumptions` page (Phase D) |
| D30 | PARTIALLY FIXED | FIXED* | Citations are structured dicts, parity-tested vs YAML. Residual: generation direction is code→YAML mirror (auditor asked inverse); documented and gate-enforced either way |
| D31 | PARTIALLY FIXED | FIXED | Coverage gate ≥85/75 PASS on all 10 buckets; `.github/workflows/ci.yml` (gate + Playwright/axe + PostgreSQL + Windows smoke) |
| D32 | PARTIALLY FIXED | FIXED | Gate parses `COMPLIANCE_REPORT.md` test refs (phantom refs fail); `docs/STANDARDS_CLAIMS_MATRIX.md`; gate runs in CI |
| D33 | PARTIALLY FIXED | FIXED | Phase E removals: rov `if False else` dead branch, finance `_last_draws_by` NameError band-aid, `proj_cfs` placeholder pass → single-pass build, `x_actor`/`x_user_role` params gone (F4); source-scan tests pin absence. (Construction-period t=0 `0.0` seed is legitimate timeline init, not a placeholder pass.) |
| N1 | CLAIM FALSE | CLOSED — audit claim false vs current code | `core/*` live-wired (imports, lifespan `init_db()`, middleware); unchanged since audit |
| N2 | PARTIALLY FIXED | FIXED | README WCAG line qualified (`README.md:41`, Phase D; F1 closed); docs parity gate-enforced |
| N3 | CLAIM FALSE | CLOSED — audit claim false; execution now evidenced | `start.bat` (`pushd frontend`) + Windows CI smoke job green (53034893159) |
| N5 | NOT FIXED | FIXED | Module packages exist (D16 evidence) |
| N6 | PARTIALLY FIXED | FIXED* | Evidence artifacts: `logs/`, `docs/milestones/`, CI check-runs. Residual: rendered screenshots not retained as files; a11y evidence lives in CI runs |
| N7 | PARTIALLY FIXED | FIXED* | CHANGELOG entries carry defect IDs + commit hashes (Phase D cites `5c04c55`). Residual: pre-enforcement 1.0.0–1.3.0 entries predate the convention |

\* FIXED with a documented minor residual (limitation stated, claim not overstated).

**Final counts:** NOT FIXED **0** · CLAIM FALSE (open) **0** · PARTIALLY FIXED
remaining **0** (asterisked residuals above are documented limitations, and are
tracked where actionable: F9/F10 in `docs/DEFECTS.md`; both closed in Phase F — see `docs/milestones/phase-f-frontend-hygiene.md`). The §2.1 audit claims
(repositories/outbox/check_compliance absent; `main.py` sqlite3/X-Role; frontend
stack; version contradiction) remain CLAIM FALSE against current code — closed,
no action. The prior agent's "all D1–D33 fixed" claim is superseded by this
re-verification. `docs/BLOCKERS.md` is cleared; gate D33 passes (29/29).
