# Energy Economy & Financial Analysis (EEFA)

Techno-economic analysis platform for energy investments: LCOE / VALCOE / Firm
LCOE / LCOS, full project finance (NPV, IRR, DSCR, LLCR, sculpted debt), carbon credits
under ICVCM CCP rules with simulated CBDC settlement, Monte Carlo risk, real options,
pro-forma statements, environmental (Social LCOE) analysis, dispatch/forecasting,
climate resilience, and DOCX/PDF/XLSX/HTML reporting with an in-app Help Center.

## Quick start (Windows, one click)

Double-click **`start.bat`** — it installs Python 3.12+ and Node.js LTS if missing
(silent, official sources; checksum verification where the installers expose it),
creates the Python venv from the pinned lockfile, installs frontend dependencies,
builds the frontend, starts backend (:8000) + frontend (:3000), opens your browser,
and logs every step to `logs/bootstrap.log`. **`stop.bat`** shuts everything down cleanly.
Database: embedded SQLite is provisioned automatically (documented fallback);
PostgreSQL can be substituted via `EEFA_DB` (see `docs/ARCHITECTURE.md`).

## Quick start (developers, any OS)

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.lock
.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000 &
npm --prefix frontend install && npm --prefix frontend run dev   # http://localhost:3000
.venv/bin/python -m pytest backend/tests -q                     # test suite
```

## Layout

`backend/app/engine.py` (calculation-engine facade over `backend/app/modules/`) ·
`backend/app/main.py` (composition root) + `backend/app/routers/` (HTTP routes) ·
`backend/app/core/` (config, typed SQLAlchemy models, security/JWT, logging) ·
`backend/app/repositories.py` + `outbox.py` (transactional persistence) ·
`frontend/app` (Next.js UI) · `docs/` (STANDARDS, STANDARDS_CLAIMS_MATRIX, ARCHITECTURE,
COMPLIANCE_REPORT, milestones) · `start.bat`/`stop.bat` · `scripts/check_compliance.py`.

## Standards

OECD-NEA/EPRI 2025 · IRENA 2024 · IEA VALCOE · EN 17463 VALERI · ISO/TS 14076:2025 ·
ICVCM CCP / Verra VCS v5 / Gold Standard · BIS Project Genesis · IFRS 9/7 (Dec-2024
amendments) · IPCC AR6 SSP · WCAG 2.2 AA / EN 301 549 (accessibility features implemented;
automated axe verification is CI-bound — see `docs/STANDARDS_CLAIMS_MATRIX.md` row 13).
Details: `docs/STANDARDS.md`.

> Simulation notice: carbon/CBDC settlement is modelled (hash-chained ledger, DvP logic)
> — no real registry, blockchain or CBDC transaction is executed.
