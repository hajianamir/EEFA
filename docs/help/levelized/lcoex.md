# LCOEx — Levelized Cost of Exergy (`lcoex`, USD/kWh_ex; also USD/MJ_ex)
Kocher et al., E&ES 2026 framework. Sources: `LCOEx = LCOE/f_e` (electricity f_e=1 → LCOEx=LCOE exactly).
Heat: `f_e = 1 − T0/T` (T0=298.15 K, p0=1.01325 bar mandatory & always displayed).
Fuels: Szargut Model II chemical exergy — H2 32.53, CH4 14.40, NH3 5.511, MeOH 6.26, EtOH 8.19 kWh_ex/kg.
Systems: `LCOEx_out = LCOEx_in/η_ex + CRF·(CAPEX+PV(OPEX))/Ex_out`.
**Chaining:** from-upstream endpoint: saved scenario value ÷ its f_e becomes LCOEx_in (LCOE direct: f_e=1).
**Verified identities:** electricity = LCOE (±0.1%); heat = LCOH/f_e (Carnot, multiple T); Kocher Table 1 NG 1.37 c/kWh_ex reproduced (±2%). Note convention delta: Kocher H2 38.5 vs Szargut 32.53 kWh_ex/kg (HHV-basis choice) — EEFA uses Szargut (LHV-consistent).
**Guidance:** moderate/high-grade heat LCOEx ≈ electricity (5–10 c); low-grade heat >50 c — physics, not necessarily bad engineering.
**Standards:** Kocher E&ES 2026 (19, 460–477), Szargut/Morris/Steward 1988, ISO 13602-2.
