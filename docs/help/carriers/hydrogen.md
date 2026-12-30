# Hydrogen (`hydrogen`), canonical **kg** (alternatives Nm³ 0.0899 kg/Nm³, MWh_LHV 33.33 kWh/kg)
H₂ LHV 120 MJ/kg (33.33 kWh/kg), HHV 142 MJ/kg.

- **Pathways (IEA Global Hydrogen Review 2024 annex):** green electrolysis η_LHV 66% (2023),
  grey SMR 76%, blue SMR+CCUS 69%. Lifecycle EF indicative: green ~0.5, blue ~3.0, grey ~9.5 kgCO₂e/kg.
- **Round-trip:** η_RT = η_prod × η_downstream (compression/storage/use, default 0.88);
  EI = 33.333/η_RT kWh/kg.
- **Boil-off (liquefied):** terminal tanks 0.07%/day, LH₂ tankers 0.60%/day, loading flash 1.00%
  (IEA GHR2024). Loss over d days = 1−(1−r)^d. Liquefaction ≈6 kWh/kg; regasification 0.06 kWh/kg.
- **Volume vs pathway:** report consumption savings separately from pathway EF switching;
  green EF depends on contracted electricity (PPA matching vs residual mix).
- **Standards:** IEA Global Hydrogen Review 2024; ISO 19880-1; ISO/TS 19883.
- **Limitations:** pathway EFs are ranges — use CertifHy/RFNBO-certified values for claims;
  state compression/liquefaction boundary.
