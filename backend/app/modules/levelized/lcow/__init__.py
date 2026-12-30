"""LCOW — Levelized Cost of Water (B1.4/B2.4).

Formula: LCOW = [CRF*CAPEX + Annual_OPEX] / V_product (NREL/WaterTAP3
convention) or NPC form. Denominator is PRODUCT water; recovery ratio is
explicit. Water source type is MANDATORY (B10) — blocked with a clear error
when missing, mirroring the carrier addendum.
Reference anchors: utility-scale SWRO LCOW ~0.4–1.0 USD/m3 reported range
(Ashkelon 0.53, Tampa Bay 0.66, Carlsbad 1.61 USD/m3 — DesalData via
NAWI/WaterTAP3 pipe-parity analysis); conventional surface water ~0.27 USD/m3.
"""
from __future__ import annotations
from typing import Any
from ..base import LevelizedMetricBase, F, FIN
from ..formulas.lcow import lcow_crf, lcow_npc

SOURCES = ["seawater_swro", "seawater_msf", "seawater_med", "wastewater_secondary",
           "wastewater_tertiary", "potable_reuse", "well_groundwater", "river_potable",
           "river_industrial", "river_irrigation", "produced_water", "brackish_ro"]
_PRESETS = {
    "seawater_swro": {"energy_intensity_kwh_m3": 3.0, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.45, "membrane_replacement_usd_m3": 0.06, "chemical_cost_usd_m3": 0.05, "brine_disposal_usd_m3": 0.02, "capex_intensity_usd_per_m3day": 1400, "feed_tds_mg_l": 35000},
    "seawater_msf": {"energy_intensity_kwh_m3": 2.8, "thermal_kwh_m3": 60.0, "recovery_ratio": 0.20, "membrane_replacement_usd_m3": 0.0, "chemical_cost_usd_m3": 0.06, "brine_disposal_usd_m3": 0.02, "capex_intensity_usd_per_m3day": 2000, "feed_tds_mg_l": 35000},
    "seawater_med": {"energy_intensity_kwh_m3": 1.8, "thermal_kwh_m3": 45.0, "recovery_ratio": 0.30, "membrane_replacement_usd_m3": 0.0, "chemical_cost_usd_m3": 0.05, "brine_disposal_usd_m3": 0.02, "capex_intensity_usd_per_m3day": 1800, "feed_tds_mg_l": 35000},
    "wastewater_secondary": {"energy_intensity_kwh_m3": 0.6, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.95, "membrane_replacement_usd_m3": 0.0, "chemical_cost_usd_m3": 0.04, "sludge_handling_usd_m3": 0.08, "biogas_credit_usd_m3": 0.05, "capex_intensity_usd_per_m3day": 1100},
    "wastewater_tertiary": {"energy_intensity_kwh_m3": 0.9, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.90, "membrane_replacement_usd_m3": 0.02, "chemical_cost_usd_m3": 0.06, "sludge_handling_usd_m3": 0.08, "biogas_credit_usd_m3": 0.05, "capex_intensity_usd_per_m3day": 1500},
    "potable_reuse": {"energy_intensity_kwh_m3": 1.2, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.80, "membrane_replacement_usd_m3": 0.08, "chemical_cost_usd_m3": 0.07, "sludge_handling_usd_m3": 0.06, "biogas_credit_usd_m3": 0.05, "capex_intensity_usd_per_m3day": 2000},
    "well_groundwater": {"energy_intensity_kwh_m3": 0.34, "thermal_kwh_m3": 0.0, "recovery_ratio": 1.0, "membrane_replacement_usd_m3": 0.0, "chemical_cost_usd_m3": 0.02, "capex_intensity_usd_per_m3day": 400, "pumping_head_m": 80, "pump_efficiency": 0.7},
    "river_potable": {"energy_intensity_kwh_m3": 0.35, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.95, "membrane_replacement_usd_m3": 0.01, "chemical_cost_usd_m3": 0.05, "capex_intensity_usd_per_m3day": 800},
    "river_industrial": {"energy_intensity_kwh_m3": 0.30, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.95, "membrane_replacement_usd_m3": 0.01, "chemical_cost_usd_m3": 0.04, "capex_intensity_usd_per_m3day": 650},
    "river_irrigation": {"energy_intensity_kwh_m3": 0.08, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.98, "membrane_replacement_usd_m3": 0.0, "chemical_cost_usd_m3": 0.01, "capex_intensity_usd_per_m3day": 300},
    "produced_water": {"energy_intensity_kwh_m3": 2.5, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.70, "membrane_replacement_usd_m3": 0.10, "chemical_cost_usd_m3": 0.15, "capex_intensity_usd_per_m3day": 2500},
    "brackish_ro": {"energy_intensity_kwh_m3": 1.2, "thermal_kwh_m3": 0.0, "recovery_ratio": 0.75, "membrane_replacement_usd_m3": 0.05, "chemical_cost_usd_m3": 0.04, "brine_disposal_usd_m3": 0.03, "capex_intensity_usd_per_m3day": 900, "feed_tds_mg_l": 3000},
}

class LCOW(LevelizedMetricBase):
    metric_id = "lcow"; display_name = "LCOW — Levelized Cost of Water"; icon = "💧"
    output_unit = "USD/m3"; selector_key = "source_type"
    description = "Levelized cost of product water for SWRO/MSF/MED desalination, wastewater treatment & reuse, well and river water, produced water and brackish RO — per source type and product quality."
    boundary_default = "Treatment-plant gate incl. intake/pretreatment, energy, chemicals, membrane replacement and brine/sludge handling as costed in inputs; excludes distribution network."
    standards = ["ISO 24510/24511/24512/24513 (water services)", "WHO Guidelines for Drinking-water Quality", "NREL/WaterTAP3 LCOW convention ((CAPEX×CRF)+OPEX)/yield", "IEA/IRENA water-energy benchmarks", "AWWA M36", "ISO 14046 (water footprint)"]
    formula_notes = [
        "CRF form: LCOW = [CRF·CAPEX + Annual_OPEX] / V_product",
        "NPC form: LCOW = C_NPC × CRF / V_served, C_NPC = CAPEX + PV(OPEX+Replacements)",
        "Denominator = PRODUCT water = capacity × 365 × CF; Feed = Product / recovery",
        "Well pumping energy: E = rho·g·H/(3.6e6·eta) kWh/m3",
    ]
    presets = _PRESETS
    fields = [
        F("source_type", "Water source type (mandatory)", "select", "baseline", "seawater_swro", "Blocks calculation with a clear error when missing (B10).", "B1.4/B10 mandatory", options=SOURCES),
        F("product_quality", "Product water quality", "select", "technical", "potable", "Potable / industrial / irrigation treatment-level cost curve.", "WHO GDWQ / FAO", options=["potable", "industrial", "irrigation"]),
        F("method", "Calculation method", "select", "financial", "crf", "crf = annuity form; npc = net-present-cost form (off-grid/hybrid).", "NREL convention", options=["crf", "npc"]),
        F("capacity_m3_day", "Plant capacity (product)", "m3/day", "baseline", 100000, "", "Design", 0,
          alt_units=[{"unit": "m3/yr", "label": "m³/yr (nameplate, ×365)", "factor_to_canonical": 0.0027397}]),
        F("capacity_factor", "Capacity/availability factor", "fraction", "technical", 0.92, "Utilisation losses (fouling, maintenance downtime) hit LCOW hardest.", "Operator data", 0.05, 1, 0.01),
        F("recovery_ratio", "Recovery ratio (product/feed)", "fraction", "technical", 0.45, "SWRO 0.35–0.55 typical; denominator uses PRODUCT water.", "Plant design", 0.02, 1, 0.01),
        F("feed_tds_mg_l", "Feedwater TDS (salinity)", "mg/L", "technical", 35000, "Drives osmotic pressure/energy; seawater 30,000–40,000.", "Site analysis", 0),
        F("energy_intensity_kwh_m3", "Electricity intensity (excl. well pumping if head>0)", "kWh/m3", "technical", 3.0, "Modern SWRO whole-plant 2.5–4.0; MSF electric 2.5–3.5.", "IEA/IRENA benchmarks", 0, 30, 0.1),
        F("thermal_kwh_m3", "Thermal intensity (MSF/MED)", "kWh_th/m3", "technical", 0.0, "MSF ~60–80 kWh_th/m³ literature; MED lower with more effects.", "IRENA/IEA-ETSAP I12", 0, 250, 1),
        F("electricity_price_usd_kwh", "Electricity price", "USD/kWh", "regulatory", 0.07, "", "Tariff/PPA", 0),
        F("thermal_price_usd_kwh_th", "Thermal energy price (steam/heat source)", "USD/kWh_th", "regulatory", 0.03, "MSF/MED only.", "Heat contract", 0),
        F("membrane_replacement_usd_m3", "Membrane replacement (annualized)", "USD/m3", "project", 0.06, "Recurring CAPEX line for RO pathways (B1.4).", "Plant O&M records", 0),
        F("chemical_cost_usd_m3", "Chemicals (antiscalant, chlorine, coagulant)", "USD/m3", "project", 0.05, "", "Plant records", 0),
        F("brine_disposal_usd_m3", "Brine/reject handling", "USD/m3_product", "project", 0.02, "Per m3 product water.", "Disposal contract", 0),
        F("sludge_handling_usd_m3", "Sludge handling (wastewater)", "USD/m3", "project", 0.0, "", "Plant records", 0),
        F("biogas_credit_usd_m3", "Biogas energy-recovery credit (wastewater)", "USD/m3", "project", 0.0, "Subtracted from OPEX where energy recovery exists.", "Plant records", 0),
        F("capex_intensity_usd_per_m3day", "CAPEX intensity (if capex_usd = 0)", "USD/(m3/day)", "financial", 1400, "SWRO ~600–2,000 USD/(m³/day) by scale/site (indicative).", "Literature range — replace with EPC estimate", 0),
        F("pumping_head_m", "Pumping head (well pathways)", "m", "technical", 0, "If >0, pumping energy replaces energy_intensity field.", "Well hydraulics", 0),
        F("pump_efficiency", "Pump+motor efficiency (wire-to-water)", "fraction", "technical", 0.7, "", "Manufacturer curve", 0.1, 1, 0.01),
        F("grid_ef_kg_kwh", "Grid emission factor", "kgCO2/kWh", "technical", 0.23, "", "IEA/EEA grid EF", 0),
    ] + [f for f in FIN if f["key"] != "capex_usd"] + [
        F("capex_usd", "CAPEX (direct override; 0 = intensity × capacity)", "USD", "financial", 0, "Set >0 to override the capex_intensity × capacity estimate.", "EPC estimate", 0),
    ]
    range_checks = [
        {"field": "energy_intensity_kwh_m3", "min": 0.03, "max": 6.0, "unit": "kWh/m3", "message": "SWRO 2.5–4.0 (whole plant to ~5); secondary wastewater 0.3–1.2; river potable 0.2–0.4."},
        {"field": "recovery_ratio", "min": 0.08, "max": 1.0, "unit": "", "message": "SWRO 35–55%; MSF 10–35%; MED 20–45%; wastewater reuse 80–95%."},
        {"field": "capacity_factor", "min": 0.5, "max": 1.0, "unit": "", "message": "Utilisation has the greatest LCOW impact over plant life (WaterTAP3 pipe-parity)."},
    ]

    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        src = v.get("source_type", "")
        if src == "seawater_swro":
            ei = float(v.get("energy_intensity_kwh_m3", 3) or 3)
            if ei > 5.0 or ei < 2.0: w.append(f"SWRO electricity intensity {ei} kWh/m3 outside modern published range 2.5–4.0 (whole-plant to ~5).")
            r = float(v.get("recovery_ratio", 0.45) or 0.45)
            if r > 0.6: w.append(f"SWRO recovery {r} above typical single-pass 0.35–0.55 — scaling/boron constraints likely.")
        return e, w

    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        src = v["source_type"]
        cap_day = float(v.get("capacity_m3_day", 0) or 0); cf = float(v.get("capacity_factor", 0.92) or 0)
        product = cap_day * 365.0 * cf
        if product <= 0: raise ValueError("annual product water must be positive (check capacity and capacity factor).")
        rec = float(v.get("recovery_ratio", 0.45) or 0.45)
        feed = product / rec if rec > 0 else 0.0
        head = float(v.get("pumping_head_m", 0) or 0)
        if src == "well_groundwater" and head > 0:
            eta_p = float(v.get("pump_efficiency", 0.7) or 0.7)
            ei_elec = 1000 * 9.81 * head / (3.6e6 * eta_p)
            ei_source = "pumping_formula_rho_g_H_over_eta"
        else:
            ei_elec = float(v.get("energy_intensity_kwh_m3", 0) or 0); ei_source = "input_field"
        ei_th = float(v.get("thermal_kwh_m3", 0) or 0)
        e_price = float(v.get("electricity_price_usd_kwh", 0) or 0); th_price = float(v.get("thermal_price_usd_kwh_th", 0) or 0)
        variable_per_m3 = (ei_elec * e_price + ei_th * th_price
                           + float(v.get("membrane_replacement_usd_m3", 0) or 0)
                           + float(v.get("chemical_cost_usd_m3", 0) or 0)
                           + float(v.get("brine_disposal_usd_m3", 0) or 0)
                           + float(v.get("sludge_handling_usd_m3", 0) or 0)
                           - float(v.get("biogas_credit_usd_m3", 0) or 0))
        opex_annual = variable_per_m3 * product + float(v.get("opex_fixed_usd_yr", 0) or 0)
        capex_direct = float(v.get("capex_usd", 0) or 0)
        capex = capex_direct if capex_direct > 0 else float(v.get("capex_intensity_usd_per_m3day", 0) or 0) * cap_day
        disc = float(v.get("discount_rate", 0.07)); life = int(v.get("lifetime_years", 20))
        method = v.get("method", "crf")
        if method == "npc":
            # replacements annualized note = membrane line (level USD/yr)
            repl_annual = float(v.get("membrane_replacement_usd_m3", 0) or 0) * product
            value, trace = lcow_npc(capex, opex_annual, repl_annual, 0.0, disc, life, product)
            trace["method"] = "npc"
        else:
            value, trace = lcow_crf(capex, opex_annual, disc, life, product)
            trace["method"] = "crf"
        grid_ef = float(v.get("grid_ef_kg_kwh", 0.23) or 0)
        intensity = ei_elec * grid_ef + ei_th * 0.202  # 56.1 kg/GJ = 0.202 kg/kWh_th
        trace.update({"source_type": src, "product_quality": v.get("product_quality"),
                      "capacity_m3_day": cap_day, "capacity_factor": cf, "product_m3_yr": product,
                      "feed_m3_yr": feed, "recovery_ratio": rec,
                      "electricity_intensity_kwh_m3": ei_elec, "ei_source": ei_source,
                      "thermal_intensity_kwh_m3": ei_th, "variable_opex_usd_per_m3": variable_per_m3,
                      "opex_annual_usd": opex_annual, "capex_usd": capex,
                      "feed_tds_mg_l": float(v.get("feed_tds_mg_l", 0) or 0),
                      "brine_m3_yr": feed - product})
        return {"value": value, "trace": trace,
                "boundary": self.boundary_default + f" Source={src}, quality={v.get('product_quality')}.",
                "extras": {"denominator_note": "Product water only — feedwater shown for recovery audit.",
                           "exergy_note": "Liquid-water chemical exergy ~0.014 kWh/m3 (negligible); LCOEx not meaningful for water content — see LCOEx desalination chaining (input exergy)."},
                "alternatives": {"USD/L": value / 1000.0, "USD/1000m3": value * 1000},
                "carbon_ready": {"emission_intensity_kg_per_m3": intensity, "annual_tco2e": intensity * product / 1000.0, "unit": "kgCO2e/m3"},
                "finance_ready": {"annual_output": product, "output_unit": "m3/yr", "annual_cost_usd": value * product,
                                  "levelized_cost_usd_per_unit": value},
                "lcoex_usd_per_kwh_ex": None}
