from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app import engine as e

def test_crf_and_lcoe_hand_calc():
    # CRF(10%,20)=0.117460 ; gen=4380 MWh per MW-year
    assert e.crf(0.10, 20) == pytest.approx(0.117460, abs=1e-5)
    v = e.lcoe(capex_kw=1000, fixed_om_kw=10, cf=0.5, life=20, discount_rate=0.10)
    assert v == pytest.approx((117.460 + 10) / 4.38, rel=0.01)

def test_irena_defaults_near_published():
    # IRENA RPGC 2024 published LCOE: solar 43, onshore 34, offshore 79 USD/MWh (2024 USD)
    for key, pub in [("solar_pv",43),("onshore_wind",34),("offshore_wind",79),("csp",92)]:
        got = e.lcoe_for_technology(key, discount_rate=0.07)["lcoe_usd_mwh"]
        assert abs(got-pub)/pub < 0.35, (key, got, pub)

def test_npv_irr_roundtrip():
    cfs = [-1000, 300, 400, 500, 600]
    r = e.irr(cfs); assert r is not None and abs(e.npv(r, cfs)) < 1e-6
    assert e.npv(0.1, cfs) == pytest.approx(-1000 + 300/1.1 + 400/1.21 + 500/1.331 + 600/1.4641, rel=1e-9)
    assert e.payback([-1000, 400, 400, 400]) == pytest.approx(2.5)

def test_cashflow_indicators_and_balance():
    inp = {"technology":"solar_pv","capacity_kw":10000,"electricity_price_usd_mwh":80,
           "discount_rate":0.07,"debt_fraction":0.6,"debt_rate":0.05,"debt_tenor_years":15,"tax_rate":0.25}
    res = e.build_cashflow(inp); ind = res["indicators"]
    assert ind["capex_total_usd"] == pytest.approx(691*10000)
    assert ind["npv_usd"] > 0 and ind["irr"] is not None and ind["min_dscr"] is not None
    assert abs(ind["balance_check_last_year"]) < 2.0  # balance sheet balances

def test_valcoe_identity():
    v = e.valcoe(50, energy_value_x=60, energy_value_system=70, capacity_credit_x=0.1, capacity_credit_system=0.5,
                 capacity_price_kw_yr=50, cf=0.2, flexibility_x=0.2, flexibility_system=0.6, renewable_share=0.3)
    assert v["valcoe_usd_mwh"] == pytest.approx(50 + v["energy_adjustment"] + v["capacity_adjustment"] + v["flexibility_adjustment"])

def test_lcos_decreases_with_cycles():
    a = e.lcos(capex_kwh=300, cycles_per_year=100); b = e.lcos(capex_kwh=300, cycles_per_year=400)
    assert b["lcos_usd_mwh"] < a["lcos_usd_mwh"]

def test_carbon_ccp_and_direct_measurement():
    ok = e.carbon_credits(generation_mwh=100000, baseline_ef_t_mwh=0.5, methodology="VMR0017")
    assert ok["ccp_approved"] and ok["errors"] == [] and ok["net_credits_tco2e"] > 0
    bad = e.carbon_credits(generation_mwh=1000, baseline_ef_t_mwh=0.5, methodology="VM9999", removal_type="nature-based", direct_measurement=False)
    assert bad["errors"]  # CCP + direct measurement enforced

def test_cbdc_settlement_atomic():
    s = e.cbdc_settlement(1000, 50, 100000)
    assert s["status"] == "settled" and s["atomic_delivery_vs_payment"] and s["ledger"][-1]["prev_hash"] == s["ledger"][-2]["hash"]
    poor = e.cbdc_settlement(1000, 50, 10); assert poor["status"] == "insufficient_cbdc_balance"

def test_sensitivity_tornado_sorted_and_mc_seed():
    inp = {"technology":"onshore_wind","capacity_kw":5000,"electricity_price_usd_mwh":70,"discount_rate":0.07}
    s = e.sensitivity(inp, {"capex_usd_kw":(-0.2,0.2),"electricity_price_usd_mwh":(-0.2,0.2)})
    assert s["tornado"][0]["swing"] >= s["tornado"][1]["swing"]
    mc1 = e.monte_carlo(inp, {"capacity_factor":{"dist":"normal","mean":0.34,"std":0.03,"bounds":[0.05,0.9]}}, n=120, seed=1)
    mc2 = e.monte_carlo(inp, {"capacity_factor":{"dist":"normal","mean":0.34,"std":0.03,"bounds":[0.05,0.9]}}, n=120, seed=1)
    assert mc1["npv_median"] == mc2["npv_median"] and mc1["npv_p5"] <= mc1["npv_median"] <= mc1["npv_p95"]

def test_rov_decision_picks_max():
    tree = {"type":"decision","name":"invest?","children":[
      {"name":"build now","node":{"type":"chance","children":[
        {"probability":0.5,"node":{"type":"terminal","payoff":200000}},
        {"probability":0.5,"node":{"type":"terminal","payoff":-50000}}]}},
      {"name":"wait","node":{"type":"terminal","payoff":10000}}]}
    r = e.rov_tree(tree, discount_rate=0.0, static_npv=75000)
    assert r["expanded_npv_usd"] == pytest.approx(75000) and r["optimal_first_choice"] == "build now"

def test_wacc_capm():
    assert e.capm(0.02, 1.0, 0.05) == pytest.approx(0.07)
    assert e.wacc(debt_fraction=0.5, cost_debt_pre_tax=0.06, cost_equity=0.10, tax_rate=0.25) == pytest.approx(0.5*0.06*0.75+0.5*0.10)

def test_dispatch_and_forecast_and_mcda():
    d = e.dispatch("solar_pv", 100, demand_mw=50, storage_mwh=200, storage_power_mw=50)
    assert d["annual_generation_mwh"] > 0 and 0 <= d["curtailment_pct_generation"] <= 100
    f = e.holt_forecast([10,11,12,13,14,15], periods=3)
    assert f["forecast"][-1] > f["forecast"][0]
    m = e.mcda({"A":{"econ":90,"env":50},"B":{"econ":50,"env":90}}, {"econ":0.5,"env":0.5})
    assert m["ranking"][0]["alternative"] in ("A","B")

def test_portfolio_budget():
    p = e.portfolio_optimize([{"name":"a","npv_usd":100,"capex_usd":50},{"name":"b","npv_usd":150,"capex_usd":90},{"name":"c","npv_usd":80,"capex_usd":40}], 100)
    assert p["total_capex_usd"] <= 100

def test_environmental_and_climate():
    env = e.environmental(technology="solar_pv", capacity_kw=10000)
    assert env["lifetime_generation_mwh"] > 0 and env["social_lcoe_usd_mwh"] >= env["lcoe_usd_mwh"]
    cl = e.climate_resilience("SSP2-4.5", 100000, 100000)
    assert cl["pv_climate_loss_usd"] > 0

def test_sculpted_debt_meets_target_approx():
    inp = {"technology":"solar_pv","capacity_kw":20000,"electricity_price_usd_mwh":45,"discount_rate":0.07,
           "debt_fraction":0.7,"debt_rate":0.06,"debt_tenor_years":18,"debt_sculpted":True,"target_dscr":1.30}
    ind = e.build_cashflow(inp)["indicators"]
    assert ind["min_dscr"] is not None and ind["min_dscr"] >= 1.29
