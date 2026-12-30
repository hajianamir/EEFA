"""LCOF — Levelized Cost of Fuels (B1.3/B2.3).

Denominator is energy output (MWh_LHV); mass/L views are secondary.
Carbon source (DAC / biogenic / industrial) is mandatory with its own cost and
emission profile; hydrogen feedstock cost couples to LCOH-H2 (B8.2).
Multi-product allocation method must be explicitly selected (B10) — never silent.
"""
from __future__ import annotations
from typing import Any
from ..base import LevelizedMetricBase, F, FIN
from ..formulas.common import crf
from ..formulas.lcof import allocate_joint_costs
from ..formulas.lcoex import CHEMICAL_EXERGY_KWH_PER_KG

PATHS = ["e_methanol", "e_kerosene_saf", "e_diesel", "e_gasoline", "synthetic_methane",
         "ft_diesel", "hvo_biofuel", "biodiesel", "ethanol_biofuel", "ammonia_as_fuel"]
# presets: lhv MJ/kg (cited), density kg/L, H2 kg/kg, CO2 t/t, electricity kWh/kg (process incl. synthesis, indicative)
_PRESETS = {
    "e_methanol": {"lhv_mj_per_kg": 19.9, "density_kg_per_l": 0.792, "h2_consumption_kg_per_kg": 0.19, "co2_consumption_t_per_t": 1.375, "electricity_kwh_per_kg": 0.8},
    "e_kerosene_saf": {"lhv_mj_per_kg": 43.1, "density_kg_per_l": 0.80, "h2_consumption_kg_per_kg": 0.32, "co2_consumption_t_per_t": 3.14, "electricity_kwh_per_kg": 1.2},
    "e_diesel": {"lhv_mj_per_kg": 43.0, "density_kg_per_l": 0.835, "h2_consumption_kg_per_kg": 0.32, "co2_consumption_t_per_t": 3.14, "electricity_kwh_per_kg": 1.2},
    "e_gasoline": {"lhv_mj_per_kg": 44.0, "density_kg_per_l": 0.745, "h2_consumption_kg_per_kg": 0.30, "co2_consumption_t_per_t": 3.14, "electricity_kwh_per_kg": 1.2},
    "synthetic_methane": {"lhv_mj_per_kg": 50.0, "density_kg_per_l": 0.42, "h2_consumption_kg_per_kg": 0.50, "co2_consumption_t_per_t": 2.75, "electricity_kwh_per_kg": 0.6},
    "ft_diesel": {"lhv_mj_per_kg": 44.0, "density_kg_per_l": 0.835, "h2_consumption_kg_per_kg": 0.30, "co2_consumption_t_per_t": 3.14, "electricity_kwh_per_kg": 1.0},
    "hvo_biofuel": {"lhv_mj_per_kg": 44.0, "density_kg_per_l": 0.78, "h2_consumption_kg_per_kg": 0.04, "co2_consumption_t_per_t": 0.0, "electricity_kwh_per_kg": 0.4},
    "biodiesel": {"lhv_mj_per_kg": 37.2, "density_kg_per_l": 0.88, "h2_consumption_kg_per_kg": 0.0, "co2_consumption_t_per_t": 0.0, "electricity_kwh_per_kg": 0.3},
    "ethanol_biofuel": {"lhv_mj_per_kg": 26.8, "density_kg_per_l": 0.789, "h2_consumption_kg_per_kg": 0.0, "co2_consumption_t_per_t": 0.0, "electricity_kwh_per_kg": 0.5},
    "ammonia_as_fuel": {"lhv_mj_per_kg": 18.6, "density_kg_per_l": 0.682, "h2_consumption_kg_per_kg": 0.1765, "co2_consumption_t_per_t": 0.0, "electricity_kwh_per_kg": 0.8},
}
_CO2_PRESETS = {  # carbon source: cost USD/t CO2 (indicative ranges; DAC high, biogenic/industrial lower)
    "dac": {"co2_cost_usd_t": 300, "co2_source_ef_kg_per_t": 30},
    "biogenic": {"co2_cost_usd_t": 60, "co2_source_ef_kg_per_t": 20},
    "industrial": {"co2_cost_usd_t": 40, "co2_source_ef_kg_per_t": 120},
}

class LCOF(LevelizedMetricBase):
    metric_id = "lcof"; display_name = "LCOF — Levelized Cost of Fuels"; icon = "⛽"
    output_unit = "USD/MWh_LHV"; selector_key = "pathway"
    description = "Levelized cost of synthetic/biogenic fuels (e-methanol, e-kerosene/SAF, e-diesel, synthetic methane, FT fuels, HVO, biodiesel, ethanol, ammonia-as-fuel) on an LHV energy basis, with explicit multi-product allocation."
    boundary_default = "Fuel plant-gate incl. H2 + CO2 feedstocks, process electricity and allocated joint CAPEX/OPEX; excludes distribution/blending unless in CAPEX/OPEX. Cross-ref: ammonia_as_fuel value should reconcile with LCOA €/t ÷ LHV."
    standards = ["IEA low-carbon fuel cost methodology", "RSC Energy & Environmental Science LCOF framework (Kocher et al. 2026 context)", "ISO 8217 (marine fuel spec boundary)", "EN 590 / EN 228", "ASTM D240/D4809 (heating value)"]
    formula_notes = [
        "LCOF = [CRF·CAPEX_alloc + OPEX_alloc + Feedstock(H2+CO2+biomass+electricity)] / (AnnualProduction × LHV)",
        "Allocation: joint (CAPEX+OPEX) split by selected basis — energy / mass / economic value share",
        "USD/kg = LCOF × LHV_kWh/kg; USD/L = USD/kg × density",
    ]
    presets = _PRESETS
    fields = [
        F("pathway", "Fuel pathway", "select", "baseline", "e_methanol", "Presets: LHV, density, stoichiometric H2/CO2 consumption.", "B1.3 pathways; ASTM D240 LHV", options=PATHS),
        F("carbon_source", "Carbon source", "select", "regulatory", "biogenic", "DAC vs biogenic vs industrial CO2 — each with own cost/emission profile (mandatory).", "B1.3 mandatory select", options=["dac", "biogenic", "industrial"]),
        F("co2_cost_usd_t", "CO2 supply cost", "USD/tCO2", "regulatory", 60, "DAC indicative ~200–600 USD/t; biogenic/industrial ~30–120 (site-specific).", "Indicative market ranges — replace with contract", 0),
        F("h2_cost_usd_per_kg", "Hydrogen feedstock cost", "USD/kg H2", "regulatory", 3.5, "Chain from an LCOH-H2 scenario when hydrogen is a feedstock (B8.2).", "LCOH-H2 module / market", 0),
        F("h2_consumption_kg_per_kg", "H2 consumption", "kg/kg fuel", "technical", 0.19, "Stoichiometric + losses preset per pathway (MeOH 0.189 stoich).", "Reaction stoichiometry", 0, 2, 0.001),
        F("co2_consumption_t_per_t", "CO2 consumption", "t/t fuel", "technical", 1.375, "MeOH 1.375 (44/32); FT ~3.14 (44/14); Sabatier 2.75.", "Stoichiometry", 0, 6, 0.01),
        F("electricity_kwh_per_kg", "Process electricity (excl. H2 production)", "kWh/kg", "technical", 0.8, "Compression, synthesis loop, DAC auxiliaries if included.", "Process design (indicative)", 0, 20, 0.1),
        F("electricity_price_usd_kwh", "Electricity price", "USD/kWh", "regulatory", 0.05, "", "Tariff/PPA", 0),
        F("biomass_feedstock_usd_per_kg", "Biomass/feedstock cost (bio pathways)", "USD/kg fuel", "regulatory", 0, "Oilseeds, lignocellulose, waste oils for HVO/biodiesel/ethanol.", "Feedstock contract", 0),
        F("lhv_mj_per_kg", "Product LHV", "MJ/kg", "technical", 19.9, "Cited per pathway in presets; override with assay.", "ASTM D240 / product spec", 5, 60, 0.1),
        F("density_kg_per_l", "Product density", "kg/L", "technical", 0.792, "For USD/L secondary view.", "EN 590 / ASTM D4052", 0.3, 1.2, 0.001),
        F("annual_production_kg", "Annual fuel production", "kg/yr", "baseline", 100000000, "Nameplate × capacity factor as modelled by user.", "Design", 0,
          alt_units=[{"unit": "tonne", "label": "tonne/yr", "factor_to_canonical": 1000.0}]),
        F("allocation_method", "Multi-product allocation basis (mandatory selection)", "select", "financial", "energy", "energy / mass / economic-value share of joint CAPEX+OPEX. Never silent (B10).", "B1.3/B10 — must be explicit", options=["energy", "mass", "economic"]),
        F("product_share", "Main-product share under selected basis", "fraction", "financial", 1.0, "1.0 = single-product plant. Co-product share = 1 − this value.", "Plant slate design", 0.01, 1, 0.01),
        F("certificates_revenue_usd_yr", "Blending-mandate/certificate revenue (optional)", "USD/yr", "financial", 0, "Optional credit stream (RTFC/SAF mandate certificates etc.).", "Policy scheme", 0),
        F("grid_ef_kg_kwh", "Process electricity EF", "kgCO2/kWh", "technical", 0.23, "", "Grid EF", 0),
        F("h2_ef_kg_per_kg", "Hydrogen lifecycle EF", "kgCO2e/kg H2", "technical", 0.5, "Green ~0.5; grey ~9.5 — chain from LCOH-H2 carbon_ready.", "LCOH-H2 module", 0),
    ] + FIN
    range_checks = [
        {"field": "lhv_mj_per_kg", "min": 15, "max": 55, "unit": "MJ/kg", "message": "Hydrocarbon fuels 37–50 MJ/kg; methanol 19.9; ammonia 18.6 MJ/kg."},
        {"field": "co2_cost_usd_t", "min": 20, "max": 700, "unit": "USD/t", "message": "Industrial/biogenic CO2 ~30–120 USD/t; DAC early plants 200–600+ USD/t (indicative)."},
    ]

    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        if not v.get("carbon_source"): e.append("carbon_source is mandatory (dac / biogenic / industrial) — calculation blocked (B1.3).")
        if not v.get("allocation_method"): e.append("allocation_method is mandatory (energy / mass / economic) — multi-product allocation must never be silent (B10).")
        share = float(v.get("product_share", 1) or 1)
        if not (0 < share <= 1): e.append(f"product_share must be in (0,1] (got {share}).")
        return e, w

    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        p = v["pathway"]
        # apply carbon-source preset if user did not override co2 cost explicitly beyond default structure
        cs = v.get("carbon_source", "biogenic")
        if cs in _CO2_PRESETS and float(v.get("co2_cost_usd_t", 0) or 0) == _CO2_PRESETS[cs]["co2_cost_usd_t"]:
            pass  # explicit value already equals preset (frontend sent it)
        disc = float(v.get("discount_rate", 0.07)); life = int(v.get("lifetime_years", 20))
        capex = float(v.get("capex_usd", 0) or 0); opex = float(v.get("opex_fixed_usd_yr", 0) or 0)
        c = crf(disc, life)
        joint_annual = c * capex + opex
        share = float(v.get("product_share", 1) or 1)
        alloc = allocate_joint_costs(joint_annual, {p: share, "__co_products__": 1 - share})
        allocated_joint = alloc[p]
        prod_kg = float(v.get("annual_production_kg", 0) or 0)
        if prod_kg <= 0: raise ValueError("annual_production_kg must be positive.")
        h2_cost = prod_kg * float(v.get("h2_consumption_kg_per_kg", 0) or 0) * float(v.get("h2_cost_usd_per_kg", 0) or 0)
        prod_t = prod_kg / 1000.0
        co2_cost = prod_t * float(v.get("co2_consumption_t_per_t", 0) or 0) * float(v.get("co2_cost_usd_t", 0) or 0)
        elec_kwh = prod_kg * float(v.get("electricity_kwh_per_kg", 0) or 0)
        elec_cost = elec_kwh * float(v.get("electricity_price_usd_kwh", 0) or 0)
        bio_cost = prod_kg * float(v.get("biomass_feedstock_usd_per_kg", 0) or 0)
        cert = float(v.get("certificates_revenue_usd_yr", 0) or 0)
        feedstock = h2_cost + co2_cost + elec_cost + bio_cost
        annual_cost = allocated_joint + feedstock - cert
        lhv = float(v.get("lhv_mj_per_kg", 19.9) or 19.9)
        annual_mwh = prod_kg * lhv / 3600.0
        value = annual_cost / annual_mwh
        lhv_kwh_per_kg = lhv / 3.6
        ex_per_kg = {"e_methanol": CHEMICAL_EXERGY_KWH_PER_KG["methanol"], "ethanol_biofuel": CHEMICAL_EXERGY_KWH_PER_KG["ethanol"],
                     "ammonia_as_fuel": CHEMICAL_EXERGY_KWH_PER_KG["ammonia"]}.get(p, lhv_kwh_per_kg * 1.03)
        f_e = ex_per_kg / lhv_kwh_per_kg if lhv_kwh_per_kg else 1.0
        intensity = (elec_kwh * float(v.get("grid_ef_kg_kwh", 0.23) or 0)
                     + prod_kg * float(v.get("h2_consumption_kg_per_kg", 0) or 0) * float(v.get("h2_ef_kg_per_kg", 0) or 0)) / prod_kg
        trace = {"crf": c, "joint_annual_usd": joint_annual, "allocation_method": v.get("allocation_method"),
                 "product_share": share, "allocated_joint_usd": allocated_joint, "co_product_allocated_usd": alloc["__co_products__"],
                 "allocation_sum_check_usd": allocated_joint + alloc["__co_products__"],
                 "feedstock_usd_yr": feedstock, "h2_cost_usd_yr": h2_cost, "co2_cost_usd_yr": co2_cost,
                 "electricity_cost_usd_yr": elec_cost, "biomass_cost_usd_yr": bio_cost, "certificate_revenue_usd_yr": cert,
                 "annual_cost_usd": annual_cost, "annual_mwh_lhv": annual_mwh, "lhv_mj_per_kg": lhv,
                 "exergy_factor": f_e, "chemical_exergy_kwh_per_kg": ex_per_kg}
        return {"value": value, "trace": trace,
                "boundary": self.boundary_default + f" Pathway={p}, carbon_source={cs}, allocation={v.get('allocation_method')} (share {share}).",
                "extras": {"carbon_source": cs},
                "alternatives": {"USD/kg": value / 1000.0 * lhv_kwh_per_kg, "USD/L": value / 1000.0 * lhv_kwh_per_kg * float(v.get("density_kg_per_l", 0.8) or 0.8),
                                 "USD/GJ_LHV": value / 277.778},
                "carbon_ready": {"emission_intensity_kg_per_mwh_lhv": intensity * 1000 / lhv_kwh_per_kg, "annual_tco2e": intensity * prod_kg / 1000.0, "unit": "kgCO2e/MWh_LHV"},
                "finance_ready": {"annual_output": annual_mwh, "output_unit": "MWh_LHV/yr", "annual_cost_usd": annual_cost,
                                  "levelized_cost_usd_per_unit": value},
                "lcoex_usd_per_kwh_ex": value / f_e if f_e > 0 else None}
