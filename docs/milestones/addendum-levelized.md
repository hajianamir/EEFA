# Milestone record — Addendum B: Specialized Levelized Cost Metrics

Date: 2026-12-30 · Branch: `arena/f3e245a4-eefa` · Status: **implemented & verified** (pending user review per B10/§13 pause rule)

## Delivered
- **Backend** `backend/app/modules/levelized/`: `base.py` (`LevelizedMetricBase`: schema/presets/validation-with-mandatory-selectors/describe/run envelope with value+unit, boundary, trace, citations, warnings, assumptions, carbon_ready, finance_ready, lcoex), pure `formulas/` (Task54 + CRF heat, H2 stack annualization, LCOF allocation, LCOW CRF/NPC, LCOA, LCOEx Carnot/Szargut/chaining), six metric subpackages (18 heat technologies, 12 H2 pathways, 10 fuel pathways, 12 water sources, 9 ammonia pathways, 4 exergy output forms).
- **API v1**: `GET /api/v1/levelized`, `/{id}/schema`, `/{id}/preview`, `/{id}/calculate`, `/lcoex/from-upstream`, `/save-as-scenario` (201, finance margin injection), `GET /{scenario_id}`, `/export` (XLSX/PDF). Events: `levelized.completed` for all six + `lcow.completed`/`lcoh_h2.completed`.
- **Frontend** `/levelized` tab (+ sidebar group): 6 metric cards, schema-driven sectioned inputs with pathway-driven presets, unit toggles, debounced live preview (value/boundary/exergy/carbon/output + trace table + citations), cross-metric comparison table + LCOEx chart, LCOEx chaining panel, Run Professional Calculation, Save as Scenario (with product-price finance margin), XLSX/PDF export, per-metric Help links, WCAG labels/aria-live.
- **Integration**: LCOW/LCOH-H2 → LCOA on-site H2 (selector + chained price), LCOH-H2 → LCOF feedstock, LCOE/upstream → LCOEx; saved scenarios inject `carrier_savings` margin lines into `build_cashflow` (NPV/IRR/DSCR); carbon_ready intensities on fossil metrics; Reports gained "Levelized Costs" section (all formats) with appendix citations.
- **Tests**: 32 new (`test_levelized.py`) — Task54 goldens (13.9/11.9 ct/kWh reproduced), CRF hand-calcs, IEA H2 bands (green 4.46, grey ~1.7 USD/kg), stack annualization exact, allocation consistency ±0.1% ×3 methods, SWRO reference (0.70 USD/m³ in published band) + product-vs-feed audit, well ρgH/η, grey/green/blue LCOA vs IRENA bands, LCOEx identities (electricity ±0.1%, Carnot ×3, Kocher NG Table-1 ±2%, Szargut values), chaining hand-calc, API events, save→chain→finance NPV direction, report section. **Suite: 71 passed.**
- **Docs**: STANDARDS.md Addendum B mapping (incl. two documented convention corrections: LCOEx_heat = LCOH/f_e per Kocher vs B8.4 wording; Szargut vs Kocher H2 exergy basis), 7 in-app Help articles + `docs/help/levelized/`, COMPLIANCE rows 18–25, USER_MANUAL regenerated, E2E spec extended.

## Verification
- `pytest backend/tests -q` → 71 passed. `npm run build` → success (25 routes incl. /levelized).
- Live smoke: 6 metrics listed; H2 preview/calculate; save heat scenario (201, finance injection reported); from-upstream chain value/f_e/η verified; Outbox shows levelized.completed + lcoh_h2.completed; LCOW missing-source blocked (422); XLSX export 200.
- Playwright/axe: spec added (CI execution pending; no browser in sandbox — recorded honestly).

## Deviations / notes
- Currency USD app-wide (spec EUR maps structurally). Indicative presets flagged in-schema (SOEC/AEM CAPEX, DAC cost, produced water). Windows start.bat clean-host verification still pending.
