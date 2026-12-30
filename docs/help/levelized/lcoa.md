# LCOA — Levelized Cost of Ammonia (`lcoa`, USD/t_NH3; also USD/kg, USD/MWh_LHV)
Pathways: green PEM/ALK/SOEC + Haber-Bosch; blue SMR/ATR/coal + CCS; grey SMR/coal; hybrid blue-green.
**Mandatory:** pathway, H2 source (on-site chained LCOH-H2-style vs purchased), capacity + operating hours.
**Formulas:** `[CRF·CAPEX+OPEX+H2+N2(ASU)+HB+NG+CCS+storage]/t/yr`; H2 stoich. 176.5 kg/t; ASU ~300 kWh/t; HB loop ~750 kWh/t + catalyst.
**Reference (IRENA/AEA 2022):** grey ≈209 USD/t (band 110–340); green purchased-H2@3.5 ≈687 USD/t (best sites ~720; H2 ≈90% of cost); blue adds CCS ~60 USD/tCO2×captured.
**Standards:** IRENA/AEA Renewable Ammonia, IEA, DOE H2A, ISO 5789/710.
