# LCOW — Levelized Cost of Water (`lcow`, USD/m3; also USD/L)
Sources (mandatory): SWRO, MSF, MED, wastewater secondary/tertiary, potable reuse, well groundwater, river potable/industrial/irrigation, produced water, brackish RO. Product quality: potable/industrial/irrigation.
**Formulas:** `LCOW=[CRF·CAPEX+OPEX]/V_product` (NREL/WaterTAP3) or NPC form `C_NPC·CRF/V`. Denominator = product water (feed audited in trace). Well: E=ρgH/(3.6e6·η).
**Lines:** energy (SEC presets: SWRO 3.0, MSF 2.8 + ~60 kWh_th/m³, wastewater 0.6–1.2), membrane replacement, chemicals, brine, sludge, biogas credit.
**Reference:** SWRO 100k m³/day case ≈0.70 USD/m³ (published utility range 0.4–1.0; Ashkelon 0.53, Tampa 0.66, Carlsbad 1.61).
**Standards:** ISO 24510–24513, WHO GDWQ, NREL/WaterTAP3, IEA/IRENA benchmarks, AWWA M36, ISO 14046.
