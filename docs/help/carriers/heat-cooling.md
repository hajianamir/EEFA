# Heat (`heat`) & cooling (`cooling`), canonical **GJ thermal**
Alternatives: MWh_th (1 MWh = 3.6 GJ), kWh_th; cooling also TR·h (1 TR = 3.517 kW ≈ 12.66 MJ/h).

- **COP modelling:** EI[kWh/GJ] = 277.778/COP. Heat defaults COP 0.9 (boiler) → 1.1;
  cooling 3.0 → 4.5. EER[Btu/Wh] = COP×3.412 (extras). COP must be quoted WITH supply
  temperature (heat default 70 °C; chilled water ~7 °C): COP falls as lift rises.
- **Losses:** distribution/network loss rates (heat default 12%→7%, district typical 5–15%).
- **Emission factors:** heat default 62 kgCO₂e/GJ_th (gas boiler ≈56/fuel-efficiency);
  cooling 28 kg/GJ_th (grid-driven) — override with source-mix/LCA values.
- **Worked example (heat):** 40,000→32,000 GJ, losses 12%→7%, 18 USD/GJ
  ⇒ Net 8,400 GJ, 151,200 USD/yr, 520.8 tCO₂e/yr.
- **Standards:** ISO 52000 EPB series; ASHRAE heat-pump/chiller standards (90.1/15);
  IEA district heating & cooling benchmarks.
- **Limitations:** point COP at rating ≠ seasonal COP — use measured SCOP/IPMV for investment grade.
