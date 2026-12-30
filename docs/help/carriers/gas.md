# Natural gas (`gas_natural`), canonical **Sm³** (15 °C, 101.325 kPa)
Alternatives: GJ (LHV), MMBtu (HHV), kWh_th.

- **Standard-condition correction (ISO 6976 / AGA-8):**
  V_std = V_act × (P_act/P_std) × (T_std[K]/T_act[K]) × (Z_std/Z_act). Meter P/T inputs default
  to standard conditions (no correction) — supply actual meter readings for correction.
- **Heating values:** LHV default 35.4 MJ/Sm³ (HHV ≈39.3 via ratio 0.90). Pure methane:
  HHV 37.7 / LHV 34.0 MJ/Sm³. Published-range warning outside LHV 33.0–37.0.
- **Emission factor:** combustion 56.1 kgCO₂/GJ (IPCC) × LHV[GJ/Sm³] + leakage term
  leak×0.70 kgCH₄/Sm³ × GWP100 fossil 29.8 (AR6).
- **Leakage by segment:** transmission / distribution / city-gate / end-use (% inputs) +
  consolidated baseline→project rates (default 2.0%→0.8%); extras compute chain total,
  methane kg/yr and tCO₂e/yr. Modern-system total-leakage warning above 5% (IEA Methane Tracker).
- **Worked example:** 1.0M→0.76M Sm³ at standard conditions, 0.45 USD/Sm³, leak 2.0%→0.8%
  ⇒ Net 242,880 Sm³, 109,296 USD/yr, ≈523 tCO₂e/yr.
- **Standards:** ISO 6976:2016; ISO 12213 / AGA Report No. 8; IPCC 2006 Vol.2 Ch.4; IEA Methane Tracker.
