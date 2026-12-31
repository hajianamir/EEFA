# Phase D milestone — enforcement programme (auditor Phase D: D29-rest, D30-direction, D31, D32, N2, N6, N7, F1, F6, F7)

Date: 2026-12-30 · Base: `arena/f3e245a4-eefa` @ `039339a` (post-Phase-C) ·
Suite: **228 passed** (194 at first Phase D close + 34 coverage-extension tests) ·
Compliance gate: **28/29** (D33 fails by design — open blockers for Phase E
remain in `docs/BLOCKERS.md`).

## Scope executed (per docs/REMEDIATION_PLAN.md Phase D, approved by user)

### ci.yml (D31/D32/N6)
`.github/workflows/ci.yml`:
- **Ubuntu job** mirrors the local gate step-for-step: pinned lockfile + dev
  extras install, ruff, `mypy --strict` (core + calc packages + routers +
  main + engine), bandit (0 findings), pip-audit (documented pillow CVE
  exception via `--ignore-vuln`, mirroring the gate), import-linter,
  `check_wired`, pytest + coverage bar, structural compliance gate
  (`--skip-gates --skip-frontend-build`; only the by-design D33 failure is
  tolerated in CI until Phase E clears BLOCKERS), npm ci/lint/typecheck/
  unit/format/build, Playwright install + `npm run test` (axe),
  PostgreSQL 16 service-container smoke (Alembic upgrade + seed + health/
  login), evidence artifact upload (screenshots, logs, coverage JSON).
- **Windows job** (`windows-latest`): runs `start.bat`, then probes
  `/api/health` + frontend `/login` (the probe, not the batch exit code, is
  the assertion), uploads `logs/bootstrap.log` + server logs (DoD #9).
- Local dry-verification before authoring: YAML parses; every command was
  executed locally in equivalent form (mypy CI-scope clean on 48 files,
  bandit 0, lint-imports 5 kept, CLI upgrade+seed+login smoke on SQLite).
  Browser/Windows execution evidence is the first Actions run (see below).

### Coverage bar (F6/D31, full_strict)
`scripts/check_coverage.py` enforces ≥85% lines / ≥75% branches per
calculation package (finance, valuation, risk, carbon, carriers, levelized,
savings), wired into the compliance gate. Failing-before: levelized
60.2% branches, savings 62.5%. Fixed by 28 branch tests in
`backend/tests/test_phase_d_enforcement.py` (formula guards, allocation
modes, exergy paths, levelized base presets/validation, savings merge +
driver-mismatch). Passing-after: **levelized 97.0/88.3, savings 100/100**,
all 7 packages OK. Bonus: assumptions unknown-technology branch test.

### mypy --strict over routers (deferred from Phase B)
All 63 legacy handler return annotations added; engine facade gained
explicit `__all__` (fixes 37 implicit-reexport errors); `types-reportlab` +
`types-openpyxl` declared (dev); openpyxl `wb.active` None-narrowing;
docx `save(str(path))`. Gate scope extended to all of `app/routers`,
`app/main.py`, `app/engine.py` — clean on 48 files.

### check_compliance++ (D32)
- Parses `COMPLIANCE_REPORT.md` test references (exact names, file stems,
  glob prefixes) — phantom refs fail the gate. Proven by
  `test_d32_gate_rejects_phantom_test_reference` (fixture) +
  `test_d32_gate_accepts_real_references` (real report).
- F7: milestone check now requires phase-E doc too.
- N7: gate check that every Enforcement CHANGELOG section carries a commit hash.
- Coverage-bar gate wired in (above).

### Claims hygiene (N2/F1)
- README: WCAG line qualified (axe execution CI-bound; row 13 PARTIAL),
  "Production-grade" removed, layout updated (routers split).
- `docs/CLAIMS_MATRIX.md` renamed to `docs/STANDARDS_CLAIMS_MATRIX.md`
  (auditor-mandated name); live references updated (gate, README,
  COMPLIANCE_REPORT). Historical audit docs keep dated references.
- COMPLIANCE_REPORT: stale test count refreshed (191 → 194) and an
  Enforcement A–D verdicts section appended with gate-verified test refs.

### D29/D30 UI sources
- Structured per-technology citations (`CITATIONS`: standard/edition/
  locator/retrieved/verification_status) added to `assumptions.py`,
  generated from the YAML registry and parity-tested both ways
  (`test_d29_citations_parity_with_yaml`).
- `GET /api/assumptions` now serves `citation` per technology.
- New `/help/assumptions` page renders the registry from the API (linked
  from Help index); e2e spec visits it + axe (CI-executed).
- Report appendices (HTML/XLSX/DOCX/PDF) replaced raw inputs-JSON dumps
  with structured "Assumptions & citations" blocks (registry version,
  technology citation, key inputs). Proven by
  `test_d29_report_html_has_citation_appendix_not_raw_json`.

## Evidence
- Pre-fix: coverage checker exit 1 (levelized/savings branches);
  D32 parser absent (ImportError in proving tests); mypy 133 errors.
- Post-fix: **228 passed** (194 at first close + 34 extension); coverage bar PASS all 7 packages + core/routers/main; mypy
  --strict clean (48 files); gate **28/29** (only D33 by design);
  frontend lint/typecheck/unit/format/build clean (in gate).
- CI execution: **GitHub Actions run 53024794056 — BOTH JOBS GREEN**
  (ubuntu: all backend/frontend gates + Playwright/axe + PostgreSQL-16
  smoke; windows-latest: start.bat bootstrap + health/login smoke).
  First-green required a shakedown series, each defect found by the
  workflow itself and fixed with evidence:
  1. setuptools package discovery missing -> editable install failed
     (`[tool.setuptools.packages.find]` added; reproduced locally).
  2. `uvloop` in the lockfile lost its `sys_platform != "win32"` marker
     (pip-freeze drops it) -> Windows pip install failed; marker restored.
  3. jsdom@31 requires Node ^22.22.2 || ^24.15.0 || >=26; CI Node 20
     killed the vitest pool (reproduced with Node 20.20.2 locally) ->
     CI on Node 22 + `engines` floor declared in package.json.
  4. `start.bat`: `npm --prefix frontend` resolved to the repo root on
     Windows (ENOENT package.json) -> pushd frontend + plain npm.
  5. Playwright strict-mode violations in the e2e spec (getByText/radios
     matching multiple elements) -> `.first()` locators.
  6. Real axe violations on /finance: scrollable-region-focusable
     (.tablewrap/.formula now tabIndex=0 with focus ring; all 13 raw
     tablewrap divs swept) + nested-interactive (Plotly `staticPlot`
     removes the modebar nested in role=img).
  7. CardTitle rendered a `<div>` -> login "EEFA sign-in" was not a
     heading; CardTitle is now a real heading (h1 on login).
  8. Windows: servers started by start.bat in an earlier step die with
     that step's process tree on Windows runners (zero python/node
     processes at probe time) -> smoke step launches in-step.

## Phase D extension — coverage bar over core + routers + main (user-approved)

`scripts/check_coverage.py` buckets extended (`core`, `routers`, `main`)
at the same ≥85% lines / ≥75% branches bar, in-gate and in CI.
Failing-before (pre-extension suite): core 89.3/65.5, routers 69.5/36.7,
main 81.2/50.0 — checker exit 1. Fixed by 34 tests in
`backend/tests/test_phase_d_coverage_ext.py` (carriers/levelized/savings
routers incl. error branches, secondary calc endpoints, all report
formats + block fallbacks, projects/system branches, auth middleware
rejections, error-envelope handlers, config URL/secret branches, db
rollback/reset/postgres-engine/seed-password branches, app lifespan
with and without the outbox worker).
Passing-after: **core 99.2/91.4, routers 99.0/96.1, main 96.9/83.3**;
suite **228 passed**; gate 28/29 (D33 only).
Measured but outside the agreed bar scope (recorded, not waived):
repositories.py 82.7/53.8, outbox.py 79.1/65.4, cli.py 0/0 at extension
time — candidates for a future bar extension.

## Deferred (recorded, not waived)
- F9 (frontend explicit-any typing), F10 (set-state-in-effect refactor):
  remain tracked in docs/DEFECTS.md (not Phase D plan items).
