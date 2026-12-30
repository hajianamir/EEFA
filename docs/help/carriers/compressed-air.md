# Compressed air (`air_compressed`), canonical **Nm³ delivered (useful)**
Monetisation is electricity: saved compressor kWh × electricity tariff.

- **Energy model:** Produced = Useful/(1−leakage); Energy[kWh/yr] = Produced × SP/60,
  SP = specific power [kW per (m³/min)] at working pressure.
- **DOE Sourcebook bands (~100 psig, kW/100 cfm → kW/(m³/min)):** two-stage screw 15–17
  (5.3–6.0); oil-injected single-stage 16–19 (5.7–6.7); oil-free screw 17–22; centrifugal
  16–20; double-acting reciprocating 15–16; single-acting air-cooled 22–24.
  Defaults 6.7→5.7 (VSD). Published-range warning outside 5.0–9.0.
- **Leakage:** poorly maintained 20–30% of output (DOE); target <10%. Defaults 25%→8%.
- **Pressure:** header 7.0→6.0 bar(g); dryer/filter drop 0.5 bar shifts required discharge
  pressure; heat-recovery fraction 0.5 of input energy (potential reported in extras —
  credit displaced boiler fuel in the heat carrier, never double-count).
- **Worked example:** useful 1.50M→1.45M Nm³, SP 6.7→5.7, leak 25%→8%, 0.12 USD/kWh
  ⇒ 223,333→149,728 kWh/yr; saved 73,605 kWh = 8,833 USD/yr.
- **Standards:** ISO 11011; ISO 8573; DOE Compressed Air Sourcebook & Tip Sheet #3; CAGI.
