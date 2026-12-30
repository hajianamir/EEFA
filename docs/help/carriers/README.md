# Multi-Carrier Savings — Help Index (Addendum A)

EEFA treats every energy carrier as a first-class module under
`backend/app/modules/carriers/`, registered in `CARRIER_REGISTRY` and enumerated
dynamically by `GET /api/v1/carriers`. The Savings tab
(`frontend/app/savings/`) builds its carrier cards, units and input forms from
this registry — never from a hard-coded list.

**Universal interface** (`CarrierBase`, `carriers/base.py`): `carrier_id`,
display name, canonical + alternative units, standards, cited defaults, and
abstract `convert_units`, `baseline_consumption`, `project_consumption`,
`technical_losses`, `unit_cost_curve`, `emission_factor`, `energy_intensity`,
`describe`.

**Professional method (A3.2)** for every carrier:
Gross = Baseline − Project · Net = Gross + Gross×(loss_base − loss_proj) ·
Year-1 = Net×Tariff₁ (or tiered Δcost) · PV = Σ Year-1(1+esc)ᵗ/(1+r)ᵗ⁺¹ ·
CO₂e = Net×EF · Payback = CAPEX/Year-1 · NPV_measure = PV − CAPEX.

| File | Carriers |
|---|---|
| [electricity.md](electricity.md) | electricity |
| [water.md](water.md) | seawater, wastewater, well, river, brackish, rain |
| [gas.md](gas.md) | natural gas |
| [compressed-air.md](compressed-air.md) | compressed air |
| [fuels.md](fuels.md) | diesel, gasoline, kerosene/jet, LPG, HFO, coal, petcoke, biodiesel, ethanol, SAF |
| [hydrogen.md](hydrogen.md) | hydrogen (grey/blue/green) |
| [heat-cooling.md](heat-cooling.md) | heat, cooling |

Rules (A11): water source type is mandatory (generic `water` is rejected);
values outside published ranges warn (never silently error) and the warning is
recorded in the report assumptions appendix; carriers are never conflated —
finance aggregation keeps a per-carrier breakdown.
