"""LCOH — Levelized Cost of Hydrogen (B1.2/B2.2, IEA methodology).

Reference anchors (IEA Global Hydrogen Review 2024): renewable (green) H2 cost
today exceeds unabated fossil by USD 1.5–8/kg; 2030 NZE range USD 2–9/kg;
installed electrolyser ~2000 USD/kW alkaline / ~2450 USD/kW PEM (non-China,
2023 data); electrolysis LHV efficiency 66% (2023), SMR 76%, SMR+CCUS 69%.
Stack replacement is a mandatory recurring CAPEX for electrolysis (B1.2).
"""
from __future__ import annotations
from typing import Any
from ..base import LevelizedMetricBase, F, FIN
from ..formulas.lcoh_h2 import stack_replacement_annual, crf_lcoh_h2
from ..formulas.lcoex import CHEMICAL_EXERGY_KWH_PER_KG

ELECTROLYSIS = {"pem", "alkaline", "soec", "aem"}
PATHS = ["pem", "alkaline", "soec", "aem", "smr_grey", "smr_blue", "atr_grey", "atr_blue",
         "coal_gasification", "biomass_gasification", "biogas_reforming", "byproduct_hydrogen"]
_PRESETS = {
    "pem": {"efficiency_lhv": 0.66, "capex_usd_kw": 2450, "capacity_kw": 10000, "full_load_hours": 5000},
    "alkaline": {"efficiency_lhv": 0.68, "capex_usd_kw": 2000, "capacity_kw": 10000, "full_load_hours": 5000},
    "soec": {"efficiency_lhv": 0.80, "capex_usd_kw": 3000, "capacity_kw": 10000, "full_load_hours": 6000},
    "aem": {"efficiency_lhv": 0.65, "capex_usd_kw": 2200, "capacity_kw": 10000, "full_load_hours": 5000},
    "smr_grey": {"efficiency_lhv": 0.76, "capacity_kg_hr": 10000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 9.5},
    "smr_blue": {"efficiency_lhv": 0.69, "capacity_kg_hr": 10000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 1.5, "capture_rate_pct": 90},
    "atr_grey": {"efficiency_lhv": 0.80, "capacity_kg_hr": 10000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 8.5},
    "atr_blue": {"efficiency_lhv": 0.75, "capacity_kg_hr": 10000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 1.0, "capture_rate_pct": 93},
    "coal_gasification": {"efficiency_lhv": 0.60, "capacity_kg_hr": 10000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 19.0},
    "biomass_gasification": {"efficiency_lhv": 0.55, "capacity_kg_hr": 1000, "full_load_hours": 7000, "emission_intensity_kg_per_kg": 0.8},
    "biogas_reforming": {"efficiency_lhv": 0.70, "capacity_kg_hr": 1000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 1.0},
    "byproduct_hydrogen": {"efficiency_lhv": 0.90, "capacity_kg_hr": 1000, "full_load_hours": 8000, "emission_intensity_kg_per_kg": 0.5},
}

class LCOHHydrogen(LevelizedMetricBase):
    metric_id = "lcoh_h2"; display_name = "LCOH — Levelized Cost of Hydrogen"; icon = "H₂"
    output_unit = "USD/kg_H2"; selector_key = "pathway"
    description = "Levelized cost of hydrogen by pathway: PEM/alkaline/SOEC/AEM electrolysis, SMR/ATR (grey & blue/CCS), coal & biomass gasification, biogas reforming, by-product hydrogen. Grid vs dedicated-renewable electricity is selectable; stack replacement is modelled as recurring CAPEX."
    boundary_default = "Plant-gate hydrogen incl. feedstock/electricity, water treatment and stack replacement; compression/storage/transport only if compression_storage_usd_per_kg > 0."
    standards = ["IEA Global Hydrogen Review 2024 (cost ranges & assumptions annex)", "DOE H2A Production Cash Flow Analysis (methodology)", "ISO 19880-1 (fuelling boundary)", "ISO/TS 19883 (H2 quality)"]
    formula_notes = [
        "Discounted: LCOH = Σ(I+M+O−R)/(1+r)^i / ΣE/(1+r)^i",
        "CRF form: [CRF·CAPEX + OPEX + Electricity + Feedstock + Water + StackAnnualized − Byproducts] / annual kg",
        "Stack: PV of replacements (pct×CAPEX every interval yrs) × CRF",
        "Electrolysis output: kg/yr = kW × FLH × η_LHV / 33.333",
    ]
    presets = _PRESETS
    fields = [
        F("pathway", "Production pathway", "select", "baseline", "alkaline", "Technology presets (efficiency, capex/kW, utilisation) update on selection.", "B1.2 pathways; IEA GHR 2024 annex", options=PATHS),
        F("electricity_source", "Electricity supply", "select", "regulatory", "dedicated_renewable", "Grid vs dedicated renewable (off-grid) — drives price/EF applicability.", "B1.2 mandatory select", options=["grid", "dedicated_renewable"]),
        F("capacity_kw", "Electrolyzer rated power", "kW", "baseline", 10000, "Electrolysis pathways only.", "IEA GHR 2024 capex basis", 0),
        F("capacity_kg_hr", "Plant capacity (fossil/biomass pathways)", "kg/h", "baseline", 10000, "Denominator driver for reforming/gasification pathways.", "Design", 0,
          alt_units=[{"unit": "t/day", "label": "tonne/day (×24÷1000)", "factor_to_canonical": 41.667}]),
        F("full_load_hours", "Utilization (full-load hours)", "h/yr", "technical", 5000, "Annual output denominator scales with FLH — the dominant green-H2 sensitivity.", "Design", 0, 8760, 100),
        F("efficiency_lhv", "Efficiency (LHV basis)", "fraction", "technical", 0.68, "IEA GHR2024: electrolysis 66% (2023), SMR 76%, SMR+CCUS 69%, coal 60%.", "IEA GHR 2024 assumptions annex", 0.3, 1, 0.01),
        F("capex_usd_kw", "Electrolyzer CAPEX intensity", "USD/kW", "financial", 2000, "IEA GHR2024 installed: ALK ~2000, PEM ~2450 USD/kW (non-China); China 750–1300.", "IEA GHR 2024", 100, 8000, 50),
        F("balance_of_plant_usd", "Additional CAPEX (BoP, compression, CCS unit…)", "USD", "financial", 0, "For fossil pathways put total plant CAPEX here.", "User estimate", 0),
        F("stack_replacement_pct", "Stack replacement cost (fraction of electrolyzer CAPEX)", "fraction", "financial", 0.15, "Mandatory recurring CAPEX for electrolysis. Stack ≈15–20% of system CAPEX (IEA).", "IEA GHR 2024 component split", 0, 0.6, 0.01),
        F("stack_interval_years", "Stack replacement interval", "years", "financial", 8, "Typically 7–10 years (B2.2).", "Manufacturer", 3, 20, 1),
        F("electricity_price_usd_kwh", "Electricity price", "USD/kWh", "regulatory", 0.04, "Dedicated renewables PPA or grid tariff incl. charges.", "Contract/tariff", 0),
        F("grid_ef_kg_kwh", "Grid emission factor (if grid-powered)", "kgCO2e/kWh", "technical", 0.23, "Ignored for dedicated_renewable (lifecycle field below applies).", "IEA/EEA grid EF", 0),
        F("fuel_price_usd_kwh_lhv", "Fuel price (natural gas/biomass, LHV)", "USD/kWh_LHV", "regulatory", 0.014, "≈50 USD/MWh_LHV NG ≈ 0.014 USD/kWh_LHV. Fossil pathways only.", "Fuel contract", 0),
        F("aux_electricity_kwh_per_kg", "Auxiliary electricity consumption", "kWh/kg", "technical", 0.0, "ASU/compression auxiliaries for fossil pathways.", "Design", 0),
        F("water_consumption_l_per_kg", "Water consumption (incl. purification losses)", "L/kg H2", "technical", 15, "Stoichiometric 9 L/kg + purification/reject losses (~12–15 L/kg typical).", "DOE H2A practice (indicative)", 0, 40, 1),
        F("water_price_usd_m3", "Water price (treated feed)", "USD/m3", "regulatory", 2.0, "Couples to LCOW (water carrier module).", "Tariff/LCOW scenario", 0),
        F("capture_rate_pct", "CO2 capture rate (blue pathways)", "%", "technical", 0, "Applies to process+combustion CO2 captured (SMR ~55–60% process-only; ATR ~90%+).", "Design", 0, 99, 1),
        F("emission_intensity_kg_per_kg", "Lifecycle emission intensity override", "kgCO2e/kg H2", "technical", 0, "0/empty = computed (electrolysis: kWh×EF; fossil: preset by pathway).", "Certified value (CertifHy/RFNBO)", 0),
        F("oxygen_revenue_usd_per_kg_h2", "Oxygen by-product revenue (optional)", "USD/kg H2", "financial", 0, "Explicitly flagged optional credit (B1.2). 8 kg O2 per kg H2 stoichiometrically.", "Market assessment", 0),
        F("compression_storage_usd_per_kg", "Compression/storage adder (optional boundary)", "USD/kg", "financial", 0, "Set >0 only if delivery boundary includes compression/storage.", "Design", 0),
    ] + FIN
    range_checks = [
        {"field": "efficiency_lhv", "min": 0.55, "max": 0.85, "unit": "", "message": "IEA GHR2024 LHV efficiencies: electrolysis 66%, SMR 76%, SMR+CCUS 69%."},
        {"field": "full_load_hours", "min": 2000, "max": 8500, "unit": "h/yr", "message": "Dedicated renewables hybridised ~3,000–5,000 h; grid-connected up to ~8,000 h."},
        {"field": "capex_usd_kw", "min": 600, "max": 3500, "unit": "USD/kW", "message": "IEA GHR2024 installed: China 750–1,300; non-China ALK ~2,000, PEM ~2,450 USD/kW."},
        {"field": "water_consumption_l_per_kg", "min": 9, "max": 25, "unit": "L/kg", "message": "Stoichiometric minimum 9 L/kg; with deionisation losses ~12–20 L/kg."},
    ]

    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        if not v.get("electricity_source"): e.append("electricity_source is mandatory (grid vs dedicated_renewable) — calculation blocked (B1.2).")
        p = v.get("pathway", "")
        if p in ELECTROLYSIS and float(v.get("stack_replacement_pct", 0.15) or 0) <= 0:
            e.append("stack_replacement_pct must be > 0 for electrolysis (mandatory recurring CAPEX, B1.2).")
        if p in ELECTROLYSIS and float(v.get("electricity_price_usd_kwh", 0) or 0) <= 0:
            e.append("electricity_price_usd_kwh must be > 0 for electrolysis pathways.")
        if p not in ELECTROLYSIS and p != "byproduct_hydrogen" and float(v.get("fuel_price_usd_kwh_lhv", 0) or 0) <= 0 and float(v.get("capacity_kg_hr", 0) or 0) > 0:
            w.append("fuel_price_usd_kwh_lhv is 0 for a fossil pathway — feedstock cost will be zero; set the delivered gas/biomass price.")
        return e, w

    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        p = v["pathway"]; flh = float(v.get("full_load_hours", 0) or 0); eta = float(v.get("efficiency_lhv", 0.66) or 0.66)
        disc = float(v.get("discount_rate", 0.07)); life = int(v.get("lifetime_years", 20))
        opex = float(v.get("opex_fixed_usd_yr", 0) or 0)
        if p in ELECTROLYSIS:
            cap_kw = float(v.get("capacity_kw", 0) or 0)
            capex_el = cap_kw * float(v.get("capex_usd_kw", 0) or 0)
            capex = capex_el + float(v.get("balance_of_plant_usd", 0) or 0)
            annual_kg = cap_kw * flh * eta / 33.333
            elec_kwh = cap_kw * flh
            elec_cost = elec_kwh * float(v.get("electricity_price_usd_kwh", 0) or 0)
            feedstock = 0.0
            stack_annual, stack_trace = stack_replacement_annual(capex_el, float(v.get("stack_replacement_pct", 0.15) or 0),
                                                                 int(v.get("stack_interval_years", 8)), life, disc)
            if v.get("electricity_source") == "grid":
                intensity = elec_kwh / annual_kg * float(v.get("grid_ef_kg_kwh", 0.23) or 0) if annual_kg else 0.0
            else:
                intensity = float(v.get("emission_intensity_kg_per_kg", 0) or 0)
        else:
            cap_kg_hr = float(v.get("capacity_kg_hr", 0) or 0)
            capex = float(v.get("balance_of_plant_usd", 0) or 0) + float(v.get("capex_usd", 0) or 0)
            annual_kg = cap_kg_hr * flh
            input_kwh_per_kg = 33.333 / eta if eta > 0 else 0.0
            feedstock = annual_kg * input_kwh_per_kg * float(v.get("fuel_price_usd_kwh_lhv", 0) or 0)
            elec_kwh = annual_kg * float(v.get("aux_electricity_kwh_per_kg", 0) or 0)
            elec_cost = elec_kwh * float(v.get("electricity_price_usd_kwh", 0) or 0)
            stack_annual, stack_trace = 0.0, {"replacement_years": []}
            intensity = float(v.get("emission_intensity_kg_per_kg", 0) or 0)
            # default fossil intensity from NG stoichiometry if preset absent
            if intensity == 0 and p.startswith(("smr", "atr")):
                intensity = round(input_kwh_per_kg * 0.0036 * 56.1, 2)
        if annual_kg <= 0: raise ValueError("annual hydrogen output must be positive (check capacity and full-load hours).")
        water_cost = annual_kg * float(v.get("water_consumption_l_per_kg", 15) or 0) / 1000.0 * float(v.get("water_price_usd_m3", 0) or 0)
        o2_rev = annual_kg * float(v.get("oxygen_revenue_usd_per_kg_h2", 0) or 0)
        comp_cost = annual_kg * float(v.get("compression_storage_usd_per_kg", 0) or 0)
        value, trace = crf_lcoh_h2(capex, stack_annual, opex, elec_cost, feedstock, water_cost, o2_rev, comp_cost, disc, life, annual_kg)
        trace.update({"pathway": p, "efficiency_lhv": eta, "full_load_hours": flh, "electricity_kwh_yr": elec_kwh,
                      "feedstock_cost_usd_yr": feedstock, "water_cost_usd_yr": water_cost,
                      "oxygen_revenue_usd_yr": o2_rev, "compression_storage_usd_yr": comp_cost,
                      "stack": stack_trace, "capex_total_usd": capex,
                      "exergy_factor": CHEMICAL_EXERGY_KWH_PER_KG["hydrogen"] / 33.333})
        ex_lcox = value / CHEMICAL_EXERGY_KWH_PER_KG["hydrogen"]
        return {"value": value, "trace": trace,
                "boundary": self.boundary_default + f" Pathway={p}, electricity={v.get('electricity_source')}.",
                "extras": {"specific_electricity_kwh_per_kg": round(elec_kwh / annual_kg, 3) if annual_kg else 0,
                           "oxygen_revenue_flagged_optional": float(v.get("oxygen_revenue_usd_per_kg_h2", 0) or 0) > 0},
                "alternatives": {"USD/MWh_LHV": value * 1000 / 33.333, "USD/MWh_HHV": value * 1000 / 39.39},
                "carbon_ready": {"emission_intensity_kg_per_kg_h2": intensity, "annual_tco2e": intensity * annual_kg / 1000.0, "unit": "kgCO2e/kg_H2"},
                "finance_ready": {"annual_output": annual_kg, "output_unit": "kg_H2/yr", "annual_cost_usd": value * annual_kg,
                                  "levelized_cost_usd_per_unit": value},
                "lcoex_usd_per_kwh_ex": ex_lcox}
