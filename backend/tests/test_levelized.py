"""Addendum B tests: specialized levelized-cost metrics (B8).

Reference anchors (all verified 2026-12-30, see docs/STANDARDS.md Addendum B):
- IEA SHC Task 54 German SFH reference: solar LCOH 13.9 EURct/kWh, conventional 11.9
- IEA Global Hydrogen Review 2024: green H2 today ~3.5-6.0 USD/kg; grey ~1.5-2.5 USD/kg;
  electrolyser installed ~2000 (ALK) / ~2450 (PEM) USD/kW non-China
- SWRO utility-scale LCOW ~0.4-1.0 USD/m3 (Ashkelon 0.53, Tampa 0.66, Carlsbad 1.61)
- IRENA/AEA 2022 ammonia: grey 110-340, blue 170-465, green ~720 USD/t best sites
- Kocher et al., EES 2026 Table 1: NG LCOEx 1.37 cents/kWh_ex (19.73 c/kg, 14.36 kWh_ex/kg)
- Szargut et al. 1988 chemical exergy Model II
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app.modules.levelized import METRICS, get_metric, list_metrics
from app.modules.levelized.formulas.lcoh_h2 import stack_replacement_annual
from app.modules.levelized.formulas.lcoex import lcoex_from_energy_cost, CHEMICAL_EXERGY_KWH_PER_KG
from app import engine as eng

def approx(x, rel=0.02): return pytest.approx(x, rel=rel, abs=1e-9)

# --- registry -----------------------------------------------------------------
def test_six_metrics_registered():
    assert set(METRICS) == {"lcoh_heat", "lcoh_h2", "lcof", "lcow", "lcoa", "lcoex"}
    for m in list_metrics():
        assert m["output_unit"].startswith("USD/")
        assert len(m["fields"]) >= 10 and m["formulas"] and m["standards"]

def test_unknown_metric_error():
    with pytest.raises(KeyError):
        get_metric("lcoh_nonsense")

# --- LCOH-Heat ------------------------------------------------------------------
def test_task54_solar_golden():
    # IEA SHC Task 54 reference SDHW (Germany SFH): I0=3850, O&M=117 EUR/a, E=2,226 kWh/a, T=20, r=0
    # Published LCOHs = 13.9 EURct/kWh. EEFA currency USD; numerals identical by construction.
    r = get_metric("lcoh_heat").run({"technology": "solar_thermal_flatplate", "temperature_grade": "low_le150",
        "heat_source_type": "solar_free", "method": "task54", "capex_usd": 3850, "subsidy_usd": 0,
        "opex_fixed_usd_yr": 117, "annual_heat_kwh_th": 2226, "tax_rate": 0, "discount_rate": 0,
        "lifetime_years": 20, "supply_temp_c": 60})
    assert r["value"] == approx(0.139)

def test_task54_conventional_golden():
    # Task 54 conventional reference: I0=6500, O&M=1280, final energy 13,400 kWh/a -> published 11.9 ct/kWh
    r = get_metric("lcoh_heat").run({"technology": "gas_boiler_condensing", "temperature_grade": "low_le150",
        "heat_source_type": "priced_fuel", "method": "task54", "capex_usd": 6500, "opex_fixed_usd_yr": 1280,
        "annual_heat_kwh_th": 13400, "tax_rate": 0, "discount_rate": 0, "lifetime_years": 20, "supply_temp_c": 70})
    assert r["value"] == approx(0.119)

def test_lcoh_boiler_crf_handcalc():
    # Q=2,000,000 kWh; eff=0.98*0.95=0.931; input=2,148,227 kWh*0.055=118,152; CRF*capex=0.094394*80000=7,551
    r = get_metric("lcoh_heat").run({"technology": "gas_boiler_condensing", "temperature_grade": "low_le150",
        "heat_source_type": "priced_fuel", "capacity_th_kw": 1000, "full_load_hours": 2000,
        "efficiency_or_cop": 0.98, "part_load_degradation_pct": 5, "fuel_price_usd_kwh": 0.055,
        "capex_usd": 80000, "opex_fixed_usd_yr": 0, "discount_rate": 0.07, "lifetime_years": 20, "supply_temp_c": 70})
    crf = 0.07 * 1.07 ** 20 / (1.07 ** 20 - 1)
    expected = (crf * 80000 + (2000000 / 0.931) * 0.055) / 2000000
    assert r["value"] == approx(expected, rel=0.005)
    assert r["carbon_ready"]["emission_intensity_kg_per_kwh_th"] > 0.2  # ~0.217 kg/kWh_th gas boiler

def test_lcoh_heat_pump_cop_case():
    r = get_metric("lcoh_heat").run({"technology": "heat_pump_ground", "temperature_grade": "low_le150",
        "heat_source_type": "ground_free", "capacity_th_kw": 1000, "full_load_hours": 2000,
        "efficiency_or_cop": 4.2, "part_load_degradation_pct": 5, "fuel_price_usd_kwh": 0.15,
        "capex_usd": 300000, "opex_fixed_usd_yr": 0, "discount_rate": 0.07, "lifetime_years": 20, "supply_temp_c": 45})
    crf = 0.07 * 1.07 ** 20 / (1.07 ** 20 - 1)
    q = 2000000; eff = 4.2 * 0.95
    expected = (crf * 300000 + q / eff * 0.15) / q
    assert r["value"] == approx(expected, rel=0.005)

def test_lcoh_heat_mandatory_inputs_and_grade_warning():
    with pytest.raises(ValueError, match="temperature_grade is mandatory"):
        get_metric("lcoh_heat").run({"technology": "gas_boiler_condensing"})
    r = get_metric("lcoh_heat").run({"technology": "gas_boiler_condensing", "temperature_grade": "low_le150",
        "heat_source_type": "priced_fuel", "capacity_th_kw": 100, "full_load_hours": 1000,
        "efficiency_or_cop": 0.9, "capex_usd": 10000, "supply_temp_c": 250})
    assert any("exceeds the low-grade boundary" in w for w in r["warnings"])

# --- LCOH-H2 --------------------------------------------------------------------
ALK = {"pathway": "alkaline", "electricity_source": "dedicated_renewable", "capacity_kw": 10000,
       "capex_usd_kw": 2000, "full_load_hours": 5000, "efficiency_lhv": 0.68,
       "electricity_price_usd_kwh": 0.04, "discount_rate": 0.07, "lifetime_years": 20, "opex_fixed_usd_yr": 400000}

def test_lcoh_h2_alkaline_iea_range():
    r = get_metric("lcoh_h2").run(ALK)
    assert 3.5 <= r["value"] <= 6.0  # IEA GHR2024-era green today range (source-stated tolerance)
    assert r["unit"] == "USD/kg_H2"
    assert r["alternatives"]["USD/MWh_LHV"] == approx(r["value"] * 1000 / 33.333, rel=0.001)

def test_lcoh_h2_smr_grey_iea_range():
    r = get_metric("lcoh_h2").run({"pathway": "smr_grey", "electricity_source": "grid",
        "capacity_kg_hr": 1000, "full_load_hours": 8000, "efficiency_lhv": 0.76,
        "balance_of_plant_usd": 25000000, "capex_usd": 0, "fuel_price_usd_kwh_lhv": 0.03,
        "discount_rate": 0.07, "lifetime_years": 25, "opex_fixed_usd_yr": 800000})
    assert 1.5 <= r["value"] <= 2.5  # IEA GHR grey range
    assert r["carbon_ready"]["emission_intensity_kg_per_kg_h2"] > 8  # ~9.5 kg/kg grey

def test_stack_replacement_annualization():
    ann, tr = stack_replacement_annual(20_000_000, 0.15, 8, 20, 0.07)
    pv = 3_000_000 * (1.07 ** -8 + 1.07 ** -16)
    crf = 0.07 * 1.07 ** 20 / (1.07 ** 20 - 1)
    assert ann == approx(pv * crf, rel=0.001)
    assert tr["replacement_years"] == [8, 16]
    r = get_metric("lcoh_h2").run(ALK)
    assert r["trace"]["stack"]["annualized_usd_yr"] > 0

def test_lcoh_h2_grid_vs_renewable_carbon():
    g = get_metric("lcoh_h2").run({**ALK, "electricity_source": "grid", "grid_ef_kg_kwh": 0.23})
    ren = get_metric("lcoh_h2").run(ALK)
    assert g["carbon_ready"]["emission_intensity_kg_per_kg_h2"] > 10 * max(ren["carbon_ready"]["emission_intensity_kg_per_kg_h2"], 0.01)

def test_lcoh_h2_stack_mandatory_for_electrolysis():
    with pytest.raises(ValueError, match="stack_replacement_pct"):
        get_metric("lcoh_h2").run({**ALK, "stack_replacement_pct": 0})

# --- LCOF -----------------------------------------------------------------------
def test_lcof_emethanol_handcalc():
    r = get_metric("lcof").run({"pathway": "e_methanol", "carbon_source": "biogenic",
        "allocation_method": "energy", "annual_production_kg": 1e8, "capex_usd": 80000000,
        "opex_fixed_usd_yr": 0, "discount_rate": 0.07, "lifetime_years": 20,
        "h2_cost_usd_per_kg": 3.5, "h2_consumption_kg_per_kg": 0.19, "co2_consumption_t_per_t": 1.375,
        "co2_cost_usd_t": 60, "electricity_kwh_per_kg": 0.8, "electricity_price_usd_kwh": 0.05,
        "lhv_mj_per_kg": 19.9, "product_share": 1.0})
    crf = 0.07 * 1.07 ** 20 / (1.07 ** 20 - 1)
    joint = crf * 80000000
    feed = 1e8 * (0.19 * 3.5 + 1.375 / 1000 * 60 + 0.8 * 0.05)
    mwh = 1e8 * 19.9 / 3600
    assert r["value"] == approx((joint + feed) / mwh, rel=0.005)
    assert r["alternatives"]["USD/kg"] == approx(r["value"] / 1000 * (19.9 / 3.6), rel=0.001)

def test_lcof_allocation_consistency():
    base = {"pathway": "e_diesel", "carbon_source": "dac", "annual_production_kg": 5e7,
            "capex_usd": 60000000, "opex_fixed_usd_yr": 1000000, "discount_rate": 0.07,
            "lifetime_years": 20, "h2_cost_usd_per_kg": 4.0, "product_share": 0.8}
    for method in ("energy", "mass", "economic"):
        r = get_metric("lcof").run({**base, "allocation_method": method})
        tr = r["trace"]
        assert tr["allocation_method"] == method
        # allocated main + co-products = joint total within 0.1%
        assert tr["allocation_sum_check_usd"] == approx(tr["joint_annual_usd"], rel=0.001)

def test_lcof_mandatory_carbon_and_allocation():
    with pytest.raises(ValueError, match="carbon_source is mandatory"):
        get_metric("lcof").run({"pathway": "e_methanol", "allocation_method": "energy"})
    with pytest.raises(ValueError, match="allocation_method is mandatory"):
        get_metric("lcof").run({"pathway": "e_methanol", "carbon_source": "dac"})

# --- LCOW -----------------------------------------------------------------------
def test_lcow_swro_reference_case():
    r = get_metric("lcow").run({"source_type": "seawater_swro", "capacity_m3_day": 100000,
        "capacity_factor": 0.92, "capex_intensity_usd_per_m3day": 1400, "energy_intensity_kwh_m3": 3.0,
        "electricity_price_usd_kwh": 0.07, "discount_rate": 0.07, "lifetime_years": 25, "opex_fixed_usd_yr": 0})
    assert 0.4 <= r["value"] <= 1.0  # published utility-scale SWRO range
    crf = 0.07 * 1.07 ** 25 / (1.07 ** 25 - 1)
    product = 100000 * 365 * 0.92
    expected = (crf * 1400 * 100000 + product * (3.0 * 0.07 + 0.06 + 0.05 + 0.02 + 0.0)) / product
    assert r["value"] == approx(expected, rel=0.005)
    assert r["trace"]["product_m3_yr"] < r["trace"]["feed_m3_yr"]  # denominator = product, feed audited

def test_lcow_mandatory_source():
    with pytest.raises(ValueError, match="source_type is mandatory"):
        get_metric("lcow").run({"capacity_m3_day": 1000})

def test_lcow_well_pumping_formula():
    r = get_metric("lcow").run({"source_type": "well_groundwater", "capacity_m3_day": 5000,
        "pumping_head_m": 80, "pump_efficiency": 0.65, "discount_rate": 0.07, "lifetime_years": 20})
    assert r["trace"]["electricity_intensity_kwh_m3"] == approx(1000 * 9.81 * 80 / (3.6e6 * 0.65), rel=0.001)
    assert r["trace"]["ei_source"] == "pumping_formula_rho_g_H_over_eta"

def test_lcow_msf_thermal_and_npc_method():
    msf = get_metric("lcow").run({"source_type": "seawater_msf", "capacity_m3_day": 50000,
        "discount_rate": 0.07, "lifetime_years": 25})
    assert msf["trace"]["thermal_intensity_kwh_m3"] > 30  # thermal-dominated
    assert msf["value"] > 0
    npc = get_metric("lcow").run({"source_type": "seawater_swro", "capacity_m3_day": 100000, "method": "npc",
        "discount_rate": 0.07, "lifetime_years": 25, "opex_fixed_usd_yr": 0})
    assert npc["trace"]["C_NPC_usd"] > 0 and npc["value"] > 0

def test_lcow_wastewater_biogas_credit_sign():
    no_credit = get_metric("lcow").run({"source_type": "wastewater_secondary", "capacity_m3_day": 50000,
        "biogas_credit_usd_m3": 0, "discount_rate": 0.07, "lifetime_years": 25, "opex_fixed_usd_yr": 0})
    credit = get_metric("lcow").run({"source_type": "wastewater_secondary", "capacity_m3_day": 50000,
        "biogas_credit_usd_m3": 0.05, "discount_rate": 0.07, "lifetime_years": 25, "opex_fixed_usd_yr": 0})
    assert credit["value"] < no_credit["value"]

# --- LCOA -----------------------------------------------------------------------
def test_lcoa_grey_ira_range():
    r = get_metric("lcoa").run({"pathway": "grey_smr", "h2_source": "on_site", "capacity_t_per_day": 2200,
        "operating_hours_yr": 8000, "ng_consumption_gj_per_t": 28, "ng_price_usd_gj": 5,
        "discount_rate": 0.07, "lifetime_years": 25})
    assert 110 <= r["value"] <= 340  # IRENA/AEA grey range
    assert r["unit"] == "USD/t_NH3"

def test_lcoa_blue_ccs_adds_cost_and_cuts_carbon():
    common = {"h2_source": "on_site", "capacity_t_per_day": 2200, "operating_hours_yr": 8000,
              "discount_rate": 0.07, "lifetime_years": 25}
    grey = get_metric("lcoa").run({**common, "pathway": "grey_smr"})
    blue = get_metric("lcoa").run({**common, "pathway": "blue_smr"})
    assert blue["value"] > grey["value"]
    assert blue["carbon_ready"]["emission_intensity_kg_per_t_nh3"] < grey["carbon_ready"]["emission_intensity_kg_per_t_nh3"]

def test_lcoa_onsite_vs_purchased_h2():
    common = {"pathway": "green_alkaline", "capacity_t_per_day": 2200, "operating_hours_yr": 8000,
              "discount_rate": 0.07, "lifetime_years": 25, "electricity_price_usd_kwh": 0.04}
    purchased = get_metric("lcoa").run({**common, "h2_source": "purchased", "h2_price_usd_kg": 3.5})
    onsite = get_metric("lcoa").run({**common, "h2_source": "on_site", "electrolyzer_capacity_kw": 260000})
    assert 500 <= purchased["value"] <= 1100  # IRENA green today band (best sites ~720)
    assert onsite["value"] < purchased["value"]  # cheap dedicated power: on-site coupling wins
    assert onsite["trace"]["h2_unit_cost_usd_per_kg"] < 3.5

# --- LCOEx ----------------------------------------------------------------------
def test_lcoex_electricity_identity():
    r = get_metric("lcoex").run({"output_type": "electricity_work", "lcoex_in_usd_per_kwh_ex": 0.055,
        "eta_ex": 1.0, "capex_usd": 0, "opex_fixed_usd_yr": 0, "annual_energy_output_kwh": 1000000})
    assert r["value"] == approx(0.055, rel=0.001)  # B8.4: equals LCOE within 0.1%

def test_lcoex_heat_carnot_multiple_temperatures():
    for t_c in (50, 150, 400):
        r = get_metric("lcoex").run({"output_type": "heat", "supply_temp_c": t_c,
            "input_cost_usd_per_kwh_energy": 0.06, "eta_ex": 1.0, "capex_usd": 0, "opex_fixed_usd_yr": 0,
            "annual_energy_output_kwh": 1000000})
        f_e = 1 - 298.15 / (t_c + 273.15)
        assert r["exergy_factor"] == approx(f_e, rel=0.001)
        assert r["value"] == approx(0.06 / f_e, rel=0.001)  # LCOH / f_e (Kocher), B2.6

def test_lcoex_kocher_ng_table_identity():
    # Kocher Table 1: NG 19.73 c/kg, 14.36 kWh_ex/kg -> 1.37 c/kWh_ex
    price_per_kwh_lhv = 0.1973 / (50.0 / 3.6)  # USD/kWh_LHV
    f_e = CHEMICAL_EXERGY_KWH_PER_KG["natural_gas_ch4"] / (50.0 / 3.6)
    assert lcoex_from_energy_cost(price_per_kwh_lhv, f_e) == approx(0.0137, rel=0.02)

def test_szargut_chemical_exergy_values():
    assert CHEMICAL_EXERGY_KWH_PER_KG["hydrogen"] == approx(32.53, rel=0.005)
    assert CHEMICAL_EXERGY_KWH_PER_KG["ammonia"] == approx(5.511, rel=0.005)
    assert CHEMICAL_EXERGY_KWH_PER_KG["natural_gas_ch4"] == approx(14.40, rel=0.01)

def test_lcoex_chaining_handcalc():
    r = get_metric("lcoex").run({"output_type": "electricity_work", "lcoex_in_usd_per_kwh_ex": 0.06,
        "eta_ex": 0.8, "capex_usd": 1000000, "opex_fixed_usd_yr": 50000, "discount_rate": 0.07,
        "lifetime_years": 20, "annual_energy_output_kwh": 1000000})
    crf = 0.07 * 1.07 ** 20 / (1.07 ** 20 - 1)
    pv_opex = sum(50000 / 1.07 ** t for t in range(1, 21))
    expected = 0.06 / 0.8 + crf * (1000000 + pv_opex) / 1000000
    assert r["value"] == approx(expected, rel=0.005)
    assert r["trace"]["t0_k"] == 298.15 and r["trace"]["p0_bar"] == 1.01325  # always displayed (B10)

def test_lcoex_reference_sensitivity():
    base = {"output_type": "heat", "supply_temp_c": 150, "input_cost_usd_per_kwh_energy": 0.06,
            "eta_ex": 1.0, "capex_usd": 0, "opex_fixed_usd_yr": 0, "annual_energy_output_kwh": 1000000}
    lo = get_metric("lcoex").run({**base, "t0_k": 273.15})
    hi = get_metric("lcoex").run({**base, "t0_k": 303.15})
    assert hi["value"] > lo["value"]  # higher T0 -> smaller Carnot factor -> costlier exergy

# --- integration (API / finance / carbon / reports) -----------------------------
@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    cl = TestClient(app)
    tok = cl.post("/api/v1/auth/login", json={"username": "analyst", "password": "analyst123"}).json()["access_token"]
    cl.headers["Authorization"] = f"Bearer {tok}"
    return cl

def test_api_emits_levelized_events(client):
    r = client.post("/api/v1/levelized/lcoh_h2/calculate", json={"values": ALK})
    assert r.status_code == 200
    out = client.get("/api/outbox?limit=20").json()["outbox"]
    types = [e["event_type"] for e in out]
    assert "levelized.completed" in types and "lcoh_h2.completed" in types

def test_api_save_and_chain_and_finance(client):
    vals = {"technology": "gas_boiler_condensing", "temperature_grade": "low_le150",
            "heat_source_type": "priced_fuel", "capacity_th_kw": 1000, "full_load_hours": 2000,
            "efficiency_or_cop": 0.98, "fuel_price_usd_kwh": 0.055, "capex_usd": 80000,
            "discount_rate": 0.07, "lifetime_years": 20, "supply_temp_c": 70}
    r = client.post("/api/v1/levelized/save-as-scenario", json={"name": "T-Heat", "metric_id": "lcoh_heat",
        "values": vals, "base_inputs": {"technology": "solar_pv", "capacity_kw": 1000},
        "product_price_usd_per_unit": 0.11})
    assert r.status_code == 201
    sid = r.json()["scenario_id"]
    got = client.get(f"/api/v1/levelized/{sid}")
    assert got.status_code == 200 and got.json()["result"]["value"] > 0
    # chain LCOEx from the saved heat scenario
    ch = client.post("/api/v1/levelized/lcoex/from-upstream", json={"scenario_id": sid,
        "values": {"eta_ex": 1.0, "capex_usd": 0, "opex_fixed_usd_yr": 0, "annual_energy_output_kwh": 2000000}})
    assert ch.status_code == 200
    stored = got.json()["result"]
    assert ch.json()["value"] == approx(stored["value"] / stored["exergy_factor"], rel=0.01)
    # finance: margin line injected -> NPV higher than same project without it
    base_inputs = got.json()["base_inputs"]
    assert "levelized:lcoh_heat" in base_inputs["carrier_savings"]
    cf_with = eng.build_cashflow(base_inputs)
    cf_without = eng.build_cashflow({k: v for k, v in base_inputs.items() if k != "carrier_savings"})
    assert cf_with["indicators"]["npv_usd"] > cf_without["indicators"]["npv_usd"]

def test_report_levelized_section(client, tmp_path):
    from app.routers.reports import generate_report
    project = {"name": "LV Test", "inputs": {"technology": "solar_pv", "capacity_kw": 1000,
        "levelized_items": [{"metric_id": "lcoh_heat", "values": {"technology": "gas_boiler_condensing",
            "temperature_grade": "low_le150", "heat_source_type": "priced_fuel", "capacity_th_kw": 1000,
            "full_load_hours": 2000, "efficiency_or_cop": 0.98, "fuel_price_usd_kwh": 0.055,
            "capex_usd": 80000, "discount_rate": 0.07, "lifetime_years": 20, "supply_temp_c": 70}}]}}
    path = generate_report(project, "html")
    html = path.read_text(encoding="utf-8")
    assert "Levelized Costs" in html and "USD/kWh_th" in html
    path_x = generate_report(project, "xlsx")
    from openpyxl import load_workbook
    wb = load_workbook(path_x)
    assert "LevelizedCosts" in wb.sheetnames
