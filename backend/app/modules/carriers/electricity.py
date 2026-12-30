"""Electricity carrier (A1.1): grid/self-generation savings with T&D losses."""
from __future__ import annotations
from typing import Any
from .base import CarrierBase

def F(key: Any, label: Any, unit: Any, section: Any, default: Any, hint: Any="", source: Any="", mn: Any=None, mx: Any=None, step: Any=None) -> Any:
    d = {"key": key, "label": label, "unit": unit, "section": section, "default": default, "hint": hint, "source": source}
    if mn is not None: d["min"] = mn
    if mx is not None: d["max"] = mx
    if step is not None: d["step"] = step
    return d

class ElectricityCarrier(CarrierBase):
    savings_driver = "energy_kwh"
    monetization_rule = "net electricity saved (kWh) x tariff (USD/kWh); canonical consumption tracked in MWh"
    def driver_saved(self, v: Any, ctx: Any) -> Any:
        return {"driver": "energy_kwh", "quantity": ctx["net_savings"] * 1000.0, "unit": "kWh"}
    carrier_id = "electricity"; display_name = "Electricity"; icon = "⚡"; group = "Electricity"
    unit_canonical = "MWh"
    unit_alternatives = [
        {"unit": "kWh", "label": "kWh", "factor_to_canonical": 0.001},
        {"unit": "GJ", "label": "GJ (3.6 GJ = 1 MWh)", "factor_to_canonical": 1/3.6},
        {"unit": "MWh", "label": "MWh", "factor_to_canonical": 1.0},
    ]
    description = "Grid electricity, self-generation, onsite PV/wind and storage dispatch savings; T&D losses and grid emission factor included."
    standards = ["OECD-NEA/EPRI 2025 (LCOE context)", "IEA electricity emissions factors", "ISO 80000-1 (SI units)"]
    fields = [
        F("baseline_consumption_value", "Baseline electricity consumption", "MWh/yr", "baseline", 10000, "Pre-project metered use (weather/production-normalised).", "Project metering (EN 17463 baseline)"),
        F("project_consumption_value", "Project electricity consumption", "MWh/yr", "project", 7000, "Post-project metered/forecast use on the same boundary.", "Project design/metering"),
        F("baseline_loss_rate", "Baseline T&D loss rate", "fraction", "baseline", 0.07, "Transmission+distribution losses before measure.", "IEA/utility loss statistics (indicative 5–10%)", 0, 0.5, 0.01),
        F("project_loss_rate", "Project T&D loss rate", "fraction", "project", 0.05, "Losses after measure (e.g. self-generation avoids part of T&D).", "Project design", 0, 0.5, 0.01),
        F("emission_factor_t_mwh", "Grid emission factor", "tCO2e/MWh", "technical", 0.23, "EU grid average preset; use your marginal factor for decisions.", "IEA/EEA grid EF (indicative)"),
        F("tariff_year1", "Electricity tariff (year 1)", "USD/MWh", "regulatory", 80, "Avoided marginal price (energy + variable network charges).", "User tariff schedule", 0),
        F("capex_measure", "Measure CAPEX", "USD", "financial", 500000, "Investment in the saving measure (PV, retrofit…).", "User cost estimate"),
        F("lifetime_years", "Measure lifetime", "years", "financial", 20, "", "", 1, 60, 1),
        F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "WACC / VALERI calculation rate.", "EN 17463", 0, 0.5, 0.01),
        F("escalation_rate", "Tariff escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
        F("tax_rate", "Tax rate (informational)", "/yr", "financial", 0.25, "Recorded for finance integration; NPV_measure here is pre-tax per A3.2.", "", 0, 1, 0.01),
    ]
    range_checks = [{"field": "baseline_loss_rate", "min": 0.02, "max": 0.2, "unit": "", "message": "T&D losses typically 2–20% depending on network (IEA)."},
                    {"field": "emission_factor_t_mwh", "min": 0.0, "max": 1.2, "unit": "t/MWh", "message": "Grid EFs range ~0 (hydro/Nordic) to ~1.0 (coal-heavy)."}]
    def baseline_consumption(self, v: Any) -> Any: return float(v.get("baseline_consumption_value", 0) or 0)
    def project_consumption(self, v: Any) -> Any: return float(v.get("project_consumption_value", 0) or 0)
    def technical_losses(self, v: Any) -> Any: return float(v.get("baseline_loss_rate", 0) or 0), float(v.get("project_loss_rate", 0) or 0)
    def emission_factor(self, v: Any) -> Any: return float(v.get("emission_factor_t_mwh", 0.23) or 0) * 1000.0
    def extras(self, v: Any, ctx: Any) -> Any:
        lb, lp = self.technical_losses(v)
        return {"avoided_generation_mwh": round(ctx["net_savings"] / max(1e-9, (1 - lp)), 3),
                "td_loss_saved_mwh": round(ctx["baseline_consumption"] * lb - ctx["project_consumption"] * lp, 3),
                "note": "Electricity savings from other carriers (pumping, compressed air) add to this carrier via VALCOE coupling in savings aggregation."}
