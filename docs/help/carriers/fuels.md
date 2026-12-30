# Fuel carriers (IPCC 2006 Vol.2 / EFDB, net calorific basis)
Canonical units: kg (diesel, gasoline, kerosene/jet, LPG, biodiesel, ethanol, SAF) or
tonne (HFO, coal, petcoke). Alternatives include tonne/kg, litres (density), barrel (HFO).

| Carrier | NCV GJ/t | CO₂ kg/GJ | Density kg/L | EF kgCO₂/kg |
|---|---|---|---|---|
| fuel_diesel | 43.0 | 74.1 | 0.835 | 3.186 |
| fuel_gasoline | 44.3 | 69.3 | 0.745 | 3.070 |
| fuel_kerosene | 44.1 | 71.5 | 0.80 | 3.153 |
| fuel_lpg | 47.3 | 63.1 | 0.54 | 2.985 |
| fuel_hfo | 40.4 | 77.4 | 0.96 | 3.127 t/t |
| fuel_coal | 25.8 | 94.6 | — | 2.441 t/t |
| fuel_petcoke | 32.5 | 97.5 | — | 3.169 t/t |
| fuel_biodiesel | 37.2 | lifecycle 14.0* | 0.88 | lifecycle |
| fuel_ethanol | 27.0 | lifecycle 12.0* | 0.789 | lifecycle |
| fuel_saf | 44.1 | lifecycle 14.0* | 0.80 | lifecycle |

\* Biofuel lifecycle EFs are indicative EU RED II typical values — certified supplier
values are required for claims. Biogenic combustion CO₂ is a memo item (IPCC convention).

- **Formulas:** EF[kg/kg] = EF[kg/GJ]×NCV[GJ/t]/1000; Energy[GJ] = mass[t]×NCV;
  Net = Gross + Gross×(loss_base − loss_proj) with storage/handling/evaporation losses.
- **Warning:** NCV outside ±10% of IPCC Tier-1 default warns (supplier assay prevails).
- **Worked example (diesel):** 500→425 t/yr, 1.1 USD/kg, losses 1.0%→0.5%
  ⇒ Net 75,375 kg, 82,913 USD/yr, ≈240 tCO₂e/yr.
- **Standards:** IPCC 2006/EFDB; IEA fuel prices & heating values; EN 590; EN 228; ISO 8217; ASTM D240/D4809 (assay); EU RED II (biofuels).
