"""LCOEx — Levelized Cost of Exergy (B1.6/B2.6; Kocher et al., EES 2026).

LCOEx_out = LCOEx_in / eta_ex + CRF * (CAPEX + PV(OPEX)) / Ex_out_annual
Electricity (f_e=1): LCOEx = LCOE exactly. Heat: LCOEx = LCOH / (1 − T0/T).
Reference environment T0=298.15 K, p0=1.01325 bar (mandatory inputs, B10:
the exergy factor and reference environment are always displayed in results).
Chemical exergy: Szargut, Morris & Steward (1988) Model II.
"""
from __future__ import annotations
from typing import Any
from ..base import LevelizedMetricBase, F, FIN
from ..formulas.lcoex import carnot_factor, exergy_factor, lcoex_chain, lcoex_from_energy_cost, CHEMICAL_EXERGY_KWH_PER_KG

OUT_TYPES = ["electricity_work", "heat", "fuel_chemical", "water_separation"]
SUBSTANCES = ["hydrogen", "natural_gas_ch4", "ammonia", "methanol", "ethanol",
              "carbon_monoxide", "nitrogen", "oxygen", "water_liquid", "carbon_dioxide"]
# LHV kWh/kg presets for fuel exergy-factor denominators
_LHV_KWH_KG = {"hydrogen": 33.333, "natural_gas_ch4": 13.889, "ammonia": 5.167, "methanol": 5.528,
               "ethanol": 7.444, "carbon_monoxide": 2.805, "nitrogen": 0.0, "oxygen": 0.0,
               "water_liquid": 0.0, "carbon_dioxide": 0.0}

class LCOEx(LevelizedMetricBase):
    metric_id = "lcoex"; display_name = "LCOEx — Levelized Cost of Exergy"; icon = "Ψ"
    output_unit = "USD/kWh_ex"; selector_key = "output_type"
    description = "The unifying thermodynamic metric: cost per unit of useful energy (exergy). Chains any upstream LCOE/LCOH/LCOW/LCOF/LCOA as the exergy-input cost and makes heat, work, fuels, hydrogen, ammonia and water thermodynamically comparable."
    boundary_default = "Cradle-to-output exergy cost: upstream exergy input (chained) degraded by exergetic efficiency plus CRF-annualized system CAPEX/OPEX per annual exergy output."
    standards = ["Kocher et al., Energy Environ. Sci. 2026, 19, 460–477 (framework & Table 1)", "Szargut, Morris & Steward 1988 (chemical exergy, Model II)", "ISO 13602-2:2006 (exergy principles)", "ISO/TS 14076 (eTEA documentation)"]
    formula_notes = [
        "Source: LCOEx = LCOE / f_e  (electricity f_e=1 → LCOEx = LCOE)",
        "Heat: f_e = 1 − T0/T_out;  Ex_heat = Q × f_e",
        "Fuel: Ex = m × ex_specific (Szargut); System: LCOEx_out = LCOEx_in/η_ex + CRF·NPC/Ex_out",
    ]
    presets = {
        "electricity_work": {"exergy_factor_override": 1.0},
        "heat": {},
        "fuel_chemical": {},
        "water_separation": {},
    }
    fields = [
        F("output_type", "Output form", "select", "baseline", "heat", "Determines the exergy factor law.", "B1.6 output forms", options=OUT_TYPES),
        F("substance", "Substance (fuel/chemical outputs)", "select", "technical", "hydrogen", "Szargut Model II standard chemical exergy at 298.15 K, 1.01325 bar.", "Szargut et al. 1988", options=SUBSTANCES),
        F("supply_temp_c", "Heat supply temperature", "°C", "technical", 150, "Heat outputs only: Carnot factor 1 − T0/T.", "Design", -20, 1500, 5),
        F("t0_k", "Reference environment T0 (mandatory)", "K", "technical", 298.15, "Ambient reference temperature; always displayed with results.", "Szargut reference environment", 260, 315, 0.5),
        F("p0_bar", "Reference pressure p0 (mandatory)", "bar", "technical", 1.01325, "Standard atmosphere; chemical exergy values are at this p0.", "Szargut et al. 1988", 0.5, 2, 0.01),
        F("lcoex_in_usd_per_kwh_ex", "Upstream exergy-input cost LCOEx_in (chained)", "USD/kWh_ex", "regulatory", 0.0, "From LCOE/LCOH/LCOF/LCOA scenario via from-upstream endpoint, or market exergy price.", "Upstream metric (Kocher chaining)", 0),
        F("input_cost_usd_per_kwh_energy", "Alternative: input cost per energy unit", "USD/kWh", "regulatory", 0, "If >0 and lcoex_in=0: LCOEx_in = input_cost / f_e(input form).", "Kocher source relation", 0),
        F("eta_ex", "Exergetic efficiency η_ex (mandatory)", "fraction", "technical", 0.7, "Exergy out ÷ exergy in for the conversion process.", "Process design/LCA", 0.01, 1, 0.01),
        F("annual_energy_output_kwh", "Annual energy output (work/heat)", "kWh/yr", "baseline", 1000000, "Electricity or heat energy output before exergy weighting.", "Design", 0,
          alt_units=[{"unit": "MWh", "label": "MWh/yr", "factor_to_canonical": 1000.0}, {"unit": "GJ", "label": "GJ/yr", "factor_to_canonical": 277.778}]),
        F("annual_mass_kg", "Annual mass output (fuel/chemical)", "kg/yr", "baseline", 100000, "Fuel/chemical outputs.", "Design", 0,
          alt_units=[{"unit": "tonne", "label": "tonne/yr", "factor_to_canonical": 1000.0}]),
        F("annual_water_m3", "Annual water output (separation)", "m3/yr", "baseline", 1000000, "Water separation outputs; exergy content itself is negligible.", "Design", 0),
        F("chained_from", "Chained from (label for trace)", "text", "technical", "direct_input", "Upstream metric/scenario label recorded in audit trace.", "B2.6 chaining"),
    ] + FIN
    range_checks = [
        {"field": "eta_ex", "min": 0.05, "max": 0.95, "unit": "", "message": "Real conversion processes typically η_ex 0.1–0.85; >0.95 warrants boundary review."},
        {"field": "t0_k", "min": 273.15, "max": 310.0, "unit": "K", "message": "Reference environment usually 298.15 K (25 °C); sensitivity reported in trace."},
    ]

    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        if float(v.get("eta_ex", 0) or 0) <= 0: e.append("eta_ex (exergetic efficiency) is mandatory and must be > 0 (B1.6).")
        m = self.merged_values(v)
        if v.get("output_type") == "heat":
            t_out = float(m.get("supply_temp_c", 150)) + 273.15; t0 = float(m.get("t0_k", 298.15))
            if t_out <= t0: e.append(f"Heat supply temperature ({t_out} K) must exceed reference T0 ({t0} K) for positive Carnot-exergy factor.")
        return e, w

    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        ot = v["output_type"]; t0 = float(v.get("t0_k", 298.15)); p0 = float(v.get("p0_bar", 1.01325))
        disc = float(v.get("discount_rate", 0.07)); life = int(v.get("lifetime_years", 20))
        # exergy factor + annual exergy output
        if ot == "electricity_work":
            f_e = 1.0
            ex_out = float(v.get("annual_energy_output_kwh", 0) or 0)
            ex_unit_note = "work (f_e = 1 by definition)"
        elif ot == "heat":
            t_out = float(v.get("supply_temp_c", 150)) + 273.15
            f_e = carnot_factor(t_out, t0)
            ex_out = float(v.get("annual_energy_output_kwh", 0) or 0) * f_e
            ex_unit_note = f"Carnot 1 − {t0}/{t_out:.2f} K"
        elif ot == "fuel_chemical":
            sub = v.get("substance", "hydrogen")
            ex_specific = CHEMICAL_EXERGY_KWH_PER_KG[sub]
            lhv = _LHV_KWH_KG.get(sub, 0.0)
            f_e = (ex_specific / lhv) if lhv > 0 else ex_specific
            ex_out = float(v.get("annual_mass_kg", 0) or 0) * ex_specific
            ex_unit_note = f"Szargut chemical exergy {ex_specific:.3f} kWh_ex/kg"
        else:  # water_separation
            ex_specific_m3 = CHEMICAL_EXERGY_KWH_PER_KG["water_liquid"]  # kWh/kg ≈ kWh/m3
            f_e = ex_specific_m3
            ex_out = float(v.get("annual_water_m3", 0) or 0) * ex_specific_m3
            ex_unit_note = "liquid-water chemical exergy (negligible content; separation work is input-side)"
        if ex_out <= 0: raise ValueError("annual exergy output must be positive (check output fields for the selected output_type).")
        # upstream input cost
        lcoex_in = float(v.get("lcoex_in_usd_per_kwh_ex", 0) or 0)
        input_cost = float(v.get("input_cost_usd_per_kwh_energy", 0) or 0)
        if lcoex_in <= 0 and input_cost > 0:
            denom = f_e if ot != "fuel_chemical" else f_e
            lcoex_in = lcoex_from_energy_cost(input_cost, denom if denom > 0 else 1.0)
        eta_ex = float(v.get("eta_ex", 0) or 0)
        value, trace = lcoex_chain(lcoex_in, eta_ex, float(v.get("capex_usd", 0) or 0),
                                   float(v.get("opex_fixed_usd_yr", 0) or 0), disc, life, ex_out)
        trace.update({"output_type": ot, "exergy_factor": f_e, "t0_k": t0, "p0_bar": p0,
                      "reference_environment": f"T0={t0} K, p0={p0} bar",
                      "exergy_basis": ex_unit_note, "chained_from": v.get("chained_from", "direct_input"),
                      "substance": v.get("substance") if ot == "fuel_chemical" else None,
                      "supply_temp_k": (float(v.get("supply_temp_c", 150)) + 273.15) if ot == "heat" else None})
        return {"value": value, "trace": trace,
                "boundary": self.boundary_default + f" Reference environment T0={t0} K, p0={p0} bar; f_e={f_e:.4f} ({ex_unit_note}).",
                "extras": {"exergy_factor_display": f_e, "reference_environment": f"T0={t0} K · p0={p0} bar"},
                "alternatives": {"USD/MJ_ex": value / 3.6, "cents/kWh_ex": value * 100},
                "carbon_ready": {},
                "finance_ready": {"annual_output": ex_out, "output_unit": "kWh_ex/yr", "annual_cost_usd": value * ex_out,
                                  "levelized_cost_usd_per_unit": value},
                "lcoex_usd_per_kwh_ex": value}
