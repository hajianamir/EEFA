"""Addendum (A10.11) golden & integration tests for multi-carrier savings.

Expected values are hand-computed from the cited published defaults
(see docs/STANDARDS.md §Addendum and docs/help/carriers/).
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app.modules.carriers import CARRIER_REGISTRY, get_carrier, list_carriers
from app.modules.savings import aggregate_savings
from app import engine as eng

def approx(x, rel=0.02): return pytest.approx(x, rel=rel, abs=1e-9)

# --- registry (A1/A2) -------------------------------------------------------
def test_registry_covers_all_mandatory_carriers():
    ids = set(CARRIER_REGISTRY)
    for cid in ["electricity","gas_natural","air_compressed","hydrogen","heat","cooling",
                "water_seawater","water_wastewater","water_well","water_river",
                "fuel_diesel","fuel_gasoline","fuel_kerosene","fuel_lpg","fuel_hfo","fuel_coal",
                "fuel_petcoke","fuel_biodiesel","fuel_ethanol","fuel_saf"]:
        assert cid in ids
    assert len(ids) >= 20

def test_generic_water_rejected_source_mandatory():
    with pytest.raises(KeyError, match="source type is mandatory"):
        get_carrier("water")

def test_every_carrier_describes_schema():
    for c in list_carriers():
        assert c["carrier_id"] and c["display_name"] and c["unit_canonical"]
        assert len(c["fields"]) >= 8
        for f in c["fields"]:
            assert {"key","label","unit","section","default"} <= set(f)
        assert c["standards"]

# --- golden calculations (±2%, A10) ------------------------------------------
def test_electricity_golden():
    r = get_carrier("electricity").calculate({"baseline_consumption_value":10000,"project_consumption_value":7000,
        "baseline_loss_rate":0.07,"project_loss_rate":0.05,"tariff_year1":80,"capex_measure":500000,
        "lifetime_years":20,"discount_rate":0.07,"escalation_rate":0.02,"emission_factor_t_mwh":0.23})
    # gross 3000; loss_adj = 3000*(0.07-0.05)=60; net 3060; year1=3060*80=244800
    assert r["net_savings"] == approx(3060)
    assert r["year1_savings_usd"] == approx(244800)
    assert r["co2e_avoided_t"] == approx(3060*0.23)
    assert r["simple_payback_years"] == approx(500000/244800)

def test_seawater_golden():
    r = get_carrier("water_seawater").calculate({"baseline_consumption_value":1000000,"project_consumption_value":900000,
        "baseline_recovery_rate":0.42,"project_recovery_rate":0.50,"feed_tds_mg_l":35000,
        "baseline_energy_intensity_kwh_per_unit":4.2,"project_energy_intensity_kwh_per_unit":3.0,
        "baseline_loss_rate":0.15,"project_loss_rate":0.08,"tariff_year1":1.8,"capex_measure":250000})
    # gross 100000; loss_adj=100000*0.07=7000; net 107000; year1=107000*1.8=192600
    assert r["net_savings"] == approx(107000)
    assert r["year1_savings_usd"] == approx(192600)
    # Phase-A D8 fix: energy saved = EI_base*Cons_base - EI_proj*Cons_proj (volume effect included),
    # previously (EI_base-EI_proj)*Cons_proj missed baseline-volume savings.
    assert r["energy_intensity"]["energy_saved_kwh"] == approx(4.2*1000000 - 3.0*900000)
    assert r["extras"]["brine_volume_m3_yr"]["project"] > 0

def test_wastewater_golden():
    r = get_carrier("water_wastewater").calculate({"baseline_consumption_value":800000,"project_consumption_value":700000,
        "baseline_energy_intensity_kwh_per_unit":0.89,"project_energy_intensity_kwh_per_unit":0.55,
        "baseline_biogas_recovery_kwh_m3":0.05,"project_biogas_recovery_kwh_m3":0.15,
        "tariff_year1":1.2,"baseline_loss_rate":0.10,"project_loss_rate":0.05})
    assert r["net_savings"] == approx(100000 + 100000*0.05)
    assert r["extras"]["net_energy_intensity_kwh_m3"]["project"] == approx(0.40)

def test_well_pumping_energy_golden():
    c = get_carrier("water_well")
    # E = 1000*9.81*100/(3.6e6*0.8) = 0.3406 kWh/m3
    assert c.pumping_energy_kwh_per_m3(100, 0.8) == approx(1000*9.81*100/(3.6e6*0.8), rel=0.001)
    r = c.calculate({"baseline_consumption_value":500000,"project_consumption_value":480000,
        "baseline_head_m":80,"baseline_pump_efficiency":0.65,"project_head_m":60,"project_pump_efficiency":0.75,
        "safe_yield_m3_yr":600000,"tariff_year1":1.5})
    assert r["extras"]["pumping_energy_kwh_m3"]["baseline"] == approx(0.3354)   # 1000*9.81*80/(3.6e6*0.65)
    assert r["extras"]["pumping_energy_kwh_m3"]["project"] == approx(0.218)    # 1000*9.81*60/(3.6e6*0.75)
    assert r["warnings"] == []  # within safe yield

def test_well_safe_yield_warning_not_error():
    r = get_carrier("water_well").calculate({"baseline_consumption_value":500000,"project_consumption_value":480000,
        "safe_yield_m3_yr":450000,"tariff_year1":1.5})
    assert any("safe yield" in w for w in r["warnings"])

def test_river_eflow_warning():
    r = get_carrier("water_river").calculate({"baseline_consumption_value":1000000,"project_consumption_value":900000,
        "available_flow_m3_yr":8000000,"environmental_flow_m3_yr":2000000,"seasonal_availability_factor":0.85,"tariff_year1":1.0})
    assert r["warnings"] == []
    r2 = get_carrier("water_river").calculate({"baseline_consumption_value":1000000,"project_consumption_value":7000000,
        "available_flow_m3_yr":8000000,"environmental_flow_m3_yr":2000000,"tariff_year1":1.0})
    assert any("usable flow" in w for w in r2["warnings"])

def test_gas_standard_volume_golden():
    c = get_carrier("gas_natural")
    # V_std = 1000*(400/101.325)*(288.15/293.15)*(1.0)  (20C actual, 15C std)
    expected = 1000*(400/101.325)*(288.15/293.15)
    assert c.standard_volume(1000, 400, 20) == approx(expected, rel=0.001)
    r = c.calculate({"baseline_consumption_value":1000000,"project_consumption_value":760000,
        "meter_pressure_kpa":101.325,"meter_temperature_c":15,"tariff_year1":0.45,
        "baseline_leakage_rate":0.02,"project_leakage_rate":0.008,"heating_value_mj_sm3_lhv":35.4})
    # at std conditions volumes unchanged; gross 240000; loss_adj=240000*0.012=2880; year1=242880*0.45
    assert r["net_savings"] == approx(242880)
    assert r["year1_savings_usd"] == approx(242880*0.45)
    # EF = 56.1 kg/GJ * 0.0354 GJ/Sm3 + leak 0.008*0.70*29.8
    assert r["emission_factor_kg_per_unit"] == approx(56.1*0.0354 + 0.008*0.70*29.8)

def test_compressed_air_golden():
    r = get_carrier("air_compressed").calculate({"baseline_consumption_value":1500000,"project_consumption_value":1450000,
        "baseline_specific_power":6.7,"project_specific_power":5.7,"baseline_leakage_rate":0.25,
        "project_leakage_rate":0.08,"electricity_tariff_usd_kwh":0.12,"capex_measure":120000,"emission_factor_kg_kwh":0.23})
    eb = 1500000/0.75*6.7/60; ep = 1450000/0.92*5.7/60
    assert r["extras"]["compressor_energy_kwh_yr"]["baseline"] == approx(eb)
    assert r["extras"]["compressor_energy_kwh_yr"]["project"] == approx(ep)
    assert r["year1_savings_usd"] == approx((eb-ep)*0.12)
    assert r["co2e_avoided_t"] == approx((eb-ep)*0.23/1000)

def test_diesel_golden_ipcc():
    r = get_carrier("fuel_diesel").calculate({"baseline_consumption_value":500000,"project_consumption_value":425000,
        "tariff_year1":1.1,"baseline_loss_rate":0.01,"project_loss_rate":0.005})
    # EF = 74.1 kg/GJ * 43.0 GJ/t /1000 = 3.1863 kgCO2/kg
    assert r["emission_factor_kg_per_unit"] == approx(74.1*43.0/1000)
    assert r["net_savings"] == approx(75000 + 75000*0.005)

def test_hydrogen_golden():
    c = get_carrier("hydrogen")
    r = c.calculate({"baseline_consumption_value":50000,"project_consumption_value":45000,"tariff_year1":5.0,
        "production_efficiency":0.69,"storage_use_efficiency":0.88,"emission_factor_kg_per_kg":3.0,
        "boiloff_pct_per_day":0.60,"storage_days":5,"baseline_loss_rate":0.03,"project_loss_rate":0.05})
    assert r["extras"]["round_trip_efficiency"] == approx(0.69*0.88)
    assert r["extras"]["boiloff_loss_fraction"] == approx(1-(1-0.006)**5, rel=0.001)

def test_heat_golden():
    r = get_carrier("heat").calculate({"baseline_consumption_value":40000,"project_consumption_value":32000,
        "cop_baseline":0.9,"cop_project":1.1,"tariff_year1":18,"baseline_loss_rate":0.12,"project_loss_rate":0.07,
        "emission_factor_kg_per_gj":62})
    assert r["net_savings"] == approx(8000 + 8000*0.05)
    assert r["energy_intensity"]["baseline_kwh_per_unit"] == approx(277.778/0.9)

def test_out_of_range_warning_not_error():
    r = get_carrier("water_seawater").calculate({"baseline_consumption_value":1000000,"project_consumption_value":900000,
        "project_energy_intensity_kwh_per_unit":0.9,"feed_tds_mg_l":35000,"tariff_year1":1.8})
    assert any("outside published range" in w for w in r["warnings"])
    # invalid efficiency still errors
    with pytest.raises(ValueError):
        get_carrier("water_well").calculate({"baseline_consumption_value":100,"project_consumption_value":90,
            "baseline_pump_efficiency":1.5,"tariff_year1":1.0})

def test_tiered_tariff():
    r = get_carrier("electricity").calculate({"baseline_consumption_value":10000,"project_consumption_value":7000,
        "baseline_loss_rate":0,"project_loss_rate":0,"tariff_year1":80,
        "tiers":[{"up_to":5000,"price":0.10},{"up_to":None,"price":0.20}]})
    # tiers are per unit price in USD/unit: base cost=5000*0.1+5000*0.2=1500; proj=5000*0.1+2000*0.2=900 -> 600?? scale: prices are USD/unit -> 600 USD? 1500-900=600
    assert r["tiered_tariff_used"] is True
    assert r["year1_savings_usd"] == approx(600)

# --- aggregation & integration (A4/A10) --------------------------------------
def _items():
    return [
        {"carrier_id":"electricity","values":{"baseline_consumption_value":10000,"project_consumption_value":7000,"tariff_year1":80,"baseline_loss_rate":0.07,"project_loss_rate":0.05}},
        {"carrier_id":"water_seawater","values":{"baseline_consumption_value":1000000,"project_consumption_value":900000,"tariff_year1":1.8}},
        {"carrier_id":"gas_natural","values":{"baseline_consumption_value":1000000,"project_consumption_value":760000,"tariff_year1":0.45,"meter_pressure_kpa":101.325,"meter_temperature_c":15}},
    ]

def test_aggregate_totals_and_finance_ready():
    agg = aggregate_savings(_items(), carbon_price_usd_t=50)
    assert agg["totals"]["year1_savings_usd"] > 0
    fr = agg["finance_ready_carrier_savings"]
    assert set(fr) == {"electricity","water_seawater","gas_natural"}  # D9: finance keys are carrier ids, never group aliases
    # finance-ready money must reconcile with year-1 savings
    assert sum(v["annual_money_saved"] for v in fr.values()) == approx(agg["totals"]["year1_savings_usd"], rel=0.001)
    assert agg["carbon_coupling"]["carbon_revenue_usd_per_year"] > 0

def test_cashflow_integration_all_carriers():
    agg = aggregate_savings(_items())
    inp = {"technology":"solar_pv","capacity_kw":1000,"capex_usd_kw":900,"carrier_savings":agg["finance_ready_carrier_savings"]}
    cf = eng.build_cashflow(inp)
    # revenue year 1 must include carrier savings (3060*80 + 107000*1.8-ish + gas) on top of energy revenue
    y1 = cf["years"][0]
    assert y1["revenue"] > 1000*0.174*8760/1000*70  # strictly above PV-only energy revenue

def test_carbon_integration():
    agg = aggregate_savings(_items(), carbon_price_usd_t=50)
    extra_t = agg["carbon_coupling"]["additional_tco2e_per_year"]
    assert extra_t > 0
    res = eng.carbon_credits(methodology="VM0042", generation_mwh=extra_t, baseline_ef_t_mwh=1.0,
                             project_ef_t_mwh=0.0, uncertainty_pct=10, buffer_pct=0.10)
    assert res["net_credits_tco2e"] > 0
    assert res["gross_tco2e"] == approx(extra_t)
    assert res["net_credits_tco2e"] == approx(extra_t*0.9*0.9)
