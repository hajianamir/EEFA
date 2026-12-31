from pathlib import Path
"""Phase-A remediation regression tests (D1-D15).

One or more tests per defect. Reference anchors:
- OECD-NEA/EPRI (2026) The Costs of Generating Electricity 2025: large nuclear
  NOAK overnight 5,502 USD/kW, median LCOE 81 USD/MWh (range 56-87).
- Textbook IRR/XIRR cases, annuity identities.
"""
import sys, json
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app import engine as e
from app.modules.savings import aggregate_savings
from app.modules.carriers import get_carrier

BASE = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 80,
        "discount_rate": 0.07, "debt_fraction": 0.6, "debt_rate": 0.05, "debt_tenor_years": 15, "tax_rate": 0.25}


def _balmax(r):
    return max(abs(x["balance_check"]) for x in r["balance_sheet"])


# ---------------------------------------------------------------- D1
def test_d1_measure_capex_flows_into_project_capex_and_npv():
    line = {"qty_saved": 1000.0, "unit_price": 10.0, "escalation": 0.02, "capex_measure_usd": 50000.0}
    with_capex = e.build_cashflow({**BASE, "carrier_savings": {"electricity": line}})
    no_capex = e.build_cashflow({**BASE, "carrier_savings": {"electricity": {k: v for k, v in line.items() if k != "capex_measure_usd"}}})
    assert with_capex["indicators"]["capex_measure_usd"] == pytest.approx(50000)
    assert with_capex["indicators"]["capex_total_usd"] == pytest.approx(no_capex["indicators"]["capex_total_usd"] + 50000)
    # revenue identical, CAPEX now charged -> NPV lower (previously CAPEX dropped)
    assert with_capex["indicators"]["npv_usd"] == pytest.approx(no_capex["indicators"]["npv_usd"] - 50000, rel=0.01)


def test_d1_aggregate_measure_capex_reaches_finance():
    agg = aggregate_savings([{"carrier_id": "electricity", "values": {
        "baseline_consumption_value": 10000, "project_consumption_value": 7000, "tariff_year1": 80,
        "capex_measure": 100000}}])
    line = agg["finance_ready_carrier_savings"]["electricity"]
    assert line["capex_measure_usd"] == pytest.approx(100000)
    cf = e.build_cashflow({**BASE, "capacity_kw": 1000, "carrier_savings": agg["finance_ready_carrier_savings"]})
    assert cf["indicators"]["capex_total_usd"] == pytest.approx(691 * 1000 + 100000)


def test_d1_measure_capex_later_year():
    # D9: registered carrier id (was free-form "x", which the old contract silently accepted)
    inp = {**BASE, "carrier_savings": {"electricity": {"qty_saved": 100.0, "unit_price": 10.0, "capex_measure_usd": 20000}},
           "saving_measure_year": 5}
    r = e.build_cashflow(inp)
    assert r["indicators"]["capex_measure_usd"] == pytest.approx(20000)
    assert r["indicators"]["capex_total_usd"] == pytest.approx(691 * 10000)  # not in t0 capex total
    assert _balmax(r) < 0.05


# ---------------------------------------------------------------- D2
def test_d2_single_cfads_definition_and_sculpted_dscr():
    inp = {"technology": "solar_pv", "capacity_kw": 20000, "electricity_price_usd_mwh": 45, "discount_rate": 0.07,
           "debt_fraction": 0.7, "debt_rate": 0.06, "debt_tenor_years": 18, "debt_sculpted": True, "target_dscr": 1.30}
    r = e.build_cashflow(inp)
    ind = r["indicators"]
    assert "taxes paid" in ind["cfads_definition"]
    # sculpted DSCR actually delivered in the rows ~= target (fixed-point sizing)
    assert ind["min_dscr"] >= 1.28
    assert ind["min_dscr"] <= 1.45
    # row CFADS recomputes from row components (same definition as sizing)
    y1 = r["years"][0]
    assert y1["cfads"] == pytest.approx(y1["ebitda"] - y1["tax"] - y1["withholding_tax"] - y1["working_capital"], abs=1.0)
    # DSCR row = CFADS / debt service
    assert y1["dscr"] == pytest.approx(y1["cfads"] / y1["debt_service"], rel=1e-3)


# ---------------------------------------------------------------- D3
def test_d3_tax_loss_carryforward_ledger_and_expiry():
    base = {"technology": "solar_pv", "capacity_kw": 10000, "capex_usd_kw": 2000, "life_years": 8,
            "discount_rate": 0.07, "tax_rate": 0.25, "debt_fraction": 0.0,
            "merchant_price_curve_usd_mwh": [10, 10, 10, 300, 300, 300, 300, 300]}
    indef = e.build_cashflow(base)
    none = e.build_cashflow({**base, "tax_loss_carryforward_years": 0})
    exp1 = e.build_cashflow({**base, "tax_loss_carryforward_years": 1})
    led = indef["tax_loss_ledger"]
    assert led[0]["loss_created"] > 0 and any(h["loss_used"] > 0 for h in led)
    # indefinite carryforward shelters the first profitable year entirely here;
    # no-carryforward pays tax immediately; 1-year expiry is in between on NPV
    assert indef["years"][3]["tax"] == pytest.approx(0.0)
    assert none["years"][3]["tax"] > 0
    assert indef["indicators"]["npv_usd"] > exp1["indicators"]["npv_usd"] > none["indicators"]["npv_usd"]


# ---------------------------------------------------------------- D4
@pytest.mark.parametrize("extra", [
    {"grant_usd": 500000, "itc_pct": 10},
    {"construction_years": 2, "commitment_fee_pct": 0.5, "dsra_months_of_debt_service": 6,
     "mra_usd": 50000, "vat_pct_capex": 20},
    {"asset_sale_year": 10, "asset_sale_price_usd": 8000000, "decommissioning_usd": 300000},
    {"periods_per_year": 12},
    {"periods_per_year": 4, "construction_years": 1, "debt_fraction": 0.5},
])
def test_d4_balance_sheet_balances_every_period(extra):
    r = e.build_cashflow({**BASE, **extra})
    assert _balmax(r) < 0.05
    assert abs(r["indicators"]["balance_check_last_year"]) < 0.05
    assert r["balance_sheet"] and r["income_statement"] and r["cash_flow_statement"]


def test_d4_proforma_uses_real_statements():
    r = e.build_cashflow({**BASE, "grant_usd": 100000})
    pf = e.proforma(r)
    assert pf["source"].startswith("finance.build_cashflow")
    assert max(abs(x["balance_check"]) for x in pf["balance_sheet"]) < 0.05
    assert len(pf["income_statement"]) == len(r["years"])


# ---------------------------------------------------------------- D5
def test_d5_construction_idc_dsra_commitment():
    r = e.build_cashflow({**BASE, "construction_years": 2, "commitment_fee_pct": 0.5,
                          "dsra_months_of_debt_service": 6, "mra_usd": 40000})
    ind = r["indicators"]
    assert ind["idc_usd"] > 0 and ind["commitment_fees_usd"] > 0
    assert ind["dsra_usd"] > 0 and ind["mra_usd"] == pytest.approx(40000)
    assert len(r["equity_cashflows"]) == 1 + 2 + 25
    assert r["years"][0]["dsra_balance"] > 0


def test_d5_ppa_merchant_curtailment_availability():
    r = e.build_cashflow({**BASE, "ppa_share_pct": 50, "ppa_years": 5, "ppa_price_usd_mwh": 100,
                          "curtailment_pct": 50, "availability_pct": 90, "forced_outage_pct": 10})
    y1, y6 = r["years"][0], r["years"][5]
    assert y1["revenue_detail"]["ppa"] > 0
    assert y6["revenue_detail"]["ppa"] == 0
    # availability 90% x (1-10% outage) x (1-50% curtailment) = 40.5% of nameplate energy sold
    nameplate = 10000 * 0.174 * 8760 / 1000
    assert y1["generation_mwh"] == pytest.approx(nameplate * 0.405, rel=0.01)
    assert y1["curtailment_mwh"] > 0


def test_d5_decommissioning_distinct_and_covenant_flag():
    r = e.build_cashflow({**BASE, "decommissioning_usd": 250000})
    last = r["years"][-1]
    assert last["decommissioning"] == pytest.approx(250000)
    assert r["indicators"]["decommissioning_usd"] == pytest.approx(250000)
    # covenant: weak project breaches lock-up
    weak = e.build_cashflow({"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 30,
                             "debt_fraction": 0.9, "debt_rate": 0.08, "debt_tenor_years": 10,
                             "covenant_dscr_lockup": 1.5, "covenant_dscr_default": 1.0})
    assert weak["indicators"]["covenant_status"] in ("lockup", "default")
    assert any(x["distributions_blocked"] for x in weak["years"])


def test_d5_multi_currency_and_vat():
    r = e.build_cashflow({**BASE, "currency": "EUR", "fx_usd_per_unit": 1.1, "vat_pct_capex": 10})
    assert r["trace"]["currency"]["fx_usd_per_unit_applied"] == pytest.approx(1.1)
    assert r["indicators"]["vat_usd"] > 0
    assert r["years"][0]["vat_receivable"] == pytest.approx(0, abs=1)  # recovered in year 1 flows
    assert _balmax(r) < 0.05


def test_d5_xirr_matches_irr_with_real_dates():
    r = e.build_cashflow({**BASE, "operation_start_date": "2026-01-01"})
    assert r["indicators"]["xirr_equity"] is not None
    assert abs(r["indicators"]["xirr_equity"] - r["indicators"]["equity_irr"]) < 0.01


# ---------------------------------------------------------------- D6
def test_d6_screening_labeled_and_bankable_reduces_to_screening():
    d = e.lcoe_for_technology("solar_pv")
    assert d["mode"] == "screening" and "pre-tax" in d["label"]
    assert d["standards_claim"] is None
    scr = e.lcoe_screening(capex_kw=1000, fixed_om_kw=10, cf=0.5, life=20, discount_rate=0.10)
    bank = e.lcoe_bankable(capex_kw=1000, fixed_om_kw=10, cf=0.5, life=20, discount_rate=0.10, tax_rate=0.0, debt_fraction=0.0)
    assert bank["lcoe_bankable_usd_mwh"] == pytest.approx(scr, rel=1e-4)


def test_d6_bankable_nuclear_within_oecd_nea_epri_2025_range():
    # OECD-NEA/EPRI 2025 NOAK nuclear: overnight 5,502 USD/kW; median LCOE 81, range 56-87 USD/MWh
    bank = e.lcoe_bankable(capex_kw=5502, fixed_om_kw=120, var_om_mwh=8, fuel_mwh=8, cf=0.85, life=60,
                           discount_rate=0.07, tax_rate=0.25, debt_fraction=0.5, debt_rate=0.05, debt_tenor_years=40)
    assert 56 <= bank["lcoe_bankable_usd_mwh"] <= 87
    assert bank["mode"] == "bankable_post_tax_levered"


# ---------------------------------------------------------------- D7
def test_d7_valcoe_heuristic_labeling():
    legacy = e.valcoe(50, energy_value_x=60, energy_value_system=70, capacity_credit_x=0.1, capacity_credit_system=0.5,
                      capacity_price_kw_yr=50, cf=0.2, flexibility_x=0.2, flexibility_system=0.6)
    assert legacy["method"] == "indicative_heuristic"
    assert legacy["standards_claim"] is None
    assert any("heuristic" in w for w in legacy["warnings"])
    std = e.valcoe(50, energy_value_x=60, energy_value_system=70, capacity_credit_x=0.1, capacity_credit_system=0.5,
                   capacity_price_kw_yr=50, cf=0.2, flexibility_value_x_usd_mwh=2.0, flexibility_value_system_usd_mwh=5.0)
    assert std["method"] == "iea_valcoe_from_system_values"
    assert std["flexibility_adjustment"] == pytest.approx(3.0)
    assert std["standards_claim"]


def test_d7_firm_lcoe_labeling_and_firming_model():
    legacy = e.firm_lcoe(50, storage_capex_kw=500, cf=0.2)
    assert legacy["method"] == "indicative_heuristic" and legacy["standards_claim"] is None
    firm = e.firm_lcoe(50, firm_energy_mwh_yr=100000, residual_deficit_mwh_yr=20000,
                       storage_capex_kwh=200, storage_cycles_per_year=250, charging_price_mwh=40)
    assert firm["method"] == "simplified_firming_model"
    assert firm["firm_lcoe_usd_mwh"] > 50
    assert firm["storage_energy_kwh"] == pytest.approx(20000 * 1000 / 250)


def test_d7_lcos_degradation_replacement_and_identity():
    base = e.lcos(capex_kwh=300, cycles_per_year=300, life=15, discount_rate=0.07)
    # identity vs previous annuity expression (no degradation/replacement)
    disc = 300 * 0.9 / 1000
    legacy = (e.crf(0.07, 15) * 300 + 2.0) / disc + 40 / 0.88 + 1.0
    assert base["lcos_usd_mwh"] == pytest.approx(legacy, rel=1e-6)
    deg = e.lcos(capex_kwh=300, cycles_per_year=300, life=15, discount_rate=0.07, degradation_pct_yr=0.02)
    assert deg["lcos_usd_mwh"] > base["lcos_usd_mwh"]
    repl = e.lcos(capex_kwh=300, cycles_per_year=300, life=15, discount_rate=0.07,
                  replacement_year=8, replacement_cost_usd_kwh=180)
    assert repl["lcos_usd_mwh"] > base["lcos_usd_mwh"]
    assert repl["replacement"]["year"] == 8


# ---------------------------------------------------------------- D8/D9
def test_d8_d9_compressed_air_driver_is_kwh():
    r = get_carrier("air_compressed").calculate({
        "baseline_consumption_value": 1500000, "project_consumption_value": 1450000,
        "baseline_specific_power": 6.7, "project_specific_power": 5.7,
        "baseline_leakage_rate": 0.25, "project_leakage_rate": 0.08,
        "electricity_tariff_usd_kwh": 0.12, "capex_measure": 120000, "emission_factor_kg_kwh": 0.23})
    assert r["savings_driver"] == "energy_kwh" and r["driver_saved"]["unit"] == "kWh"
    eb = 1500000 / 0.75 * 6.7 / 60
    ep = 1450000 / 0.92 * 5.7 / 60
    assert r["driver_saved"]["quantity"] == pytest.approx(eb - ep)
    assert r["year1_savings_usd"] == pytest.approx((eb - ep) * 0.12)
    assert r["co2e_avoided_t"] == pytest.approx((eb - ep) * 0.23 / 1000)


def test_d8_d9_finance_ready_driver_consistent():
    agg = aggregate_savings([{"carrier_id": "air_compressed", "values": {
        "baseline_consumption_value": 1500000, "project_consumption_value": 1450000,
        "baseline_specific_power": 6.7, "project_specific_power": 5.7,
        "baseline_leakage_rate": 0.25, "project_leakage_rate": 0.08,
        "electricity_tariff_usd_kwh": 0.12, "capex_measure": 120000, "emission_factor_kg_kwh": 0.23}}])
    line = agg["finance_ready_carrier_savings"]["air_compressed"]
    assert line["driver"] == "energy_kwh" and line["driver_unit"] == "kWh"
    assert line["qty_saved"] * line["unit_price"] == pytest.approx(line["annual_money_saved"])
    assert line["capex_measure_usd"] == pytest.approx(120000)


def test_d8_water_energy_intensity_monetized_and_emissions_energy_based():
    vals = {"baseline_consumption_value": 1000000, "project_consumption_value": 900000, "tariff_year1": 1.8,
            "baseline_loss_rate": 0.15, "project_loss_rate": 0.08,
            "baseline_energy_intensity_kwh_per_unit": 4.2, "project_energy_intensity_kwh_per_unit": 3.0,
            "electricity_tariff_usd_kwh": 0.12, "grid_emission_factor_kg_kwh": 0.23}
    r = get_carrier("water_seawater").calculate(vals)
    net = 100000 + 100000 * (0.15 - 0.08)
    energy_saved = 4.2 * 1000000 - 3.0 * 900000
    assert r["energy_intensity"]["energy_saved_kwh"] == pytest.approx(energy_saved)
    assert r["year1_savings_usd"] == pytest.approx(net * 1.8 + energy_saved * 0.12)
    assert r["co2e_avoided_t"] == pytest.approx(energy_saved * 0.23 / 1000)
    # legacy call without electricity/grid fields: volume-only money, volume-EF emissions
    r2 = get_carrier("water_seawater").calculate({k: v for k, v in vals.items()
                                                  if k not in ("electricity_tariff_usd_kwh", "grid_emission_factor_kg_kwh")})
    assert r2["year1_savings_usd"] == pytest.approx(net * 1.8)


# ---------------------------------------------------------------- D10/D11
def test_d10_unknown_technology_and_typo_keys_rejected():
    with pytest.raises(ValueError, match="Unknown technology"):
        e.build_cashflow({**BASE, "technology": "fusion_plant"})
    with pytest.raises(ValueError, match="Invalid cash-flow inputs"):
        e.build_cashflow({**BASE, "capex_usd_per_kw": 900})  # typo of capex_usd_kw


@pytest.mark.parametrize("bad", [
    {"capacity_kw": 0}, {"capacity_kw": -5}, {"capacity_factor": 1.5}, {"capacity_factor": 0},
    {"life_years": 0}, {"discount_rate": -1}, {"debt_fraction": 1.5}, {"tax_rate": 1.2},
    {"depreciation_method": "banana"}, {"periods_per_year": 7},
])
def test_d11_range_validation(bad):
    with pytest.raises(ValueError):
        e.build_cashflow({**BASE, **bad})


# ---------------------------------------------------------------- D12
def test_d12_multiple_irrs_and_xirr():
    roots = e.irr_all([-100, 230, -132])
    assert roots == pytest.approx([0.10, 0.20], abs=1e-6)
    from datetime import date, timedelta
    d0 = date(2026, 1, 1)
    dates = [d0 + timedelta(days=365 * i) for i in range(5)]
    cfs = [-1000, 300, 400, 500, 600]
    assert e.xirr(cfs, dates) == pytest.approx(e.irr(cfs), abs=1e-6)
    assert e.payback([-1000, 400, 400, 400]) == pytest.approx(2.5)
    assert e.payback(cfs, 0.10, mid_year=True) < e.payback(cfs, 0.10, mid_year=False)


# ---------------------------------------------------------------- D13
def test_d13_monte_carlo_distributions_var_cvar_histogram():
    inp = {"technology": "onshore_wind", "capacity_kw": 5000, "electricity_price_usd_mwh": 70, "discount_rate": 0.07,
           "debt_fraction": 0.5, "debt_rate": 0.05, "debt_tenor_years": 15}
    dists = {"capacity_factor": {"dist": "normal", "mean": 0.34, "std": 0.03, "bounds": [0.05, 0.9]},
             "electricity_price_usd_mwh": {"dist": "normal", "mean": 70, "std": 8}}
    mc = e.monte_carlo(inp, dists, n=80, seed=7, correlations={("capacity_factor", "electricity_price_usd_mwh"): 0.8})
    assert sum(b["count"] for b in mc["histogram"]) == 80
    assert all(isinstance(b["count"], int) for b in mc["histogram"])
    for key in ("npv_usd", "irr", "lcoe_screening_usd_mwh", "min_dscr"):
        assert mc["distributions"][key]["n"] > 0
    assert mc["var_95_npv_loss"] == pytest.approx(-mc["npv_p5"], rel=1e-6)
    assert mc["cvar_95_npv_loss"] >= mc["var_95_npv_loss"]  # CVaR tail mean is worse than VaR point
    assert mc["var_95_loss_magnitude_usd"] >= 0
    assert "signed in loss units" in mc["var_cvar_convention"]
    assert mc["convergence"]["geweke_z"] is not None
    mc2 = e.monte_carlo(inp, dists, n=80, seed=7, correlations={("capacity_factor", "electricity_price_usd_mwh"): 0.8})
    assert mc2["npv_mean"] == pytest.approx(mc["npv_mean"])  # seeded reproducibility


def test_d13_var_loss_magnitude_zero_when_all_gain_and_lognormal_guard():
    inp = {"technology": "solar_pv", "capacity_kw": 1000, "electricity_price_usd_mwh": 250, "discount_rate": 0.07}
    mc = e.monte_carlo(inp, {"capacity_factor": {"dist": "normal", "mean": 0.174, "std": 0.01, "bounds": [0.1, 0.25]}},
                       n=30, seed=1)
    assert mc["npv_p5"] > 0
    assert mc["var_95_loss_magnitude_usd"] == 0.0
    with pytest.raises(ValueError, match="(?i)lognormal"):
        e.monte_carlo(inp, {"capacity_factor": {"dist": "lognormal", "mean": 0}}, n=5)


# ---------------------------------------------------------------- D14
def test_d14_sensitivity_validation_twoway_drivers():
    inp = {"technology": "onshore_wind", "capacity_kw": 5000, "electricity_price_usd_mwh": 70, "discount_rate": 0.07}
    with pytest.raises(ValueError, match="not found"):
        e.sensitivity(inp, {"nonexistent_param": (-0.1, 0.1)})
    with pytest.raises(ValueError, match="must be numeric"):
        e.sensitivity({**inp, "capex_usd_kw": "expensive"}, {"capex_usd_kw": (-0.1, 0.1)})
    # technology-default resolution: capacity_factor absent from inp but present in tech defaults
    s = e.sensitivity(inp, {"capacity_factor": (-0.15, 0.15)})
    assert s["effective_base"]["capacity_factor"] == pytest.approx(0.34)
    tw = e.two_way_sensitivity(inp, "capex_usd_kw", "electricity_price_usd_mwh", [-0.1, 0.0, 0.1], [-0.1, 0.1])
    assert len(tw["grid"]) == 3 and len(tw["grid"][0]) == 2
    da = e.driver_analysis(inp, {"capex_usd_kw": (-0.2, 0.2), "electricity_price_usd_mwh": (-0.2, 0.2)})
    assert da["drivers"][0]["variance_contribution_pct"] >= da["drivers"][1]["variance_contribution_pct"]
    assert sum(d["variance_contribution_pct"] for d in da["drivers"]) == pytest.approx(100, abs=0.5)


# ---------------------------------------------------------------- D15
def test_d15_carbon_direct_measurement_must_be_explicit():
    dn = e.carbon_credits(generation_mwh=1000, baseline_ef_t_mwh=0.5, methodology="VM0047",
                          removal_type="nature-based")  # direct_measurement omitted (None)
    assert any("explicitly" in err for err in dn["errors"])
    df = e.carbon_credits(generation_mwh=1000, baseline_ef_t_mwh=0.5, methodology="VM0047",
                          removal_type="nature-based", direct_measurement=False)
    assert df["errors"]
    ok = e.carbon_credits(generation_mwh=1000, baseline_ef_t_mwh=0.5, methodology="VM0047",
                          removal_type="nature-based", direct_measurement=True, removal_t=100)
    assert ok["errors"] == [] and ok["net_credits_tco2e"] > 0
    red = e.carbon_credits(generation_mwh=1000, baseline_ef_t_mwh=0.5, methodology="VMR0017")
    assert red["errors"] == []  # reductions do not require the removal guard


def test_d15_registry_validates_against_json_schema_and_caps():
    import yaml, jsonschema
    reg = yaml.safe_load(open(Path(__file__).resolve().parents[2] / "docs/carbon/methodologies.yaml", encoding="utf-8"))
    schema = json.load(open(Path(__file__).resolve().parents[2] / "docs/carbon/methodologies.schema.json", encoding="utf-8"))
    jsonschema.validate(reg, schema)
    for rec in reg["methodologies"]:
        for field in ("methodology_id", "name", "approval_body", "source_url", "applicability"):
            assert rec[field], (rec["methodology_id"], field)
    capped = e.carbon_credits(generation_mwh=10000, baseline_ef_t_mwh=0.5, methodology="VMR0017",
                              uncertainty_pct=50, buffer_pct=0.05)
    assert capped["uncertainty_deduction_pct"] == pytest.approx(30)
    assert capped["net_credits_tco2e"] == pytest.approx(10000 * 0.5 * 0.70 * 0.95)
    assert any("cap" in w for w in capped["warnings"])
    defaulted = e.carbon_credits(generation_mwh=10000, baseline_ef_t_mwh=0.5, methodology="VMR0017")
    assert defaulted["buffer_pct"] == pytest.approx(0.05)
    assert any("buffer" in w for w in defaulted["warnings"])
    assert defaulted["methodology_record"]["source_url"].startswith("http")


def test_d15_cbdc_state_machine_atomic_dvp():
    ok = e.cbdc_settlement(1000, 50, 100000, advance_to="audited")
    assert ok["state_history"] == ["draft", "validated", "escrowed", "settled", "reconciled", "audited"]
    assert ok["status"] == "audited" and ok["atomic_delivery_vs_payment"]
    assert ok["dvp"]["credits_delivered_t"] == 1000
    assert ok["reconciliation"]["matched"] is True and ok["reconciliation"]["hash_chain_intact"]
    assert "simulation" in ok["simulation_label"].lower()
    poor = e.cbdc_settlement(1000, 50, 10)
    assert poor["status"] == "insufficient_cbdc_balance"
    assert poor["state"] == "validated" and not poor["atomic_delivery_vs_payment"]
    assert poor["dvp"]["credits_delivered_t"] == 0 and poor["buyer_balance_after"] == 10
    assert poor["escrow"] is None
