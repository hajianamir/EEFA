"""Heat & cooling carriers (A1.7): COP/EER modelling, temperature-level efficiency.

Units: GJ thermal canonical. 1 TR (ton of refrigeration) = 3.517 kW = 12.66 MJ/h.
EER (Btu/Wh) = COP x 3.412. Standards: ISO 52000 (building energy performance),
ASHRAE chiller/heat-pump standards, IEA district heating/cooling benchmarks.
"""
from __future__ import annotations
from typing import Any
from .base import CarrierBase
from .electricity import F

def _fields(prefix_label: Any, cons: Any, price: Any, punit: Any, cop_b: Any, cop_p: Any, ef_default: Any) -> Any:
    return [
        F("baseline_consumption_value", f"Baseline {prefix_label} demand (thermal)", "GJ/yr", "baseline", cons, "Useful thermal energy delivered (post-conversion).", "Metering/design"),
        F("project_consumption_value", f"Project {prefix_label} demand (thermal)", "GJ/yr", "project", cons * 0.8, "After envelope/process/controls measures.", "Design"),
        F("baseline_loss_rate", "Baseline distribution loss", "fraction", "baseline", 0.12, "Network/standby losses (district: 5–15% typical).", "Operator data", 0, 0.6, 0.01),
        F("project_loss_rate", "Project distribution loss", "fraction", "project", 0.07, "", "Design", 0, 0.6, 0.01),
        F("cop_baseline", "Baseline system COP/EER-ratio (thermal out ÷ energy in)", "ratio", "baseline", cop_b, "Boiler ~0.9 (fuel), old chiller ~2.5–3.5; heat pump 2.5–4.5 by temperature level.", "ASHRAE/manufacturer", 0.1, 12, 0.1),
        F("cop_project", "Project system COP", "ratio", "project", cop_p, "Higher COP at lower temperature lift — supply temperature matters.", "Manufacturer selection", 0.1, 12, 0.1),
        F("supply_temp_c", "Supply temperature level", "°C", "technical", 70, "Heat: lower supply temp → higher COP. Cooling: chilled-water ~7 °C.", "Design", -20, 200, 1),
        F("emission_factor_kg_per_gj", "Thermal emission factor (source mix)", "kgCO2e/GJ_th", "technical", ef_default, "Gas boiler ≈56 kg/GJ fuel ÷ efficiency; DH mix varies.", "IPCC/operator mix", 0),
        F("tariff_year1", f"{prefix_label} tariff (year 1)", punit, "regulatory", price, "Per GJ thermal delivered (or per GJ fuel ÷ COP for electric systems — see extras).", "Tariff schedule", 0),
        F("capex_measure", "Measure CAPEX", "USD", "financial", 350000, "", "User estimate"),
        F("lifetime_years", "Measure lifetime", "years", "financial", 20, "", "", 1, 60, 1),
        F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "", "EN 17463", 0, 0.5, 0.01),
        F("escalation_rate", "Tariff escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
    ]

class HeatCoolingBase(CarrierBase):
    savings_driver = "thermal_kwh"
    monetization_rule = "thermal energy saved (kWh_th = GJ_th x 277.778) x tariff (USD/kWh_th equivalent)"
    def driver_saved(self, v: Any, ctx: Any) -> Any:
        return {"driver": "thermal_kwh", "quantity": ctx["net_savings"] * 277.7778, "unit": "kWh_th"}
    def baseline_consumption(self, v: Any) -> Any: return float(v.get("baseline_consumption_value", 0) or 0)
    def project_consumption(self, v: Any) -> Any: return float(v.get("project_consumption_value", 0) or 0)
    def technical_losses(self, v: Any) -> Any: return float(v.get("baseline_loss_rate", 0) or 0), float(v.get("project_loss_rate", 0) or 0)
    def emission_factor(self, v: Any) -> Any: return float(v.get("emission_factor_kg_per_gj", 0) or 0)
    def energy_intensity(self, v: Any) -> Any:
        # energy input per GJ thermal = 3.6 / COP (kWh per GJ at COP=1 is 277.8; per unit GJ: 1/COP GJ_in = 277.8/COP kWh)
        cb = float(v.get("cop_baseline", 1) or 1); cp = float(v.get("cop_project", 1) or 1)
        return 277.778 / cb, 277.778 / cp
    def extras(self, v: Any, ctx: Any) -> Any:
        cb = float(v.get("cop_baseline", 1) or 1); cp = float(v.get("cop_project", 1) or 1)
        return {"cop_baseline": cb, "cop_project": cp, "eer_project_btu_wh": round(cp * 3.412, 2),
                "supply_temp_c": float(v.get("supply_temp_c", 0) or 0),
                "energy_input_saved_kwh": round(ctx.get("energy_saved_kwh", (277.778/cb - 277.778/cp) * ctx["project_consumption"]), 1),
                "note": "COP falls as temperature lift rises: quote COP WITH supply temperature (ASHRAE rating conditions)."}

class HeatCarrier(HeatCoolingBase):
    carrier_id = "heat"; display_name = "Heat (district/process)"; icon = "♨️"; group = "Heat & Cooling"
    unit_canonical = "GJ_th"
    unit_alternatives = [
        {"unit": "GJ_th", "label": "GJ thermal", "factor_to_canonical": 1.0},
        {"unit": "MWh_th", "label": "MWh thermal (1 MWh = 3.6 GJ)", "factor_to_canonical": 3.6},
        {"unit": "kWh_th", "label": "kWh thermal", "factor_to_canonical": 0.0036},
    ]
    description = "District heating & industrial process heat: demand, network losses, boiler/heat-pump COP by temperature level."
    standards = ["ISO 52000 (EPB)", "IEA district heating benchmarks", "ASHRAE heat-pump standards"]
    fields = _fields("heat", 40000, 18, "USD/GJ_th", 0.9, 1.1, 62.0)

class CoolingCarrier(HeatCoolingBase):
    carrier_id = "cooling"; display_name = "Cooling (refrigeration)"; icon = "❄️"; group = "Heat & Cooling"
    unit_canonical = "GJ_th"
    unit_alternatives = [
        {"unit": "GJ_th", "label": "GJ cooling (thermal removed)", "factor_to_canonical": 1.0},
        {"unit": "MWh_th", "label": "MWh thermal", "factor_to_canonical": 3.6},
        {"unit": "TRh", "label": "TR·h (1 TR = 3.517 kW ≈ 12.66 MJ/h)", "factor_to_canonical": 0.01266},
    ]
    description = "Cooling/refrigeration: chiller COP/EER, chilled-water temperature level, tonne-of-refrigeration conversions."
    standards = ["ASHRAE chiller standards (90.1 / 15)", "ISO 52000 (EPB)", "IEA district cooling benchmarks"]
    fields = _fields("cooling", 12000, 15, "USD/GJ_th", 3.0, 4.5, 28.0)
