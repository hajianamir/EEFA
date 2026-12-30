"""Compressed air carrier (A1.4): specific power, leakage, pressure drop, heat recovery.

References: DOE Compressed Air Sourcebook (3rd ed.) full-load specific power
at ~100 psig — oil-injected screw single-stage 16–19 kW/100cfm (≈5.7–6.7
kW/(m3/min)), two-stage 15–17, centrifugal 16–20, double-acting reciprocating
15–16, single-acting air-cooled 22–24; leaks waste 20–30% of output in poorly
maintained systems, target <10%. ISO 11011 (assessment), ISO 8573 (quality).
Savings levers: leak repair, pressure reduction, VSD, heat recovery, sizing, storage.
"""
from __future__ import annotations
from .base import CarrierBase
from .electricity import F

class CompressedAirCarrier(CarrierBase):
    carrier_id = "air_compressed"; display_name = "Compressed Air"; icon = "💨"; group = "Compressed Air"
    unit_canonical = "Nm3_air"
    unit_alternatives = [
        {"unit": "Nm3_air", "label": "Nm³ air delivered (useful)", "factor_to_canonical": 1.0},
        {"unit": "cf", "label": "cf (cubic feet)", "factor_to_canonical": 0.0283168},
        {"unit": "Nm3_min_annualised", "label": "Nm³/min × 60 × h (use Nm³/yr field)", "factor_to_canonical": 1.0},
    ]
    description = "Compressed-air system savings: leak-rate reduction, header pressure reduction, VSD/specific-power improvement, dryer/filter pressure-drop and heat-recovery potential."
    standards = ["ISO 11011 (energy efficiency assessment)", "ISO 8573 (air quality classes)", "DOE Compressed Air Sourcebook", "CAGI data sheets"]
    fields = [
        F("baseline_consumption_value", "Baseline useful air consumption", "Nm3/yr", "baseline", 1500000, "Useful air delivered to processes (after leaks).", "Flow metering / audit"),
        F("project_consumption_value", "Project useful air consumption", "Nm3/yr", "project", 1450000, "Useful demand after waste elimination (slight reduction typical).", "Audit/design"),
        F("operating_hours_yr", "Operating hours", "h/yr", "technical", 6000, "Loaded operating hours for energy annualisation.", "Plant records", 0, 8760, 100),
        F("baseline_specific_power", "Baseline specific power", "kW per (m3/min)", "baseline", 6.7, "Package/system specific power at working pressure.", "DOE Sourcebook bands by compressor type", 1, 15, 0.1),
        F("project_specific_power", "Project specific power (e.g. VSD)", "kW per (m3/min)", "project", 5.7, "After VSD/right-sizing/pressure reduction.", "Manufacturer/CAGI data", 1, 15, 0.1),
        F("baseline_leakage_rate", "Baseline leakage rate", "fraction of produced air", "baseline", 0.25, "Leak test: loaded time share with production off.", "DOE leak test method", 0, 0.9, 0.01),
        F("project_leakage_rate", "Project leakage rate (after repair programme)", "fraction", "project", 0.08, "Target <10% well-maintained (DOE).", "DOE Sourcebook", 0, 0.9, 0.01),
        F("pressure_bar_base", "Baseline header pressure", "bar(g)", "baseline", 7.0, "~100 psig typical.", "Plant gauge", 2, 16, 0.1),
        F("pressure_bar_proj", "Project header pressure", "bar(g)", "project", 6.0, "Reduced pressure cuts leak flow & specific power.", "Audit", 2, 16, 0.1),
        F("dryer_filter_drop_bar", "Dryer+filter pressure drop", "bar", "technical", 0.5, "Sits between compressor discharge and header; lower = less compression work.", "ISO 8573 system design", 0, 3, 0.05),
        F("heat_recovery_fraction", "Heat-recovery potential (share of input energy recoverable)", "fraction", "technical", 0.5, "Oil-injected screw: most input energy ends as recoverable heat.", "DOE Sourcebook", 0, 0.95, 0.05),
        F("electricity_tariff_usd_kwh", "Electricity tariff", "USD/kWh", "regulatory", 0.12, "Compressor electricity price.", "Utility bill", 0),
        F("emission_factor_kg_kwh", "Grid emission factor", "kgCO2e/kWh", "technical", 0.23, "", "IEA/EEA grid EF", 0),
        F("capex_measure", "Measure CAPEX (leak programme, VSD, controls)", "USD", "financial", 120000, "", "User estimate"),
        F("lifetime_years", "Measure lifetime", "years", "financial", 10, "", "", 1, 40, 1),
        F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "", "EN 17463", 0, 0.5, 0.01),
        F("escalation_rate", "Electricity price escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
    ]
    range_checks = [
        {"field": "baseline_specific_power", "min": 5.0, "max": 9.0, "unit": "kW/(m3/min)", "message": "DOE full-load bands at 100 psig: 5.3–6.0 (2-stage screw) to 7.8–8.5 (single-acting recip.) kW/(m3/min)."},
        {"field": "baseline_leakage_rate", "min": 0.05, "max": 0.35, "unit": "", "message": "DOE: leaks waste 20–30% in poorly maintained systems; well-maintained target <10%."},
    ]
    def _energy_kwh(self, useful_nm3, leak_rate, sp):
        produced = useful_nm3 / max(1e-9, 1 - leak_rate)
        # SP kW per (m3/min): energy per produced m3 = SP/60 kWh/m3
        return produced * sp / 60.0, produced
    def baseline_consumption(self, v):
        e, _ = self._energy_kwh(float(v.get("baseline_consumption_value", 0) or 0), float(v.get("baseline_leakage_rate", 0) or 0), float(v.get("baseline_specific_power", 0) or 0))
        return float(v.get("baseline_consumption_value", 0) or 0)
    def project_consumption(self, v): return float(v.get("project_consumption_value", 0) or 0)
    def technical_losses(self, v): return float(v.get("baseline_leakage_rate", 0) or 0), float(v.get("project_leakage_rate", 0) or 0)
    def energy_intensity(self, v):
        lb = float(v.get("baseline_leakage_rate", 0) or 0); lp = float(v.get("project_leakage_rate", 0) or 0)
        return float(v.get("baseline_specific_power", 0) or 0) / 60.0 / max(1e-9, 1 - lb), float(v.get("project_specific_power", 0) or 0) / 60.0 / max(1e-9, 1 - lp)
    def emission_factor(self, v):
        ei_p = self.energy_intensity(v)[1]
        return ei_p * float(v.get("emission_factor_kg_kwh", 0.23) or 0)
    def calculate(self, v):
        # Monetary savings for compressed air are ELECTRICITY savings; override year1 after generic calc.
        r = super().calculate({**v, "tariff_year1": float(v.get("electricity_tariff_usd_kwh", 0.12) or 0) * 0})  # tariff placeholder 0 -> recompute below
        eb, prod_b = self._energy_kwh(r["baseline_consumption"], float(v.get("baseline_leakage_rate", 0) or 0), float(v.get("baseline_specific_power", 0) or 0))
        ep, prod_p = self._energy_kwh(r["project_consumption"], float(v.get("project_leakage_rate", 0) or 0), float(v.get("project_specific_power", 0) or 0))
        price = float(v.get("electricity_tariff_usd_kwh", 0.12) or 0)
        year1 = (eb - ep) * price
        r["year1_savings_usd"] = round(year1, 2)
        yrs = int(v.get("lifetime_years", 10)); disc = float(v.get("discount_rate", 0.07)); esc = float(v.get("escalation_rate", 0.02))
        from .base import pv_of_savings
        r["annual_savings_series_usd"] = [round(year1 * (1 + esc) ** t, 2) for t in range(yrs)]
        r["pv_savings_usd"] = round(pv_of_savings(year1, esc, disc, yrs), 2)
        r["simple_payback_years"] = round(float(v.get("capex_measure", 0) or 0) / year1, 3) if year1 > 0 else None
        r["npv_measure_usd"] = round(r["pv_savings_usd"] - float(v.get("capex_measure", 0) or 0), 2)
        r["tariff_year1"] = price; r["tariff_unit"] = "USD/kWh (electricity driving compressors)"
        r["co2e_avoided_t"] = round((eb - ep) * float(v.get("emission_factor_kg_kwh", 0.23) or 0) / 1000.0, 6)
        r["extras"]["compressor_energy_kwh_yr"] = {"baseline": round(eb, 1), "project": round(ep, 1), "saved": round(eb - ep, 1)}
        r["extras"]["produced_air_nm3_yr"] = {"baseline": round(prod_b, 1), "project": round(prod_p, 1)}
        r["extras"]["leakage_reduction_pct_points"] = round((float(v.get("baseline_leakage_rate", 0) or 0) - float(v.get("project_leakage_rate", 0) or 0)) * 100, 2)
        r["extras"]["heat_recovery_potential_kwh_th_yr_project"] = round(ep * float(v.get("heat_recovery_fraction", 0.5) or 0), 1)
        return r
    def extras(self, v, ctx): return {}
