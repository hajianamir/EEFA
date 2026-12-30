# Energy Economy & Financial Analysis (EEFA)

Production-grade techno-economic analysis for energy investments: LCOE / VALCOE / Firm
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

`backend/app/engine.py` (calculation engine, one function family per module) ·
`backend/app/main.py` (FastAPI: API, repository, outbox/audit, reports, SSE) ·
`frontend/app` (Next.js UI) · `docs/` (STANDARDS, RESEARCH_FOUNDATION, ARCHITECTURE,
COMPLIANCE_REPORT, USER_MANUAL.pdf) · `start.bat`/`stop.bat`.

## Standards

OECD-NEA/EPRI 2025 · IRENA 2024 · IEA VALCOE · EN 17463 VALERI · ISO/TS 14076:2025 ·
ICVCM CCP / Verra VCS v5 / Gold Standard · BIS Project Genesis · IFRS 9/7 (Dec-2024
amendments) · IPCC AR6 SSP · WCAG 2.2 AA / EN 301 549. Details: `docs/STANDARDS.md`.

> Simulation notice: carbon/CBDC settlement is modelled (hash-chained ledger, DvP logic)
> — no real registry, blockchain or CBDC transaction is executed.
