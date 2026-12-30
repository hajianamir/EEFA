# Levelized Costs — Quick-Start Guide (Addendum B)

The **Levelized Costs** tab (`frontend/app/levelized/`) computes six product-specific
levelized metrics, each a first-class backend module under
`backend/app/modules/levelized/` with pure formulas in `formulas/`.

| Metric | Canonical output | Selector (mandatory) |
|---|---|---|
| LCOH-Heat | USD/kWh_th | technology + temperature grade + heat-source type |
| LCOH-Hydrogen | USD/kg_H2 | pathway + electricity source |
| LCOF | USD/MWh_LHV | pathway + carbon source + allocation method |
| LCOW | USD/m3 | water source type |
| LCOA | USD/t_NH3 | pathway + H2 source (on-site/purchased) |
| LCOEx | USD/kWh_ex | output form (+ T0, p0 reference environment) |

## Workflow
1. **Select a metric card** — inputs, units, defaults and notes rebuild from its schema.
2. **Choose technology/pathway/source** — presets (efficiency, CAPEX, consumptions) update;
   mandatory selections block calculation with a clear English error when missing (B10).
3. **Enter data** — unit toggles convert display only (kg↔tonne, kWh↔MWh↔GJ, m³/day↔m³/yr).
4. **Live preview** (debounced) — value + unit + boundary, exergy factor, carbon intensity,
   annual output, warnings with citations, full trace (CAPEX/OPEX/CRF/denominator).
5. **Cross-metric comparison** — tick metrics to compare; the **LCOEx column** is the only
   thermodynamically legitimate cross-form comparison. Never compare raw units across metrics.
6. **Chain LCOEx** — paste a saved scenario id from any metric: LCOEx_in = value ÷ exergy factor.
7. **Run Professional Calculation** — publishes `levelized.completed` (+ `lcow.completed` /
   `lcoh_h2.completed`) to the Outbox → Finance NPV/IRR/DSCR, Carbon, Reports.
8. **Save as Scenario** — optional product price injects a finance margin line into project cash flow.
9. **Export XLSX/PDF** — result + trace + Assumptions & Citations (every default's source).

## Rules (B10)
- Never report a value without its **unit and boundary** (both printed on every result).
- No default without a citation in `docs/STANDARDS.md`; overrides recorded in assumptions/audit.
- LCOEx always shows **exergy factor + reference environment (T0, p0)**.
- Out-of-range inputs warn (not error) with citation; warnings land in the report appendix.
- Multi-product allocation method must be explicitly selected — never silent.

Detail: [lcoh-heat.md](lcoh-heat.md) · [lcoh-h2.md](lcoh-h2.md) · [lcof.md](lcof.md) ·
[lcow.md](lcow.md) · [lcoa.md](lcoa.md) · [lcoex.md](lcoex.md) · In-app Help: `/help/levelized-guide`
