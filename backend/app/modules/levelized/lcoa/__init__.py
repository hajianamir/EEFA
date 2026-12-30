"""LCOA — Levelized Cost of Ammonia (B1.5/B2.5).

Reference anchors (IRENA/AEA Innovation Outlook: Renewable Ammonia, 2022):
grey (fossil) ammonia ~110–340 USD/t; fossil+CCS ~170–465 USD/t (mitigation
60–90 USD/tCO2); renewable (green) ~720 USD/t at best-resource sites today,
falling toward ~310 USD/t by 2050; renewable H2 ≈90% of green ammonia cost.
H2 source (on-site vs purchased) is a mandatory selection (B10); on-site H2
cost is chained from an LCOH-H2-style calculation or a saved scenario value.
"""
from __future__ import annotations
from typing import Any
from ..base import LevelizedMetricBase, F, FIN
from ..formulas.lcoa import lcoa_value
from ..formulas.common import crf
from ..formulas.lcoh_h2 import stack_replacement_annual
from ..formulas.lcoex import CHEMICAL_EXERGY_KWH_PER_KG

PATHS = ["green_pem", "green_alkaline", "green_soec", "grey_smr", "grey_coal",
         "blue_smr", "blue_atr", "blue_coal", "hybrid_blue_green"]
_PRESETS: dict[str, dict[str, Any]] = {
    "green_pem": {"efficiency_lhv": 0.66, "electrolyzer_capex_usd_kw": 2450, "emission_intensity_kg_per_t": 60},
    "green_alkaline": {"efficiency_lhv": 0.68, "electrolyzer_capex_usd_kw": 2000, "emission_intensity_kg_per_t": 60},
    "green_soec": {"efficiency_lhv": 0.80, "electrolyzer_capex_usd_kw": 3000, "emission_intensity_kg_per_t": 50},
    "grey_smr": {"ng_consumption_gj_per_t": 28, "emission_intensity_kg_per_t": 2100},
    "grey_coal": {"ng_consumption_gj_per_t": 45, "emission_intensity_kg_per_t": 3400},
    "blue_smr": {"ng_consumption_gj_per_t": 31, "co2_captured_t_per_t": 1.6, "emission_intensity_kg_per_t": 500},
    "blue_atr": {"ng_consumption_gj_per_t": 27, "co2_captured_t_per_t": 1.9, "emission_intensity_kg_per_t": 350},
    "blue_coal": {"ng_consumption_gj_per_t": 48, "co2_captured_t_per_t": 2.8, "emission_intensity_kg_per_t": 700},
    "hybrid_blue_green": {"efficiency_lhv": 0.68, "electrolyzer_capex_usd_kw": 2000, "ng_consumption_gj_per_t": 14, "co2_captured_t_per_t": 0.8, "emission_intensity_kg_per_t": 300},
}

class LCOA(LevelizedMetricBase):
    metric_id = "lcoa"; display_name = "LCOA — Levelized Cost of Ammonia"; icon = "NH₃"
    output_unit = "USD/t_NH3"; selector_key = "pathway"
    description = "Levelized cost of ammonia (green/blue/grey, PEM/ALK/SOEC + Haber-Bosch, SMR/ATR/coal ± CCS) per tonne NH3, with selectable on-site vs purchased hydrogen."
    boundary_default = "Battery-limit ammonia incl. ASU (N2), Haber-Bosch loop and utilities; storage/transport to delivery only if storage_transport_usd_per_t > 0. CCS capture + transport/storage added for blue pathways."
    standards = ["IRENA/AEA Innovation Outlook: Renewable Ammonia (2022)", "IEA ammonia production cost methodology", "DOE H2A (cash-flow LCOA methodology)", "ISO 5789 / ISO 710 (anhydrous ammonia specification)"]
    formula_notes = [
        "LCOA = [CRF·CAPEX + OPEX + H2 + N2(ASU) + Electricity + NG + CCS + Storage] / t_NH3/yr",
        "Stoichiometric H2 demand: 176.5 kg H2 per tonne NH3 (3/17 mass)",
        "On-site green H2: electrolyzer CRF + stack annualization + electricity, chained LCOH-H2 style",
    ]
    presets = _PRESETS
    fields = [
        F("pathway", "Ammonia pathway", "select", "baseline", "green_alkaline", "Green/blue/grey presets shift H2 source costs and emission intensity.", "B1.5 pathways; IRENA/AEA 2022", options=PATHS),
        F("h2_source", "Hydrogen source (mandatory)", "select", "regulatory", "on_site", "On-site production (couples to LCOH-H2) vs purchased H2 price.", "B1.5/B10 mandatory select", options=["on_site", "purchased"]),
        F("capacity_t_per_day", "Ammonia capacity", "t/day", "baseline", 2200, "World-scale plant ~2,200 t/day ≈ 800 kt/yr at 8,000 h.", "Design", 0),
        F("operating_hours_yr", "Operating hours (mandatory)", "h/yr", "technical", 8000, "Annual output = capacity × hours/24 — mandatory per B1.5.", "Design", 100, 8760, 100),
        F("h2_consumption_kg_per_t", "H2 consumption", "kg/t NH3", "technical", 176.5, "Stoichiometric 176.47 kg/t (3 H2 per NH3) + purge losses via override.", "Stoichiometry (3/17)", 150, 220, 0.5),
        F("h2_price_usd_kg", "Purchased H2 price / chained LCOH-H2 value", "USD/kg", "regulatory", 3.5, "Used when h2_source=purchased (or chained scenario value supplied).", "LCOH-H2 module / market", 0),
        F("electrolyzer_capacity_kw", "Electrolyzer capacity (on-site green)", "kW", "baseline", 260000, "Sized ≈ annual H2 demand × 33.333/η ÷ hours — enter per design.", "Design", 0),
        F("electrolyzer_capex_usd_kw", "Electrolyzer CAPEX intensity", "USD/kW", "financial", 2000, "IEA GHR2024: ALK ~2,000, PEM ~2,450 USD/kW installed (non-China).", "IEA GHR 2024", 100, 8000, 50),
        F("efficiency_lhv", "Electrolyzer efficiency (LHV)", "fraction", "technical", 0.68, "Green pathways only.", "IEA GHR 2024 annex", 0.3, 1, 0.01),
        F("electricity_price_usd_kwh", "Electricity price (electrolysis, ASU, HB loop)", "USD/kWh", "regulatory", 0.04, "Dedicated renewable PPA typically 20–50 USD/MWh at best sites.", "PPA/tariff", 0),
        F("ng_consumption_gj_per_t", "Natural gas consumption (grey/blue routes)", "GJ/t NH3", "technical", 0, "SMR route ~28 GJ/t incl. fuel (indicative); coal route higher (preset).", "Process design (indicative)", 0, 80, 0.5),
        F("ng_price_usd_gj", "Natural gas price", "USD/GJ", "regulatory", 5.0, "", "Gas contract", 0),
        F("co2_captured_t_per_t", "CO2 captured (blue pathways)", "tCO2/t NH3", "technical", 0, "SMR blue ~1.6 t/t at 90% process capture (indicative).", "Design (indicative)", 0, 4, 0.1),
        F("ccs_cost_usd_t_co2", "CCS cost (capture+transport+storage)", "USD/tCO2", "regulatory", 60, "IRENA mitigation cost 60–90 USD/tCO2 range.", "IRENA/AEA 2022", 0),
        F("asu_capex_usd", "Air separation unit CAPEX", "USD", "financial", 40000000, "N2 supply: cryogenic ASU incl. compression allowance.", "Vendor estimate", 0),
        F("asu_energy_kwh_per_t", "ASU energy", "kWh/t NH3", "technical", 300, "~823 kg N2 per t NH3 at ~0.35 kWh/kg N2 (indicative).", "Process literature", 0, 1500, 10),
        F("haber_bosch_capex_usd", "Haber-Bosch loop CAPEX (incl. synthesis, refrigeration)", "USD", "financial", 120000000, "Excludes electrolyzer/ASU lines above.", "Vendor estimate", 0),
        F("hb_energy_kwh_per_t", "Haber-Bosch loop energy (compression, refrigeration)", "kWh/t NH3", "technical", 750, "Modern loops incl. utilities (indicative; older plants higher).", "Process literature", 0, 3000, 25),
        F("catalyst_cost_usd_per_t", "Catalyst & chemicals", "USD/t NH3", "project", 8, "Fe/Ru catalyst amortized + process chemicals.", "Vendor estimate", 0),
        F("storage_transport_usd_per_t", "Storage & transport adder (optional boundary)", "USD/t", "financial", 0, "Set >0 only for delivered-ammonia boundary.", "Logistics estimate", 0),
        F("emission_intensity_kg_per_t", "Emission intensity (preset by pathway, overridable)", "kgCO2e/t NH3", "technical", 60, "Grey SMR ~2,100; blue ~350–700; green ~50–60 (lifecycle, indicative).", "IRENA/AEA 2022 ranges", 0),
        F("allocation_method", "Co-product allocation method", "select", "financial", "none_single_product", "Required selection if co-products exist (B10): energy/mass/economic or none.", "B10", options=["none_single_product", "energy", "mass", "economic"]),
        F("co_product_share_pct", "Co-product share of joint cost", "%", "financial", 0, "0 = single-product ammonia plant.", "Plant slate", 0, 60, 1),
    ] + FIN
    range_checks = [
        {"field": "operating_hours_yr", "min": 6000, "max": 8760, "unit": "h/yr", "message": "Baseload ammonia ~8,000 h/yr; flexible renewable-coupled plants lower (buffer storage)."},
        {"field": "h2_consumption_kg_per_t", "min": 176, "max": 195, "unit": "kg/t", "message": "Stoichiometric minimum 176.5 kg/t; purge losses raise design values."},
    ]

    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        if not v.get("h2_source"): e.append("h2_source is mandatory (on_site vs purchased) — calculation blocked (B1.5).")
        m = self.merged_values(v)
        if float(m.get("operating_hours_yr", 0) or 0) <= 0: e.append("operating_hours_yr is mandatory and must be > 0 (B1.5).")
        if float(m.get("capacity_t_per_day", 0) or 0) <= 0: e.append("capacity_t_per_day must be > 0.")
        return e, w

    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        p = v["pathway"]; disc = float(v.get("discount_rate", 0.07)); life = int(v.get("lifetime_years", 20))
        cap_t_day = float(v.get("capacity_t_per_day", 0) or 0); hours = float(v.get("operating_hours_yr", 0) or 0)
        annual_t = cap_t_day * hours / 24.0
        if annual_t <= 0: raise ValueError("annual ammonia production must be positive.")
        h2_kg_t = float(v.get("h2_consumption_kg_per_t", 176.5) or 176.5)
        annual_h2_kg = annual_t * h2_kg_t
        e_price = float(v.get("electricity_price_usd_kwh", 0) or 0)
        crf_life = crf(disc, life)
        # --- hydrogen cost ---
        el_capex_ann = 0.0; stack_ann = 0.0; h2_cost_annual = 0.0; h2_unit = 0.0
        ng_route = not p.startswith("green")
        if v.get("h2_source") == "on_site" and p.startswith("green"):
            kw = float(v.get("electrolyzer_capacity_kw", 0) or 0)
            eta = float(v.get("efficiency_lhv", 0.68) or 0.68)
            el_capex = kw * float(v.get("electrolyzer_capex_usd_kw", 0) or 0)
            el_capex_ann = crf_life * el_capex
            stack_ann, _ = stack_replacement_annual(el_capex, 0.15, 8, life, disc)
            el_elec_cost = annual_h2_kg * (33.333 / eta) * e_price if eta > 0 else 0.0
            h2_cost_annual = el_capex_ann + stack_ann + el_elec_cost
            h2_unit = h2_cost_annual / annual_h2_kg if annual_h2_kg else 0.0
        elif v.get("h2_source") == "purchased":
            h2_unit = float(v.get("h2_price_usd_kg", 0) or 0)
            h2_cost_annual = annual_h2_kg * h2_unit
        # on-site fossil (grey/blue/hybrid): H2 cost sits in the NG route below
        # --- nitrogen (ASU): energy only here; ASU CAPEX enters joint CAPEX below ---
        asu_energy_cost = annual_t * float(v.get("asu_energy_kwh_per_t", 0) or 0) * e_price
        # --- Haber-Bosch energy + catalyst ---
        hb_energy_cost = annual_t * float(v.get("hb_energy_kwh_per_t", 0) or 0) * e_price
        catalyst_cost = annual_t * float(v.get("catalyst_cost_usd_per_t", 0) or 0)
        # --- NG + CCS (fossil on-site routes) ---
        ng_cost = 0.0
        if ng_route and v.get("h2_source") != "purchased":
            ng_cost = annual_t * float(v.get("ng_consumption_gj_per_t", 0) or 0) * float(v.get("ng_price_usd_gj", 0) or 0)
        ccs_cost = annual_t * float(v.get("co2_captured_t_per_t", 0) or 0) * float(v.get("ccs_cost_usd_t_co2", 0) or 0)
        # --- joint CAPEX (base + ASU + HB), co-product allocation applied once ---
        base_capex = float(v.get("capex_usd", 0) or 0)
        asu_capex = float(v.get("asu_capex_usd", 0) or 0)
        hb_capex = float(v.get("haber_bosch_capex_usd", 0) or 0)
        total_capex = base_capex + asu_capex + hb_capex
        alloc_method = v.get("allocation_method", "none_single_product")
        share_co = float(v.get("co_product_share_pct", 0) or 0) / 100.0 if alloc_method != "none_single_product" else 0.0
        joint_capex_ann = crf_life * total_capex
        joint_capex_ann_alloc = joint_capex_ann * (1 - share_co)
        storage_cost = annual_t * float(v.get("storage_transport_usd_per_t", 0) or 0)
        opex = float(v.get("opex_fixed_usd_yr", 0) or 0) + catalyst_cost
        total_annual = (joint_capex_ann_alloc + opex + h2_cost_annual + asu_energy_cost
                        + hb_energy_cost + ng_cost + ccs_cost + storage_cost)
        value = total_annual / annual_t
        trace = {"crf": crf_life, "pathway": p, "h2_source": v.get("h2_source"),
                 "h2_unit_cost_usd_per_kg": h2_unit, "annual_h2_kg": annual_h2_kg,
                 "operating_hours_yr": hours, "capacity_t_per_day": cap_t_day, "annual_t_nh3": annual_t,
                 "joint_capex_usd": total_capex, "joint_capex_annualized_usd_alloc": joint_capex_ann_alloc,
                 "asu_energy_cost_usd_yr": asu_energy_cost, "hb_energy_cost_usd_yr": hb_energy_cost,
                 "catalyst_cost_usd_yr": catalyst_cost, "ng_cost_usd_yr": ng_cost, "ccs_cost_usd_yr": ccs_cost,
                 "electrolyzer_capex_annualized_usd": el_capex_ann, "stack_annual_usd": stack_ann,
                 "h2_cost_usd_yr": h2_cost_annual, "allocation_method": alloc_method,
                 "co_product_share_pct": share_co * 100, "annualized_total_usd": total_annual}
        intensity = float(v.get("emission_intensity_kg_per_t", 0) or 0)
        ex_per_t = CHEMICAL_EXERGY_KWH_PER_KG["ammonia"] * 1000.0
        f_e = ex_per_t / (18.6 / 3.6 * 1000.0)
        trace["exergy_factor"] = f_e
        return {"value": value, "trace": trace,
                "boundary": self.boundary_default + f" Pathway={p}, H2={v.get('h2_source')}.",
                "extras": {"allocation_note": "Joint CAPEX allocated by selected basis; feedstock/product-specific costs not allocated."},
                "alternatives": {"USD/kg_NH3": value / 1000.0, "USD/MWh_LHV": value * 1000 / (18.6 / 3.6 * 1000)},
                "carbon_ready": {"emission_intensity_kg_per_t_nh3": intensity, "annual_tco2e": intensity * annual_t / 1000.0, "unit": "kgCO2e/t_NH3"},
                "finance_ready": {"annual_output": annual_t, "output_unit": "t_NH3/yr", "annual_cost_usd": total_annual,
                                  "levelized_cost_usd_per_unit": value},
                "lcoex_usd_per_kwh_ex": (value / 1000.0) / CHEMICAL_EXERGY_KWH_PER_KG["ammonia"]}
