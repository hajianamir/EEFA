"""Natural gas carrier (A1.3): standard-condition corrections, HHV/LHV, segment leakage.

References: ISO 6976:2016 (calorific values/density from composition; reference
15 °C, 101.325 kPa), ISO 12213 / AGA-8 (compressibility), IPCC 2006 Vol.2
(fugitive emissions), IEA Methane Tracker (leakage benchmarks).
Pure methane: HHV 37.7 MJ/Sm3 (55.5 MJ/kg), LHV 34.0 MJ/Sm3 (50.0 MJ/kg), ratio 0.90.
Typical pipeline gas HHV ≈39.3 MJ/Sm3, LHV ≈35.4 MJ/Sm3. Combustion EF 56.1 kgCO2/GJ (IPCC).
"""
from __future__ import annotations
from typing import Any
from .base import CarrierBase
from .electricity import F

class NaturalGasCarrier(CarrierBase):
    savings_driver = "fuel_unit"
    monetization_rule = "standard-volume gas saved (Sm3) x tariff (USD/Sm3)"
    carrier_id = "gas_natural"; display_name = "Natural Gas"; icon = "🔥"; group = "Gas"
    unit_canonical = "Sm3"
    unit_alternatives = [
        {"unit": "Sm3", "label": "Sm³ (15°C, 101.325 kPa)", "factor_to_canonical": 1.0},
        {"unit": "GJ", "label": "GJ (LHV basis, field heating value)", "factor_to_canonical": 28.25},   # 1000 MJ / 35.4 MJ per Sm3
        {"unit": "MMBtu", "label": "MMBtu (HHV 39.3 MJ/Sm3)", "factor_to_canonical": 26.9},          # 1 MMBtu=1055 MJ /39.3
        {"unit": "kWh_th", "label": "kWh thermal (LHV)", "factor_to_canonical": 0.0001274},           # 35.4 MJ=9.83 kWh -> 1 kWh=0.1017 Sm3... refined below
    ]
    # correct kWh_th factor: 35.4 MJ/Sm3 = 9.833 kWh/Sm3  => 1 kWh_th = 0.1017 Sm3
    unit_alternatives[3]["factor_to_canonical"] = 0.1017
    description = "Natural gas supply chain (transmission → PRS → end use) with standard-condition correction, HHV/LHV and per-segment leakage (methane CO2e)."
    standards = ["ISO 6976:2016", "ISO 12213 / AGA Report No. 8", "IPCC 2006 Vol.2 Ch.4", "IEA Methane Tracker"]
    fields = [
        F("baseline_consumption_value", "Baseline gas consumption (actual metering)", "m3/yr (actual)", "baseline", 1000000, "Metered volume at actual P/T; corrected to standard conditions in extras.", "Meter records"),
        F("project_consumption_value", "Project gas consumption (actual metering)", "m3/yr (actual)", "project", 760000, "", "Design/metering"),
        F("meter_pressure_kpa", "Metering pressure (actual)", "kPa abs", "technical", 400, "Pressure at the meter (e.g. distribution/PR S outlet).", "Meter data", 50, 10000),
        F("meter_temperature_c", "Metering temperature (actual)", "°C", "technical", 20, "", "Meter data", -20, 60),
        F("heating_value_mj_sm3_lhv", "LHV (volumetric)", "MJ/Sm3", "technical", 35.4, "Net calorific value at standard conditions.", "ISO 6976 / supplier certificate (HHV≈39.3)", 30, 42, 0.1),
        F("baseline_leakage_rate", "Baseline total leakage (all segments)", "fraction", "baseline", 0.02, "Transmission+distribution+gate+end-use baseline.", "IEA Methane Tracker / operator LDAR", 0, 0.3, 0.001),
        F("project_leakage_rate", "Project total leakage", "fraction", "project", 0.008, "After LDAR/replacement programme.", "Operator LDAR", 0, 0.3, 0.001),
        F("leak_transmission_pct", "Leakage — transmission segment", "%", "technical", 0.4, "Segment split for reporting (sum shown in extras).", "IPCC 2006 Vol.2", 0, 10, 0.1),
        F("leak_distribution_pct", "Leakage — distribution segment", "%", "technical", 1.0, "", "IPCC 2006 Vol.2", 0, 10, 0.1),
        F("leak_citygate_pct", "Leakage — city gate / PRS", "%", "technical", 0.2, "", "IPCC 2006 Vol.2", 0, 10, 0.1),
        F("leak_enduse_pct", "Leakage — end use", "%", "technical", 0.4, "", "IPCC 2006 Vol.2", 0, 10, 0.1),
        F("tariff_year1", "Gas tariff (year 1)", "USD/Sm3", "regulatory", 0.45, "Commodity + network charges per standard m3.", "Supplier tariff", 0),
        F("capex_measure", "Measure CAPEX", "USD", "financial", 300000, "LDAR, metering, efficiency retrofit…", "User estimate"),
        F("lifetime_years", "Measure lifetime", "years", "financial", 20, "", "", 1, 60, 1),
        F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "", "EN 17463", 0, 0.5, 0.01),
        F("escalation_rate", "Tariff escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
    ]
    range_checks = [
        {"field": "heating_value_mj_sm3_lhv", "min": 33.0, "max": 37.0, "unit": "MJ/Sm3", "message": "Pipeline gas LHV typically 33.7–35.6 MJ/Sm3 (HHV 37.5–39.5)."},
        {"field": "baseline_leakage_rate", "min": 0.0, "max": 0.05, "unit": "", "message": "Modern regulated systems ~0.2–2% total; older networks higher (IEA Methane Tracker)."},
    ]
    def baseline_consumption(self, v: Any) -> Any:
        return self.standard_volume(float(v.get("baseline_consumption_value", 0) or 0), float(v.get("meter_pressure_kpa", 101.325) or 101.325), float(v.get("meter_temperature_c", 15) or 15))
    def project_consumption(self, v: Any) -> Any:
        return self.standard_volume(float(v.get("project_consumption_value", 0) or 0), float(v.get("meter_pressure_kpa", 101.325) or 101.325), float(v.get("meter_temperature_c", 15) or 15))
    def technical_losses(self, v: Any) -> Any: return float(v.get("baseline_leakage_rate", 0) or 0), float(v.get("project_leakage_rate", 0) or 0)
    def emission_factor(self, v: Any) -> Any:
        lhv_gj = float(v.get("heating_value_mj_sm3_lhv", 35.4) or 35.4) / 1000.0  # GJ/Sm3
        combustion = 56.1 * lhv_gj  # kgCO2/Sm3 (IPCC natural gas 56.1 kg/GJ)
        leak = float(v.get("project_leakage_rate", 0) or 0)
        methane = leak * 0.70 * 29.8  # kg CH4/Sm3 leaked * GWP100 fossil CH4 (AR6 29.8)
        return combustion + methane
    def energy_intensity(self, v: Any) -> Any:
        return 0.0, 0.0
    def extras(self, v: Any, ctx: Any) -> Any:
        lhv = float(v.get("heating_value_mj_sm3_lhv", 35.4) or 35.4)
        segs = {k: float(v.get(k, 0) or 0) for k in ("leak_transmission_pct", "leak_distribution_pct", "leak_citygate_pct", "leak_enduse_pct")}
        total_seg = 1 - __import__("math").prod(1 - x / 100 for x in segs.values())
        leak_vol = ctx["project_consumption"] * float(v.get("project_leakage_rate", 0) or 0)
        return {"standard_conditions": "15 °C, 101.325 kPa (ISO 6976)", "lhv_mj_sm3": lhv, "hhv_mj_sm3_est": round(lhv / 0.90, 2),
                "energy_gj_project": round(ctx["project_consumption"] * lhv / 1000, 2),
                "energy_gj_saved_gross": round(ctx["gross_savings"] * lhv / 1000, 2),
                "segment_leakage_pct": segs, "segment_total_leakage_pct": round(total_seg * 100, 3),
                "methane_leaked_kg_yr_project": round(leak_vol * 0.70, 2),
                "methane_co2e_t_yr_project": round(leak_vol * 0.70 * 29.8 / 1000, 3),
                "formula_std_volume": "V_std = V_act*(P_act/P_std)*(T_std[K]/T_act[K])*(Z_std/Z_act)"}
