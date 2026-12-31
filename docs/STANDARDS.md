# EEFA — Standards Register

Mapping each standard/reference to the module(s) that implement it and to the test that
verifies it. Full research notes: `docs/RESEARCH_FOUNDATION.md`.

| Standard / reference | Edition | EEFA modules | Implementation hook | Verification |
|---|---|---|---|---|
| OECD-NEA/EPRI The Costs of Generating Electricity | 2025 (DOI 10.82155/gg37-nc83) | Core valuation (`lcoe`, `lcoe_for_technology`) | Discounted cost ÷ discounted generation; NEA medians seeded in ENGINEERING defaults | `test_irena_defaults_near_published`, hand-calc golden test |
| IRENA Renewable Power Generation Costs | 2024 | Assumption library, LCOE | `TECHNOLOGIES` defaults with per-row source strings | defaults within 35% of published LCOE |
| IEA VALCOE | 2020 methodology | `valcoe` | Energy/capacity/flexibility adjustments vs system average; flexibility capped at peaking fixed-cost recovery | `test_valcoe_identity` |
| EN 17463 (VALERI) | 2021-12 | Finance/appraisal, scenarios | NPV at WACC imputed rate (primary criterion), sensitivity + 3-scenario support, real payment flows only | `test_wacc_capm`, sensitivity tests |
| ISO/TS 14076:2025 | Ed.1 2025-06 | eTEA documentation, environmental, reports | Assumptions appendix in every report; LCA indicators (GWP, EPBT, water) | `test_environmental_and_climate`, report tests |
| ISO 14040/14044 | current | Environmental | Lifecycle GWP/water per MWh (screening-level) | environmental tests |
| ICVCM CCP + Assessment Framework | current (VCS v5 eligible 2026) | Carbon | `CCP_APPROVED_METHODOLOGIES` allow-list; additionality; uncertainty & buffer deductions | `test_carbon_ccp_and_direct_measurement` (API 422 on violation) |
| Verra VCS v5 / Gold Standard | 2025/2026 | Carbon, MRV | Direct-measurement enforcement for DACCU/nature-based; MRV stage machine | carbon tests |
| BIS Project Genesis 2.0 | 2022 | CBDC settlement | Tokenise → DvP atomic settlement simulation; hash-chained ledger | `test_cbdc_settlement_atomic` |
| IFRS 9/7 (nature-dependent electricity amends) | IASB Dec 2024, eff. 1 Jan 2026 | Reporting | Report structure/help text: own-use net-purchaser (≤12 mo), variable-nominal hedging, IFRS 7 disclosure blocks | report content test (docx/xlsx generation) |
| IPCC AR6 SSP-RCP | AR6 | Climate resilience | SSP1-1.9…SSP5-8.5 loss/opex multipliers; adaptation CBA | `test_environmental_and_climate` |
| WCAG 2.2 AA / EN 301 549 | WCAG 2.2; EN 301 549 cl.9 | Frontend | Labelled controls, aria-describedby errors, focus-visible, ≥24px targets (40px controls), table scope/caption, chart text alternatives, consistent help (?) | build + manual checklist in COMPLIANCE_REPORT.md |
| GRI Standards | current | Reporting | Sustainability indicators surfaced (GWP, water, carbon credits) in reports | environmental report section |
| ISO/IEC 25010 | current | Whole system | Modularity, testability, documented public APIs | pytest suite structure |

## Formal deviations

| Mandate | Decision (2026-12-30, approver) | Implemented instead | Rationale |
|---|---|---|---|
| Clerk / Auth.js authentication (original brief) | **Deviation approved** — do not adopt | Self-issued HS256 JWT + PBKDF2 (240k iterations) + RBAC (analyst/reviewer/manager) in `backend/app/core/security.py` | EEFA is an offline, single-machine Windows application (`start.bat`, local SQLite/Postgres). Clerk is an external SaaS (account, network dependency, vendor lock-in) and contradicts the offline-first design. Auth.js (self-hostable) was considered; the JWT implementation already provides login, role claims, 401/403 semantics and audit attribution with test coverage, so swapping providers would be churn with no requirement change. Revisit trigger: a hosted multi-tenant deployment requirement. |

## Library licenses (pinned stack)

fastapi (MIT) · uvicorn (BSD) · pydantic (MIT) · openpyxl (MIT) · python-docx (MIT) ·
reportlab (BSD) · pytest (MIT) · httpx (BSD) · next/react (MIT) · plotly.js-dist-min (MIT) ·
zustand (MIT) · typescript (Apache-2.0). Optional/not-pinned with justification:
numpy-financial (latest needs Python ≥3.13 → native implementation used instead),
PyPSA/PuLP/statsmodels/Prophet/pvlib/web3.py (registry extension points, fallbacks shipped).

## Addendum A — Multi-carrier standards mapping (A7)

Every default heating value, emission factor, energy intensity and leakage rate in the
carrier registry carries a citation in its schema `source` field (surfaced in the UI,
the calculation trace, and the XLSX "Assumptions & Citations" sheet). No default is used
without a citation (A11). Key anchors used for golden tests (`backend/tests/test_carriers.py`, ±2%):

| Domain | Standard / source | Used for | Evidence |
|---|---|---|---|
| Water services | ISO 24510/24511/24512/24513; WHO GDWQ; EU Drinking Water Directive | Source-specific carriers; mandatory source selection | `water.py`, `test_generic_water_rejected_source_mandatory` |
| Desalination energy | IRENA/IEA-ETSAP Tech Brief I12 (RO 3.5–5.0 kWh/m³ 2012; MSF 2.5–3.5 kWh_el + ~80 kWh_th/m³); SWRO reviews (modern 2.5–4.0, thermo. min ≈1.07 @35 g/L, 50% rec.) | SEC defaults 4.2→3.0, range warning 2.0–5.0 | `test_seawater_golden` |
| Wastewater energy | IBNET benchmarking (core avg 0.89, ≥secondary 0.76, primary 0.36 kWh/m³); WEF MOP 32 | Intensity 0.89→0.55, biogas recovery | `test_wastewater_golden` |
| Groundwater pumping | ρgH/(3.6e6·η) hydraulics; safe-yield constraint | Head/efficiency defaults; sustainability warning | `test_well_pumping_energy_golden`, `test_well_safe_yield_warning_not_error` |
| Surface water | Environmental-flow reserve; seasonal availability | Usable-flow warning | `test_river_eflow_warning` |
| Water loss | AWWA M36 | Loss-rate defaults 15%→8% | schema sources |
| Natural gas | ISO 6976:2016 (15 °C, 101.325 kPa); ISO 12213 / AGA-8 (Z); pure-CH₄ HHV 37.7/LHV 34.0 MJ/Sm³ | V_std correction; LHV 35.4 default, warning 33.0–37.0 | `test_gas_standard_volume_golden` |
| Fugitive gas | IPCC 2006 Vol.2 Ch.4; IEA Methane Tracker; AR6 fossil-CH₄ GWP100 29.8 | Segment leakage; EF = 56.1×LHV + leak term | gas extras |
| Compressed air | ISO 11011; ISO 8573; DOE Sourcebook (SP bands @100 psig; leaks 20–30%, target <10%); CAGI | SP 6.7→5.7 kW/(m³/min); leak 25%→8% | `test_compressed_air_golden` |
| Fuels | IPCC 2006/EFDB Tier-1 NCV & CO₂ (diesel 43.0/74.1, gasoline 44.3/69.3, jet 44.1/71.5, LPG 47.3/63.1, HFO 40.4/77.4, coal 25.8/94.6 GJ/t, kg/GJ); EN 590/EN 228; ISO 8217; ASTM D240/D4809 | Per-fuel defaults ±10% NCV warning | `test_diesel_golden_ipcc` |
| Biofuels | EU RED II typical lifecycle values (indicative) | Biodiesel/ethanol/SAF lifecycle EFs; biogenic memo | `fuels.py` |
| Hydrogen | IEA Global Hydrogen Review 2024 annex (electrolysis 66%, SMR 76%, SMR+CCUS 69% LHV; liquefaction 6 kWh/kg; boil-off tanker 0.60%/d, terminal 0.07%/d); ISO 19880-1; ISO/TS 19883 | Pathway presets; round-trip; boil-off | `test_hydrogen_golden` |
| Heat & cooling | ISO 52000 EPB; ASHRAE 90.1/15 & chiller standards; IEA DHC benchmarks | COP/EER with temperature level; TR conversions | `test_heat_golden` |
| Units | ISO 80000; NIST SP 811 | Canonical + alternative units, conversion factors | `convert_units` |
| Water footprint | ISO 14046 | Water-carrier reporting context | help articles |

Caveats recorded honestly: biofuel lifecycle EFs and hydrogen pathway EFs are
**indicative ranges** (certified supplier values required for claims); petcoke
NCV/EF is an indicative EFDB-range value (verify by assay); compressed-air SP
uses full-load-equivalent values (state load factor); Z-factor defaults to 1.0
at distribution pressures (<0.5% error). T/SZFCC 013-2025 remains pending
primary-text verification (unchanged from main spec).

## Addendum B — Specialized levelized-cost metrics (B3 mapping)

All six metrics live in `backend/app/modules/levelized/` (pure formulas in `formulas/`),
share `LevelizedMetricBase`, publish `levelized.completed` (+ `lcow.completed` /
`lcoh_h2.completed`) Outbox events, and feed Finance (saved-scenario margin lines),
Carbon (carbon_ready intensities) and Reports ("Levelized Costs" section). Currency is
USD app-wide (spec EUR examples map 1:1 in structure). Every default carries a schema
citation; reference tests are in `backend/tests/test_levelized.py` (32 tests).

| Metric | Standard / source (verified 2026-12-30) | Mapping / evidence |
|---|---|---|
| LCOH-Heat | IEA SHC Task 54 Info Sheet A01 eq.(1) + German SFH reference (solar 13.9, conventional 11.9 EURct/kWh); IEA SHC Task 71; VDI 2067; DIN EN 832 | `formulas/lcoh_heat.task54_lcoh`; goldens `test_task54_solar_golden`, `test_task54_conventional_golden` (±2%) |
| LCOH-H2 | IEA Global Hydrogen Review 2024 (green gap 1.5–8 USD/kg today, 2030 NZE 2–9 USD/kg; ALK ~2000 / PEM ~2450 USD/kW installed non-China; η annex electrolysis 66%, SMR 76%, SMR+CCUS 69%); DOE H2A; ISO 19880-1; ISO/TS 19883 | `formulas/lcoh_h2` (stack annualization); range tests vs IEA bands |
| LCOF | IEA low-carbon fuel methodology; RSC Energy & Environmental Science LCOF framing (Kocher et al. 2026); ISO 8217; EN 590/EN 228; ASTM D240/D4809 | `formulas/lcof` (LHV denominator + allocation); consistency test ±0.1% |
| LCOW | ISO 24510/24511/24512/24513; WHO GDWQ; NREL/NAWI WaterTAP3 ((CAPEX×CRF+OPEX)/yield; Ashkelon 0.53, Tampa 0.66, Carlsbad 1.61 USD/m³); IEA/IRENA SEC benchmarks; AWWA M36; ISO 14046 | `formulas/lcow` (CRF + NPC); SWRO reference case in published 0.4–1.0 USD/m³ band |
| LCOA | IRENA/AEA Innovation Outlook: Renewable Ammonia 2022 (grey 110–340, blue 170–465, green ~720 USD/t best sites; H2 ≈90% of green cost; CCS mitigation 60–90 USD/tCO2); IEA ammonia methodology; DOE H2A; ISO 5789/ISO 710 (anhydrous ammonia spec; ISO 11135 excluded as non-applicable per B3) | `formulas/lcoa`; grey/green cases inside IRENA bands |
| LCOEx | Kocher, Rajan, Woods, Parker, Woolsey & Menon, "The levelized cost of exergy", Energy Environ. Sci. 2026, 19, 460–477 (DOI 10.1039/D5EE05267J; Table 1: NG 1.37, grey H2 2.60, blue H2 3.95, green H2 14.3, grey NH3 8.53, green NH3 16.1 cents/kWh_ex); Szargut, Morris & Steward 1988 Model II chemical exergy (H2 236,100; CH4 831,650; NH3 337,900 kJ/kmol at 298.15 K/1.01325 bar); ISO 13602-2:2006 | `formulas/lcoex`; identities electricity=LCOE (±0.1%), heat=LCOH/f_e, Kocher NG (±2%) |
| Cross-cutting | ISO/TS 14076 (eTEA assumptions appendix); EN 17463 (NPV/WACC/sensitivity reuse); ISO 80000 (units); ISO/IEC 25010 (quality) | trace/citations/warnings/assumptions on every result |

**Documented conventions/deviations (honest):**
- B8.4's phrase "LCOEx for heat equals LCOH × (1 − T₀/T)" conflicts with B2.6/Kocher
  (LCOEx = LCOE/f_e). Implemented per Kocher/B2.6 physics: **LCOEx_heat = LCOH / (1 − T₀/T)**.
- Kocher Table 1 uses H2 specific exergy 38.50 kWh_ex/kg (HHV-basis convention);
  EEFA uses Szargut Model II 32.53 kWh_ex/kg (LHV-consistent). CH4 (14.40 vs 14.36)
  and NH3 (5.511 exact) agree; the H2 delta is documented in help/docs.
- LCOEx system term implements CRF·(CAPEX + PV(OPEX)) (Kocher eqn form; identical to
  (CRF·CAPEX+OPEX) for level OPEX) rather than CRF×undiscounted ΣOPEX.
- Indicative presets (SOEC/AEM CAPEX, DAC CO2 cost, produced-water treatment) are
  flagged in-schema; certified/site values replace them for claims.
