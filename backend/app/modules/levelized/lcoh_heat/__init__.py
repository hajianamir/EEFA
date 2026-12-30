"""LCOH — Levelized Cost of Heat (B1.1/B2.1).

Benchmarks: IEA SHC Task 54 Info Sheet A01 eq.(1) discounted form (German SFH
reference reproduced in tests: solar 13.9 €ct/kWh, conventional 11.9 €ct/kWh);
CRF annuity form per VDI 2067 practice. Temperature grades and technology
sub-types per B1.1. Heat-source type is a mandatory input (B1.1/B10).
"""
from __future__ import annotations
from typing import Any
from ..base import LevelizedMetricBase, F, FIN
from ..formulas.lcoh_heat import task54_lcoh, crf_lcoh_heat
from ..formulas.common import crf
from ..formulas.lcoex import carnot_factor

TECHS = ["gas_boiler_condensing", "gas_boiler_noncondensing", "oil_boiler", "biomass_boiler",
         "electric_resistance", "electric_electrode", "heat_pump_air", "heat_pump_ground",
         "heat_pump_water", "heat_pump_industrial_ht", "solar_thermal_flatplate",
         "solar_thermal_evacuated", "solar_thermal_concentrating", "geothermal_direct",
         "geothermal_egs", "district_heating", "chp_heat", "waste_heat_recovery"]
_PRESET_EFF = {"gas_boiler_condensing": 0.98, "gas_boiler_noncondensing": 0.88, "oil_boiler": 0.87,
               "biomass_boiler": 0.85, "electric_resistance": 0.99, "electric_electrode": 0.99,
               "heat_pump_air": 3.2, "heat_pump_ground": 4.2, "heat_pump_water": 4.0,
               "heat_pump_industrial_ht": 2.8, "solar_thermal_flatplate": 0.55,
               "solar_thermal_evacuated": 0.65, "solar_thermal_concentrating": 0.55,
               "geothermal_direct": 8.0, "geothermal_egs": 5.0, "district_heating": 1.0,
               "chp_heat": 0.55, "waste_heat_recovery": 0.85}

class LCOHHeat(LevelizedMetricBase):
    metric_id = "lcoh_heat"; display_name = "LCOH — Levelized Cost of Heat"; icon = "♨️"
    output_unit = "USD/kWh_th"; selector_key = "technology"
    description = "Levelized cost of useful heat for boilers, heat pumps, solar thermal, geothermal, district heating, CHP heat and waste-heat recovery — at low (≤150 °C), medium (150–400 °C) or high (>400 °C) temperature grade."
    boundary_default = "Plant-gate useful heat incl. conversion fuel/electricity, distribution losses (district) and optional TES; excludes building emitters unless in CAPEX."
    standards = ["IEA SHC Task 54 (LCOH eq. 1, Info Sheet A01)", "IEA SHC Task 71 (harmonized LCoH)", "VDI 2067 (life-cycle cost)", "DIN EN 832 (energy balance)", "ASHRAE heat-pump standards"]
    formula_notes = [
        "Task54: LCOH = [I0−S0 + Σ(Ct(1−TR)−DEPt·TR)/(1+r)^t − RV/(1+r)^T] / [Σ Et/(1+r)^t]",
        "CRF form: LCOH = [CRF·(CAPEX+TES) + OPEX + FuelCost + HeatSourceCost] / Q_useful",
        "Heat pump: Q = P_el·COP·FLH · (1−part-load loss); Boiler: Q = P_th·η·FLH",
        "Exergy (for LCOEx chaining): f_e = 1 − T0/T_supply; LCOEx_heat = LCOH / f_e",
    ]
    presets = {t: {"efficiency_or_cop": _PRESET_EFF[t]} for t in TECHS}
    fields = [
        F("technology", "Heat technology (sub-type)", "select", "baseline", "gas_boiler_condensing", "Changing technology changes efficiency/COP defaults and applicable cost lines.", "B1.1 technology list", options=TECHS),
        F("temperature_grade", "Temperature grade", "select", "technical", "low_le150", "Low ≤150 °C · Medium 150–400 °C · High >400 °C. Must match supply temperature (warning if not).", "B1.1 grades", options=["low_le150", "medium_150_400", "high_gt400"]),
        F("heat_source_type", "Heat source (mandatory)", "select", "technical", "priced_fuel", "Free excess heat vs priced source changes the cost stack fundamentally.", "B1.1 mandatory input", options=["priced_fuel", "ambient_free", "ground_free", "excess_waste_heat", "district_network", "solar_free"]),
        F("method", "Calculation method", "select", "financial", "crf", "crf = annuity form; task54 = IEA SHC discounted form with tax/depreciation/subsidy.", "IEA SHC Task 54", options=["crf", "task54"]),
        F("capacity_th_kw", "Thermal capacity (output rating)", "kW_th", "baseline", 1000, "For heat pumps read as electrical rating × COP handled via efficiency_or_cop field semantics (see Help).", "Manufacturer rating", 0),
        F("full_load_hours", "Full-load hours", "h/yr", "technical", 2000, "Seasonal part-load effects enter via part_load_degradation_pct.", "Design/load profile", 0, 8760, 50),
        F("efficiency_or_cop", "Thermal efficiency (boiler) or COP (heat pump)", "ratio", "technical", 0.98, "Boiler η on LHV; heat-pump COP at stated supply temperature.", "Manufacturer/ASHRAE rating", 0.05, 12, 0.05),
        F("part_load_degradation_pct", "Part-load/cycling degradation", "%", "technical", 5, "Average efficiency loss vs rating from part-load operation and cycling.", "VDI practice (indicative)", 0, 60, 1),
        F("distribution_loss_pct", "Distribution/network loss (district)", "%", "technical", 0, "Applies to district_heating; useful heat = generated × (1−loss).", "Operator data", 0, 60, 1),
        F("tes_capex_usd", "Thermal energy storage CAPEX (optional)", "USD", "project", 0, "TES as cost component (B1.1).", "User estimate", 0),
        F("fuel_price_usd_kwh", "Fuel/electricity input price", "USD/kWh_in", "regulatory", 0.055, "Gas ≈0.055 USD/kWh_LHV typical; electricity for heat pumps/electric boilers.", "Tariff schedule", 0),
        F("heat_source_cost_usd_kwh_th", "Priced heat-source cost (e.g. purchased district heat)", "USD/kWh_th", "regulatory", 0, "Zero for free sources (ambient/ground/waste/solar) — select heat_source_type accordingly.", "Contract/tariff", 0),
        F("fuel_ef_kg_per_gj", "Fuel emission factor", "kgCO2/GJ", "technical", 56.1, "IPCC natural gas 56.1; oil 74.1; biomass biogenic memo = lifecycle field of carbon module.", "IPCC 2006 Vol.2", 0),
        F("supply_temp_c", "Supply temperature", "°C", "technical", 70, "Drives COP validity and exergy factor (1 − T0/T).", "Design", -20, 1200, 5),
        F("t0_k", "Reference environment T0", "K", "technical", 298.15, "Szargut reference environment.", "Szargut et al. 1988", 250, 320, 0.5),
        # Task54 discounted-form fields
        F("subsidy_usd", "Subsidies/incentives S0 (Task54)", "USD", "financial", 0, "Deducted from initial investment in Task 54 form.", "Programme rules", 0),
        F("annual_heat_kwh_th", "Annual useful heat E (Task54)", "kWh_th/yr", "baseline", 10000, "Saved/useful final energy per Task 54 boundary.", "Yield model", 0,
          alt_units=[{"unit": "MWh_th", "label": "MWh_th", "factor_to_canonical": 1000.0}, {"unit": "GJ_th", "label": "GJ_th", "factor_to_canonical": 277.778}]),
        F("heat_degradation_rate", "Annual heat degradation", "/yr", "technical", 0.0, "Collector fouling/aging.", "Task 54 practice", 0, 0.05, 0.001),
        F("tax_rate", "Corporate tax rate TR (Task54)", "/yr", "financial", 0.0, "Residential Task 54: 0. Industrial/commercial only.", "Tax code", 0, 0.6, 0.01),
        F("depreciation_years", "Depreciation period (Task54)", "years", "financial", 20, "Straight-line DEP_t = (I0−S0)/years during period.", "", 1, 60, 1),
        F("residual_value_usd", "Residual value RV (Task54)", "USD", "financial", 0, "Residential Task 54: 0.", "", 0),
    ] + FIN
    range_checks = [
        {"field": "full_load_hours", "min": 500, "max": 8000, "unit": "h/yr", "message": "Building heat 1,000–3,000 FLH typical; industrial process heat up to ~8,000."},
        {"field": "supply_temp_c", "min": 30, "max": 600, "unit": "°C", "message": "Space heating 35–80 °C; district 70–120 °C; industrial steam 150–350 °C."},
    ]

    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        if not v.get("temperature_grade"): e.append("temperature_grade is mandatory (low_le150 / medium_150_400 / high_gt400) — calculation blocked (B1.1).")
        if not v.get("heat_source_type"): e.append("heat_source_type is mandatory (free excess heat vs priced source) — calculation blocked (B1.1).")
        t = float(v.get("supply_temp_c", 70) or 70); g = v.get("temperature_grade", "")
        if g == "low_le150" and t > 150: w.append(f"supply_temp_c={t} °C exceeds the low-grade boundary (≤150 °C) — reclassify temperature_grade.")
        if g == "medium_150_400" and not (150 < t <= 400): w.append(f"supply_temp_c={t} °C inconsistent with medium grade (150–400 °C).")
        if g == "high_gt400" and t <= 400: w.append(f"supply_temp_c={t} °C inconsistent with high grade (>400 °C).")
        tech = v.get("technology", "")
        if tech.startswith("heat_pump") and float(v.get("efficiency_or_cop", 1) or 1) < 1.2:
            w.append("Heat-pump COP < 1.2 looks like a boiler efficiency — check efficiency_or_cop semantics for the selected technology.")
        return e, w

    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        tech = v["technology"]; method = v.get("method", "crf")
        t_supply_k = float(v.get("supply_temp_c", 70)) + 273.15
        t0 = float(v.get("t0_k", 298.15)); f_e = carnot_factor(t_supply_k, t0)
        if method == "task54":
            i0 = float(v.get("capex_usd", 0) or 0); s0 = float(v.get("subsidy_usd", 0) or 0)
            dep_years = max(1, int(v.get("depreciation_years", 20))); life = int(v.get("lifetime_years", 20))
            dep_annual = (i0 - s0) / dep_years if dep_years else 0.0
            value, trace = task54_lcoh(i0, s0, float(v.get("opex_fixed_usd_yr", 0) or 0), float(v.get("tax_rate", 0) or 0),
                                       dep_annual, float(v.get("residual_value_usd", 0) or 0),
                                       float(v.get("annual_heat_kwh_th", 0) or 0), float(v.get("heat_degradation_rate", 0) or 0),
                                       float(v.get("discount_rate", 0.07)), life)
            q_useful = float(v.get("annual_heat_kwh_th", 0) or 0)
            trace.update({"method": "task54_discounted", "supply_temp_c": float(v.get("supply_temp_c", 70)), "exergy_factor": f_e, "t0_k": t0})
            fuel_ef = float(v.get("fuel_ef_kg_per_gj", 56.1) or 0)
            # indicative input energy for carbon intensity in task54 boundary
            eff = float(v.get("efficiency_or_cop", 1) or 1); input_kwh = q_useful / eff if eff else 0
            annual_t = input_kwh * 0.0036 * fuel_ef / 1000.0
        else:
            cap_kw = float(v.get("capacity_th_kw", 0) or 0); flh = float(v.get("full_load_hours", 0) or 0)
            eff_rated = float(v.get("efficiency_or_cop", 0) or 0)
            degr = float(v.get("part_load_degradation_pct", 0) or 0) / 100.0
            eff = eff_rated * (1 - degr)
            q_gross = cap_kw * flh
            dist_loss = float(v.get("distribution_loss_pct", 0) or 0) / 100.0
            if tech != "district_heating": dist_loss = dist_loss if v.get("technology") == "district_heating" else dist_loss
            q_useful = q_gross * (1 - dist_loss)
            if q_useful <= 0: raise ValueError("useful heat output must be positive (check capacity, full-load hours, distribution loss).")
            input_kwh = q_gross / eff if eff > 0 else 0.0
            fuel_cost = input_kwh * float(v.get("fuel_price_usd_kwh", 0) or 0)
            hs_cost = q_gross * float(v.get("heat_source_cost_usd_kwh_th", 0) or 0)
            value, trace = crf_lcoh_heat(float(v.get("capex_usd", 0) or 0), float(v.get("tes_capex_usd", 0) or 0),
                                         float(v.get("opex_fixed_usd_yr", 0) or 0), fuel_cost, hs_cost,
                                         float(v.get("discount_rate", 0.07)), int(v.get("lifetime_years", 20)), q_useful)
            fuel_ef = float(v.get("fuel_ef_kg_per_gj", 56.1) or 0)
            annual_t = input_kwh * 0.0036 * fuel_ef / 1000.0
            trace.update({"method": "crf_simplified", "capacity_th_kw": cap_kw, "full_load_hours": flh,
                          "efficiency_effective": eff, "gross_heat_kwh_th": q_gross, "useful_heat_kwh_th": q_useful,
                          "input_energy_kwh": input_kwh, "fuel_cost_usd_yr": fuel_cost, "heat_source_cost_usd_yr": hs_cost,
                          "distribution_loss_pct": dist_loss * 100, "supply_temp_c": float(v.get("supply_temp_c", 70)),
                          "exergy_factor": f_e, "t0_k": t0})
        intensity = (annual_t * 1000) / q_useful if q_useful else 0.0  # kg per kWh_th
        return {"value": value, "trace": trace,
                "boundary": self.boundary_default + f" Technology={tech}, grade={v.get('temperature_grade')}, heat_source={v.get('heat_source_type')}.",
                "extras": {"temperature_grade": v.get("temperature_grade"), "heat_source_type": v.get("heat_source_type"),
                           "supply_temp_k": t_supply_k, "exergy_output_kwh_ex_yr": q_useful * f_e},
                "alternatives": {"USD/MWh_th": value * 1000, "USD/GJ_th": value * 277.778},
                "carbon_ready": {"emission_intensity_kg_per_kwh_th": intensity, "annual_tco2e": annual_t, "unit": "kgCO2e/kWh_th"},
                "finance_ready": {"annual_output": q_useful, "output_unit": "kWh_th/yr", "annual_cost_usd": value * q_useful,
                                  "levelized_cost_usd_per_unit": value},
                "lcoex_usd_per_kwh_ex": value / f_e if f_e > 0 else None}
