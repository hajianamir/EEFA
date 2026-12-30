"""Hydrogen carrier (A1.6): grey/blue/green, round-trip efficiency, boil-off.

Anchors: IEA Global Hydrogen Review 2024 assumptions annex — electrolysis
efficiency (LHV) 66% (2023), SMR 76%, SMR+CCUS 69%; LH2 tanker boil-off
0.60%/day, terminal tanks 0.07%/day; liquefaction ≈6 kWh/kg.
H2 LHV 120 MJ/kg (33.33 kWh/kg), HHV 142 MJ/kg. ISO 19880 (fuelling), ISO/TS 19883 (quality).
"""
from __future__ import annotations
from typing import Any
from .base import CarrierBase
from .electricity import F

PATHWAYS = {
    "green": {"eff": 0.66, "ef_kg_per_kg": 0.5, "label": "Green (electrolysis, renewable power)"},
    "grey": {"eff": 0.76, "ef_kg_per_kg": 9.5, "label": "Grey (SMR, no CCS)"},
    "blue": {"eff": 0.69, "ef_kg_per_kg": 3.0, "label": "Blue (SMR + CCUS)"},
}

class HydrogenCarrier(CarrierBase):
    savings_driver = "mass_kg"
    monetization_rule = "hydrogen saved (kg) x tariff (USD/kg)"
    carrier_id = "hydrogen"; display_name = "Hydrogen"; icon = "H₂"; group = "Hydrogen"
    unit_canonical = "kg"
    unit_alternatives = [
        {"unit": "kg", "label": "kg", "factor_to_canonical": 1.0},
        {"unit": "Nm3", "label": "Nm³ (0.0899 kg/Nm³)", "factor_to_canonical": 0.0899},
        {"unit": "MWh_lhv", "label": "MWh (LHV, 33.33 kWh/kg)", "factor_to_canonical": 33.333},
    ]
    description = "Hydrogen (grey/blue/green): production efficiency, compression/storage round-trip losses, liquefied boil-off, pathway emission factors."
    standards = ["IEA Global Hydrogen Review 2024", "ISO 19880-1 (hydrogen fuelling)", "ISO/TS 19883 (hydrogen quality)"]
    fields = [
        F("baseline_consumption_value", "Baseline hydrogen consumption", "kg/yr", "baseline", 50000, "Current (typically grey) supply.", "Records"),
        F("project_consumption_value", "Project hydrogen consumption", "kg/yr", "project", 52000, "After switching/optimisation (may rise with green supply strategy).", "Design"),
        F("pathway", "Production pathway (project)", "select", "technical", "green", "Pathway drives efficiency & EF defaults (editable below).", "IEA GHR 2024 pathways"),
        F("production_efficiency", "Production efficiency (LHV)", "fraction", "technical", 0.66, "Green 0.66 / grey 0.76 / blue 0.69 (IEA GHR2024).", "IEA GHR 2024 assumptions annex", 0.3, 1, 0.01),
        F("storage_use_efficiency", "Compression/storage/use efficiency (downstream)", "fraction", "technical", 0.88, "Compression, storage & end-use downstream losses.", "Project design", 0.3, 1, 0.01),
        F("boiloff_pct_per_day", "Liquefied boil-off rate", "%/day", "technical", 0.07, "Terminal tanks 0.07%/d; LH2 tankers 0.60%/d (IEA).", "IEA GHR 2024", 0, 2, 0.01),
        F("storage_days", "Average liquefied storage duration", "days", "technical", 7, "Boil-off loss ≈ 1−(1−r)^days.", "Logistics plan", 0, 90, 1),
        F("emission_factor_kg_per_kg", "Lifecycle emission factor (project pathway)", "kgCO2e/kg H2", "technical", 0.5, "Green ~0.5, blue ~3, grey ~9.5 kgCO2e/kg (indicative, electricity-mix dependent).", "IEA GHR / literature ranges", 0),
        F("baseline_loss_rate", "Baseline losses (venting/leaks)", "fraction", "baseline", 0.03, "", "Site estimate", 0, 0.5, 0.005),
        F("project_loss_rate", "Project losses", "fraction", "project", 0.015, "Incl. boil-off annualised if liquefied.", "Design", 0, 0.5, 0.005),
        F("tariff_year1", "Delivered hydrogen price (year 1)", "USD/kg", "regulatory", 5.0, "Plant-gate delivered price.", "Supplier quote", 0),
        F("capex_measure", "Measure CAPEX", "USD", "financial", 800000, "", "User estimate"),
        F("lifetime_years", "Measure lifetime", "years", "financial", 15, "", "", 1, 60, 1),
        F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "", "EN 17463", 0, 0.5, 0.01),
        F("escalation_rate", "Price escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
    ]
    # pathway select handled in UI; defaults synced by frontend from PATHWAYS via describe()
    range_checks = [
        {"field": "production_efficiency", "min": 0.55, "max": 0.85, "unit": "", "message": "IEA GHR2024 LHV efficiencies: electrolysis 66%, SMR 76%, SMR+CCUS 69%."},
        {"field": "boiloff_pct_per_day", "min": 0.0, "max": 0.65, "unit": "%/day", "message": "IEA: LH2 terminal tanks 0.07%/day, tankers 0.60%/day."},
    ]
    def baseline_consumption(self, v: Any) -> Any: return float(v.get("baseline_consumption_value", 0) or 0)
    def project_consumption(self, v: Any) -> Any: return float(v.get("project_consumption_value", 0) or 0)
    def technical_losses(self, v: Any) -> Any: return float(v.get("baseline_loss_rate", 0) or 0), float(v.get("project_loss_rate", 0) or 0)
    def emission_factor(self, v: Any) -> Any: return float(v.get("emission_factor_kg_per_kg", 0.5) or 0)
    def energy_intensity(self, v: Any) -> Any:
        # kWh input per kg delivered: LHV 33.33 / (prod_eff * downstream_eff)
        pe = float(v.get("production_efficiency", 0.66) or 0.66); se = float(v.get("storage_use_efficiency", 0.88) or 0.88)
        return 33.333 / (0.76 * 0.95), 33.333 / max(1e-9, pe * se)
    def extras(self, v: Any, ctx: Any) -> Any:
        pe = float(v.get("production_efficiency", 0.66) or 0.66); se = float(v.get("storage_use_efficiency", 0.88) or 0.88)
        r = float(v.get("boiloff_pct_per_day", 0.07) or 0) / 100.0; d = float(v.get("storage_days", 0) or 0)
        boiloff_loss = 1 - (1 - r) ** d
        return {"pathway": v.get("pathway", "green"), "production_efficiency_lhv": pe,
                "round_trip_efficiency": round(pe * se, 4),
                "boiloff_loss_fraction": round(boiloff_loss, 5),
                "energy_content_mwh_lhv_project": round(ctx["project_consumption"] * 33.333 / 1000, 3),
                "liquefaction_energy_kwh_per_kg": 6.0,
                "note": "Liquefaction ≈6 kWh/kg (IEA GHR2024) applies only if liquefied; round-trip = production × downstream efficiencies."}

PATHWAY_DEFAULTS = PATHWAYS
