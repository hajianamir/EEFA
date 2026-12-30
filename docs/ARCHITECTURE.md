# EEFA Architecture

Modular monolith. Backend: FastAPI routes (`backend/app/main.py`) → service/engine
(`backend/app/engine.py`, one function family per §5 module) → repository (SQLite
default; Postgres via `EEFA_DB`/SQLAlchemy swap — see RESEARCH_FOUNDATION §4).
Cross-module writes go through `emit()`: an **Outbox** row and an **Audit** row in the
same DB transaction (who/when/what), satisfying §4.3 without a message broker.

```
frontend (Next.js App Router, TS strict) ──/api proxy──▶ FastAPI ──▶ engine.py
                                                              └────▶ repository (projects/scenarios/outbox/audit)
Reports: DOCX (python-docx) · PDF (reportlab) · XLSX (openpyxl) · HTML
```

Module map (§5 → code): 5.1 `lcoe/valcoe/firm_lcoe/lcos` · 5.2 `carrier_savings` ·
5.3 `carbon_credits/cbdc_settlement/mrv_next_stage` · 5.4–5.5 `build_cashflow`
(NPV/IRR/MIRR/payback/DSCR/LLCR/ROIC, annuity+sculpted debt, tax/depreciation/ITC-PTC,
escalation, working capital), `wacc/capm` · 5.6 `sensitivity/monte_carlo` (+VaR/CVaR) ·
5.7 `rov_tree` (ENPV) · 5.8 `proforma` (balancing IS/CF/BS) · 5.9 `environmental` ·
5.12 `dispatch` · 5.13 `holt_forecast/predictive_maintenance_cost` · 5.14 `climate_resilience/
supply_chain_risk` · 5.15 `nasa_power_url/pvgis_url` · 5.16 `gis_geojson` · 5.17
`TECHNOLOGIES`+`ASSUMPTION_VERSION` · 5.18 projects/scenarios/compare, SSE MC ·
5.19 roles (analyst/reviewer/manager header `x-user-role`, manager-only approval).
5.10/5.11: `portfolio_optimize`, `mcda`; PyPSA/PuLP are registry extension points with
shipped fallbacks (see STANDARDS.md justification).

Frontend: design tokens in `globals.css` (light/dark, WCAG-checked pairs), Plotly charts
with `role="img"` + `aria-label` text alternatives (Recharts removed Phase C), TanStack
Query/Table data grids, accessible tables (`scope`, caption), labelled forms with
`aria-describedby` hints, skip link, focus-visible rings, SSE progress for Monte Carlo.
Auth is a JWT stored client-side and sent as a Bearer token (login at `/login`); heavy
views are single-page; code-split via Next build.

Windows delivery: `start.bat`/`stop.bat` (§4.4) — prerequisite detection/install
(Python 3.12+ via winget/py launcher, Node LTS), venv + pinned installs, build, launch,
browser open, `logs/bootstrap.log`. SQLite fallback path is logged when PostgreSQL is
not provisioned unattended.

## Update 1.1.0 — modular restructure (review response)
Backend implementation now lives in `backend/app/modules/` — one package per spec
section (assumptions §5.17, valuation §5.1, savings §5.2, carbon §5.3, finance §5.4/5.5,
risk §5.6, rov §5.7, environmental §5.8/5.9, operations §5.12/5.13, climate §5.14,
decision §5.11, connectors §5.15/5.16, reporting §6), registered in `MODULES`
(`GET /api/modules`); `app/engine.py` is a re-export facade. Frontend is a routed
multi-page app (Next App Router, 24 routes) with a sidebar organised by spec section,
a shared Technology/Carrier context (Zustand) that dynamically swaps parameter fields,
units and defaults per selection, shared components in `frontend/components/`, and a
comprehensive per-module Help Center at `/help/<slug>`.
