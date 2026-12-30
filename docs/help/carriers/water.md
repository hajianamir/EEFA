# Water carriers (source-specific, canonical unit **m³**)
Water source type is **mandatory**. Generic `water` returns an explicit error listing
`water_seawater, water_wastewater, water_well, water_river, water_brackish, water_rain`.
Alternatives: L, kL, MG (3,785.41 m³), kgal (3.78541 m³).

## Seawater desalination (`water_seawater`)
SWRO vs thermal MSF/MED recorded in `thermal_process`. Defaults: feed TDS 35,000 mg/L
(published 30,000–40,000), recovery 0.42→0.50, SEC 4.2→3.0 kWh/m³ (modern SWRO
2.5–4.0; IRENA/IEA-ETSAP: RO 3.5–5.0, MSF electricity 2.5–3.5 + ~80 kWh_th/m³).
Extras: brine volume (salt balance), brine salinity, membrane cost/m³.
SEC outside 2.0–5.0 kWh/m³ warns (published range, A11).

## Municipal wastewater & reuse (`water_wastewater`)
Treatment level (secondary/tertiary), energy intensity default 0.89→0.55 kWh/m³
(IBNET core avg 0.89; ≥secondary 0.76 vs primary-only 0.36; WEF process tables),
biogas recovery 0.05→0.15 kWh/m³, reuse value USD/m³. Extras report net intensity
and recovered energy.

## Well / groundwater (`water_well`)
Pumping energy from hydraulics: E = ρgH/(3.6e6·η) kWh/m³ (ρ=1000 kg/m³).
Defaults: head 80→60 m, wire-to-water efficiency 0.65→0.75. **Safe-yield constraint:**
project abstraction above aquifer safe yield raises a sustainability warning.

## River / surface water (`water_river`)
Seasonal availability factor (default 0.85; <0.70 warns), environmental-flow reserve,
usable flow = available − reserve (exceeding it warns), treatment level.
Conventional treatment intensity 0.35→0.25 kWh/m³ (literature 0.2–0.4).

## Brackish & rainwater (`water_brackish`, `water_rain`)
BWRO SEC 1.6→0.9 kWh/m³ (published 0.5–3.5); rainwater harvesting displacing mains supply.

**Standards:** ISO 24510/24511/24512/24513; WHO Drinking-water Guidelines; EU Drinking
Water Directive; AWWA M36; FAO irrigation water use; ISO 14046; IEA/IRENA water-energy benchmarks.
**Limitations:** literature defaults — replace with ISO 24511 plant assessment/metering;
thermal MSF/MED heat is outside electric SEC defaults (record process).
