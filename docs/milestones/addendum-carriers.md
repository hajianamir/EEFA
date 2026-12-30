# Milestone record — Addendum A: Multi-Carrier Energy Coverage & Savings Tab

Date: 2026-12-30 · Branch: `arena/f3e245a4-eefa` · Status: **implemented & verified** (pending user review per A11/§13 pause rule)

## Delivered

- **Backend carriers package** (`backend/app/modules/carriers/`): `base.py` canonical
  `CarrierBase` (A2) + 22 registered carriers — electricity; water_seawater,
  water_wastewater, water_well, water_river, water_brackish, water_rain; gas_natural;
  air_compressed; fuel_diesel/gasoline/kerosene/lpg/hfo/coal/petcoke/biodiesel/ethanol/saf;
  hydrogen (grey/blue/green pathways); heat; cooling.
- **Savings package** (`backend/app/modules/savings/`): legacy `carrier_savings` kept;
  `aggregate_savings()` produces per-carrier breakdown + `finance_ready_carrier_savings`
  (consumed directly by `build_cashflow` → NPV/IRR/DSCR/LLCR), carbon coupling
  (additional tCO₂e/yr + revenue) and VALCOE coupling notes.
- **API v1** (`backend/app/main.py`): `GET /api/v1/carriers`, `GET /{id}/schema`,
  `POST /{id}/preview` (side-effect free), `POST /{id}/calculate` (emits
  `savings.completed`), `POST /api/v1/savings/aggregate`, `POST .../save-as-scenario` (201),
  `GET /api/v1/savings/{scenario_id}`, `POST .../export` (real XLSX/PDF with
  Assumptions & Citations sheet). Generic `water` → 400 with mandatory-source message.
- **Frontend Savings tab** rebuilt (A6): multi-select carrier cards grouped by family,
  schema-driven sectioned inputs (baseline/project/technical/regulatory/financial) with
  units, hints, citations and inline range validation, unit toggles (display-only
  conversion), debounced live preview (600 ms), carrier-specific extras + trace panels,
  scenario comparison table, tornado sensitivity (±20% tariff PV swing), Run Professional
  Calculation, Save as Scenario, XLSX/PDF export, busy/progress states, WCAG-oriented
  labels/aria, dark/light tokens, per-carrier Help links.
- **Integration (A4):** `savings.completed` Outbox events on calculate/aggregate/save/export;
  finance cash flow includes all carrier savings; reports (HTML/XLSX/DOCX/PDF) gained a
  **Multi-Carrier Savings** section + warnings in assumptions appendix, never conflating carriers.
- **Tests (A10):** 19 new tests in `backend/tests/test_carriers.py` — registry completeness,
  water-source guard, schema completeness, hand-computed goldens for electricity, seawater,
  wastewater, well pumping (ρgH/η), river e-flow warning, gas standard-volume + EF,
  compressed air, diesel IPCC EF, hydrogen round-trip/boil-off, heat COP, tiered tariff,
  out-of-range-warning behaviour, aggregation reconciliation, cash-flow & carbon integration.
  Suite: **39 passed**.
- **Docs (A10):** `docs/STANDARDS.md` addendum mapping; `docs/help/carriers/*.md` (7 files +
  index); in-app Help articles `carrier-electricity/water/gas/air/hydrogen/heat/cooling/fuels`;
  `docs/USER_MANUAL.pdf` regenerated with multi-carrier section; this milestone; CHANGELOG.

## Verification

- `pytest backend/tests -q` → 39 passed.
- `npm run build` → success (24 routes).
- Live smoke (TestClient + local servers): registry count 22; generic water blocked (400);
  seawater/well/gas/air/H₂/diesel previews golden; aggregate year-1 USD 420,000 on the
  reference 3-carrier case; save-as-scenario → GET round-trip; Outbox shows
  `savings.completed` + `scenario.created`.
- Playwright/axe Savings E2E: spec added to `frontend/tests/e2e.spec.ts` (runs in CI with
  Playwright installed; sandbox has no browser — recorded honestly).

## Known deviations / next steps

- Indicative EFs (biofuels, H₂ pathways, petcoke) flagged in-schema; replace with certified values.
- Z-factor defaults to 1.0 (documented <0.5% at distribution pressures).
- Playwright execution pending CI; Windows `start.bat` verification still pending clean host.
