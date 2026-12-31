"""Phase D extension (user-approved): coverage bar over core + routers + main.

Failing-before evidence: scripts/check_coverage.py (extended buckets) exit 1 —
core branches 65.5% < 75%, routers lines 69.5% / branches 36.7%, main lines
81.2% / branches 50.0% (pre-fix suite). The endpoint/unit tests below exercise
the previously unreached branches: carriers + levelized + savings routers,
secondary calc endpoints, report formats, auth/error branches, config/db
environment branches and the app lifespan.
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
os.environ.setdefault("EEFA_DB", tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

c = TestClient(app, raise_server_exceptions=False)


def _login(username, password):
    r = c.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


ANALYST_H = _login("analyst", "analyst123")
MANAGER_H = _login("manager", "manager123")
ADMIN_H = _login("admin", "admin123")
c.headers.update(ANALYST_H)

P = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 80,
     "discount_rate": 0.07, "debt_fraction": 0.6, "debt_rate": 0.05, "debt_tenor_years": 15}

HEAT = {"technology": "gas_boiler_condensing", "temperature_grade": "low_le150",
        "heat_source_type": "priced_fuel", "capacity_th_kw": 100, "full_load_hours": 1000,
        "efficiency_or_cop": 0.9, "capex_usd": 10000, "supply_temp_c": 250}
ALK = {"pathway": "alkaline", "electricity_source": "dedicated_renewable", "capacity_kw": 10000,
       "capex_usd_kw": 2000, "full_load_hours": 5000, "efficiency_lhv": 0.68,
       "electricity_price_usd_kwh": 0.04, "discount_rate": 0.07, "lifetime_years": 20,
       "opex_fixed_usd_yr": 400000}
LCOF = {"pathway": "e_methanol", "carbon_source": "biogenic", "allocation_method": "energy",
        "annual_production_kg": 1e8, "capex_usd": 80000000, "opex_fixed_usd_yr": 0,
        "discount_rate": 0.07, "lifetime_years": 20, "h2_cost_usd_per_kg": 3.5,
        "h2_consumption_kg_per_kg": 0.19, "co2_consumption_t_per_t": 1.375, "co2_cost_usd_t": 60,
        "electricity_kwh_per_kg": 0.8, "electricity_price_usd_kwh": 0.05, "lhv_mj_per_kg": 19.9,
        "product_share": 1.0}
LCOW = {"source_type": "seawater_swro", "capacity_m3_day": 100000, "capacity_factor": 0.92,
        "capex_intensity_usd_per_m3day": 1400, "energy_intensity_kwh_m3": 3.0,
        "electricity_price_usd_kwh": 0.07, "discount_rate": 0.07, "lifetime_years": 25,
        "opex_fixed_usd_yr": 0}
LCOA = {"pathway": "grey_smr", "h2_source": "on_site", "capacity_t_per_day": 2200,
        "operating_hours_yr": 8000, "ng_consumption_gj_per_t": 28, "ng_price_usd_gj": 5,
        "discount_rate": 0.07, "lifetime_years": 25}
NEG_CARRIER = {"values": {"baseline_consumption_value": -5}}


# ------------------------------------------------------------------ carriers router
def test_carriers_list_schema_and_unknown():
    r = c.get("/api/v1/carriers")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["count"] >= 10 and "water_seawater" in body["groups"].get("Water", []) or \
        any(cid.startswith("water_") for cid in body["groups"].get("Water", []))
    assert "generic 'water' is rejected" in body["water_note"]
    sch = c.get("/api/v1/carriers/air_compressed/schema")
    assert sch.status_code == 200 and sch.json()["fields"]
    assert c.get("/api/v1/carriers/water/schema").status_code == 400  # generic water rejected
    assert c.get("/api/v1/carriers/nope/schema").status_code == 400


def test_carrier_preview_calculate_and_validation():
    prev = c.post("/api/v1/carriers/air_compressed/preview", json={"values": {"eta_ex": 0.5}})
    assert prev.status_code == 200 and "year1_savings_usd" in prev.json()
    calc = c.post("/api/v1/carriers/air_compressed/calculate", json={"values": {"eta_ex": 0.5}})
    assert calc.status_code == 200 and calc.json()["warnings"] is not None
    bad = c.post("/api/v1/carriers/air_compressed/preview", json=NEG_CARRIER)
    assert bad.status_code == 422 and "baseline_consumption_value" in bad.text
    assert c.post("/api/v1/carriers/nope/calculate", json={"values": {"eta_ex": 0.5}}).status_code == 400


def test_savings_aggregate_and_errors():
    ok = c.post("/api/v1/savings/aggregate",
                json={"items": [{"carrier_id": "air_compressed", "values": {}}], "carbon_price_usd_t": 50})
    assert ok.status_code == 200 and ok.json()["totals"]["year1_savings_usd"] is not None
    assert c.post("/api/v1/savings/aggregate",
                  json={"items": [{"carrier_id": "nope", "values": {}}]}).status_code == 400
    assert c.post("/api/v1/savings/aggregate",
                  json={"items": [{"carrier_id": "air_compressed", "values": NEG_CARRIER["values"]}]}).status_code == 422


def test_savings_save_get_roundtrip_and_404s():
    body = {"name": "CovExt Savings", "items": [{"carrier_id": "air_compressed", "values": {}}],
            "base_inputs": P}
    r = c.post("/api/v1/savings/save-as-scenario", json=body)
    assert r.status_code == 201, r.text
    sid = r.json()["scenario_id"]
    got = c.get(f"/api/v1/savings/{sid}")
    assert got.status_code == 200 and got.json()["aggregate"]["totals"] is not None
    assert c.get("/api/v1/savings/does-not-exist").status_code == 404
    assert c.post("/api/v1/savings/save-as-scenario",
                  json={**body, "project_id": "no-such-project"}).status_code == 404
    # A plain project scenario is not a carrier-savings scenario.
    pid = c.post("/api/projects", json={"name": "CovExt Plain", "inputs": P}).json()["id"]
    plain_sid = c.post(f"/api/projects/{pid}/scenarios", json={"name": "plain", "inputs": P}).json()["id"]
    assert c.get(f"/api/v1/savings/{plain_sid}").status_code == 404


def test_savings_export_formats():
    items = [{"carrier_id": "air_compressed", "values": {}}]
    xlsx = c.post("/api/v1/savings/export", json={"items": items, "format": "xlsx"})
    assert xlsx.status_code == 200 and "spreadsheet" in xlsx.headers["content-type"]
    pdf = c.post("/api/v1/savings/export", json={"items": items, "format": "pdf"})
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert c.post("/api/v1/savings/export", json={"items": [], "format": "xlsx"}).status_code == 200
    assert c.post("/api/v1/savings/export", json={"items": items, "format": "csv"}).status_code == 400
    assert c.post("/api/v1/savings/export",
                  json={"items": [{"carrier_id": "nope", "values": {}}]}).status_code == 400


# ------------------------------------------------------------------ levelized router
def test_levelized_list_schema_preview_calculate():
    lst = c.get("/api/v1/levelized")
    assert lst.status_code == 200 and lst.json()["count"] == 6
    for m in lst.json()["metrics"]:
        assert c.get(f"/api/v1/levelized/{m['metric_id']}/schema").status_code == 200
    assert c.get("/api/v1/levelized/nope/schema").status_code == 404
    prev = c.post("/api/v1/levelized/lcoh_heat/preview", json={"values": HEAT})
    assert prev.status_code == 200 and prev.json()["value"] > 0
    for mid, vals in [("lcoh_heat", HEAT), ("lcoh_h2", ALK), ("lcof", LCOF), ("lcow", LCOW), ("lcoa", LCOA)]:
        r = c.post(f"/api/v1/levelized/{mid}/calculate", json={"values": vals})
        assert r.status_code == 200, (mid, r.text[:200])
    assert c.post("/api/v1/levelized/nope/calculate", json={"values": {"eta_ex": 0.5}}).status_code == 404
    assert c.post("/api/v1/levelized/lcow/preview", json={"values": {}}).status_code == 422


def test_levelized_save_get_and_finance_injection():
    plain = c.post("/api/v1/levelized/save-as-scenario",
                   json={"name": "CovExt Heat", "metric_id": "lcoh_heat", "values": HEAT})
    assert plain.status_code == 201, plain.text
    assert "stored result only" in plain.json()["finance_integration"]
    sid = plain.json()["scenario_id"]
    got = c.get(f"/api/v1/levelized/{sid}")
    assert got.status_code == 200 and got.json()["result"]["value"] > 0
    injected = c.post("/api/v1/levelized/save-as-scenario",
                      json={"name": "CovExt Heat Fin", "metric_id": "lcoh_heat", "values": HEAT,
                            "base_inputs": {"technology": "solar_pv"},
                            "product_price_usd_per_unit": 0.5})
    assert injected.status_code == 201 and "injected" in injected.json()["finance_integration"]
    assert c.get("/api/v1/levelized/nope").status_code == 404
    # A carrier-savings scenario is not a levelized scenario.
    sv = c.post("/api/v1/savings/save-as-scenario",
                json={"name": "CovExt Cross", "items": [{"carrier_id": "air_compressed", "values": {}}]})
    assert c.get(f"/api/v1/levelized/{sv.json()['scenario_id']}").status_code == 404


def test_levelized_export_formats():
    xlsx = c.post("/api/v1/levelized/export", json={"metric_id": "lcoh_heat", "values": HEAT, "format": "xlsx"})
    assert xlsx.status_code == 200 and "spreadsheet" in xlsx.headers["content-type"]
    pdf = c.post("/api/v1/levelized/export", json={"metric_id": "lcoh_heat", "values": HEAT, "format": "pdf"})
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert c.post("/api/v1/levelized/export",
                  json={"metric_id": "lcoh_heat", "values": HEAT, "format": "txt"}).status_code == 400
    assert c.post("/api/v1/levelized/export",
                  json={"metric_id": "nope", "values": {}, "format": "xlsx"}).status_code == 404


def test_lcoex_from_upstream_branches():
    direct = c.post("/api/v1/levelized/lcoex/from-upstream",
                    json={"lcoex_in_usd_per_kwh_ex": 0.05, "values": {"eta_ex": 0.5}})
    assert direct.status_code == 200, direct.text[:300]
    assert direct.json()["chained_from"] == "direct_input"
    up = c.post("/api/v1/levelized/lcoex/from-upstream",
                json={"upstream_value_usd_per_unit": 100.0, "upstream_exergy_factor": 0.5,
                      "upstream_metric_id": "lcoe", "values": {"eta_ex": 0.5}})
    assert up.status_code == 200 and "upstream:lcoe" in up.json()["chained_from"]
    up1 = c.post("/api/v1/levelized/lcoex/from-upstream",
                 json={"upstream_value_usd_per_unit": 100.0, "values": {"eta_ex": 0.5}})
    assert up1.status_code == 200  # f_e defaults to 1.0
    assert c.post("/api/v1/levelized/lcoex/from-upstream", json={"values": {}}).status_code == 422
    assert c.post("/api/v1/levelized/lcoex/from-upstream",
                  json={"scenario_id": "no-such", "values": {"eta_ex": 0.5}}).status_code == 404


def test_lcoex_from_upstream_scenario_paths():
    from app import repositories

    def _standalone(payload):
        return repositories.create_standalone_scenario(
            "levelized", "CovExt Upstream Fixture", payload, "analyst",
            "scenario.created", {"scenario": "fixture"}, "add_scenario", "levelized")

    with_factor = _standalone({"kind": "levelized", "metric_id": "lcoh_heat",
                               "result": {"value": 0.12, "exergy_factor": 0.4, "unit": "USD/kWh_th"}})
    r = c.post("/api/v1/levelized/lcoex/from-upstream", json={"scenario_id": with_factor, "values": {"eta_ex": 0.5}})
    assert r.status_code == 200 and "value 0.12" in r.json()["chained_from"]
    without_factor = _standalone({"kind": "levelized", "metric_id": "lcoe",
                                  "result": {"value": 80.0, "unit": "USD/MWh"}})
    r2 = c.post("/api/v1/levelized/lcoex/from-upstream", json={"scenario_id": without_factor, "values": {"eta_ex": 0.5}})
    assert r2.status_code == 200
    no_value = _standalone({"kind": "levelized", "metric_id": "lcoe", "result": {"value": None}})
    assert c.post("/api/v1/levelized/lcoex/from-upstream",
                  json={"scenario_id": no_value, "values": {"eta_ex": 0.5}}).status_code == 422
    sv = c.post("/api/v1/savings/save-as-scenario",
                json={"name": "CovExt Cross2", "items": [{"carrier_id": "air_compressed", "values": {}}]})
    assert c.post("/api/v1/levelized/lcoex/from-upstream",
                  json={"scenario_id": sv.json()["scenario_id"], "values": {"eta_ex": 0.5}}).status_code == 404


# ------------------------------------------------------------------ calc router (secondary endpoints)
def test_calc_firm_lcoe_cf_branches():
    a = c.post("/api/firm-lcoe", json={"payload": {"technology": "solar_pv", "capacity_factor": 0.3}})
    assert a.status_code == 200, a.text[:200]
    b = c.post("/api/firm-lcoe", json={"payload": {"technology": "solar_pv", "cf": 0.25}})
    assert b.status_code == 200
    d = c.post("/api/firm-lcoe", json={"payload": {"technology": "solar_pv"}})
    assert d.status_code == 200


def test_calc_cashflow_requires_technology_and_proforma_valueerror():
    r = c.post("/api/cashflow", json={"payload": {"capacity_kw": 1000}})
    assert r.status_code == 422 and "technology is required" in r.text
    # build_cashflow raises ValueError without technology/explicit params -> error envelope 422
    # via the registered ValueError handler when reached through /api/proforma.
    pf = c.post("/api/proforma", json={"payload": {"capacity_kw": 1000}})
    assert pf.status_code == 422, pf.text[:200]
    ok = c.post("/api/proforma", json={"payload": P})
    assert ok.status_code == 200


def test_calc_carbon_valid_and_cbdc():
    ok = c.post("/api/carbon", json={"payload": {"generation_mwh": 1000, "baseline_ef_t_mwh": 0.5,
                                                  "methodology": "VM0047", "removal_type": "nature-based",
                                                  "direct_measurement": True, "removal_t": 100}})
    assert ok.status_code == 200 and ok.json()["errors"] == []
    cb = c.post("/api/cbdc-settlement", json={"payload": {"credits_t": 100, "price_usd_t": 50,
                                                           "buyer_cbdc_balance": 100000}})
    assert cb.status_code == 200, cb.text[:200]


def test_calc_savings_legacy_and_sensitivity_mc_rov():
    sv = c.post("/api/savings", json={"payload": {"baseline": {}, "project": {}, "prices": {}}})
    assert sv.status_code == 200 and "total_annual_money_saved" in sv.json()
    sens = c.post("/api/sensitivity", json={"payload": {"inputs": P, "params": {"discount_rate": [0.05, 0.09]}}})
    assert sens.status_code == 200 and sens.json()["tornado"]
    mc = c.post("/api/monte-carlo", json={"payload": {"inputs": P, "n": 30, "seed": 7,
                                                      "distributions": {"capacity_factor": {"dist": "normal", "mean": 0.174, "std": 0.02}}}})
    assert mc.status_code == 200 and mc.json()["n"] == 30
    tree = {"type": "decision", "name": "invest?", "children": [
        {"name": "build now", "node": {"type": "chance", "children": [
            {"probability": 0.5, "node": {"type": "terminal", "payoff": 200000}},
            {"probability": 0.5, "node": {"type": "terminal", "payoff": -50000}}]}},
        {"name": "wait", "node": {"type": "terminal", "payoff": 10000}}]}
    rov = c.post("/api/rov", json={"payload": {"tree": tree, "discount_rate": 0.0, "static_npv": 75000}})
    assert rov.status_code == 200 and rov.json()["optimal_first_choice"] == "build now"


def test_calc_mc_stream_sse():
    r = c.get("/api/monte-carlo/stream?n=5&seed=1")
    assert r.status_code == 200 and "text/event-stream" in r.headers["content-type"]
    assert '"pct": 100' in r.text and "starting" in r.text


def test_calc_secondary_calculators():
    env = c.post("/api/environmental", json={"payload": {"technology": "solar_pv", "capacity_kw": 10000}})
    assert env.status_code == 200 and env.json()["lifetime_gwp_tco2e"] > 0
    disp = c.post("/api/dispatch", json={"payload": {"technology": "solar_pv", "capacity_mw": 100,
                                                     "demand_mw": 50, "storage_mwh": 200, "storage_power_mw": 50}})
    assert disp.status_code == 200, disp.text[:200]
    fc = c.post("/api/forecast", json={"payload": {"series": [10, 11, 12, 13, 14, 15], "periods": 3}})
    assert fc.status_code == 200 and fc.json()["predictive_maintenance"] is None
    fc2 = c.post("/api/forecast", json={"payload": {"series": [10, 11, 12, 13, 14, 15], "periods": 3,
                                                    "age_years": 12}})
    assert fc2.status_code == 200 and fc2.json()["predictive_maintenance"] is not None
    cl = c.post("/api/climate", json={"payload": {"scenario": "SSP2-4.5", "annual_generation_mwh": 100000,
                                                   "annual_opex": 100000}})
    assert cl.status_code == 200 and cl.json()["scenario"] == "SSP2-4.5"
    mcda_r = c.post("/api/mcda", json={"payload": {"criteria_scores": {"A": {"econ": 90, "env": 50},
                                                                        "B": {"econ": 50, "env": 90}},
                                                    "weights": {"econ": 0.5, "env": 0.5}}})
    assert mcda_r.status_code == 200 and mcda_r.json()["ranking"]
    port = c.post("/api/portfolio", json={"payload": {"projects": [
        {"name": "a", "npv_usd": 100, "capex_usd": 50}, {"name": "b", "npv_usd": 150, "capex_usd": 90},
        {"name": "c", "npv_usd": 80, "capex_usd": 40}], "budget_usd": 100}})
    assert port.status_code == 200, port.text[:200]
    gis = c.post("/api/gis", json={"payload": {}})
    assert gis.status_code == 200 and gis.json()["connectors"]["nasa_power"]
    gis2 = c.post("/api/gis", json={"payload": {"name": "Site X", "lat": 52.1, "lon": 5.1, "resource": "wind"}})
    assert gis2.status_code == 200 and gis2.json()["geojson"]["features"]
    nar = c.post("/api/narrative", json={"payload": {"inputs": P, "params": {}}})
    assert nar.status_code == 200 and nar.json()["narrative"]


def test_calc_lcoe_valcoe_override_branches():
    bare = c.post("/api/valcoe", json={"payload": {"technology": "solar_pv"}})
    assert bare.status_code == 200 and bare.json()["valcoe_usd_mwh"] > 0
    full = c.post("/api/valcoe", json={"payload": {"technology": "solar_pv", "discount_rate": 0.05,
                                                    "capacity_factor": 0.2,
                                                    "energy_value_x": 55, "peaking_capex_kw": 700}})
    assert full.status_code == 200
    lcoe_full = c.post("/api/lcoe", json={"payload": {"technology": "onshore_wind", "discount_rate": 0.04,
                                                       "carbon_price_t": 30, "capex_kw": 900}})
    assert lcoe_full.status_code == 200 and lcoe_full.json()["lcoe_usd_mwh"] > 0


# ------------------------------------------------------------------ projects router branches
def test_projects_no_technology_branches_and_404s():
    pid = c.post("/api/projects", json={"name": "CovExt NoTech", "inputs": {"capacity_kw": 500}}).json()["id"]
    sc = c.post(f"/api/projects/{pid}/scenarios", json={"name": "bare", "inputs": {}})
    assert sc.status_code == 201 and sc.json()["indicators"] is None
    comp = c.get(f"/api/projects/{pid}/compare")
    assert comp.status_code == 200 and comp.json()["scenarios"][0]["indicators"] is None
    assert c.get("/api/projects/nope/compare").status_code == 404
    assert c.post("/api/projects/nope/scenarios", json={"name": "x", "inputs": P}).status_code == 404
    assert c.post("/api/projects/nope/approve", headers=MANAGER_H).status_code == 404
    audit = c.get("/api/audit?limit=3")
    assert audit.status_code == 200 and len(audit.json()["audit"]) <= 3
    outbox = c.get("/api/outbox?limit=3")
    assert outbox.status_code == 200 and "outbox" in outbox.json()


def test_admin_bypass_approve():
    pid = c.post("/api/projects", json={"name": "CovExt Admin", "inputs": P}).json()["id"]
    r = c.post(f"/api/projects/{pid}/approve", headers=ADMIN_H)
    assert r.status_code == 200 and r.json()["status"] == "approved"


# ------------------------------------------------------------------ reports router formats/blocks
def _project_with(inputs, name):
    r = c.post("/api/projects", json={"name": name, "inputs": inputs})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_report_all_formats_and_blocks():
    rich = {**P,
            "levelized_items": [{"metric_id": "lcoh_heat", "values": HEAT},
                                {"metric_id": "lcow", "values": LCOW},
                                {"metric_id": "lcoa", "values": LCOA},
                                {"metric_id": "nope", "values": {}}],
            "carrier_savings_items": [{"carrier_id": "air_compressed", "values": {}}]}
    pid = _project_with(rich, "CovExt Rich Report")
    html = c.post(f"/api/projects/{pid}/report?fmt=html")
    assert html.status_code == 200 and "Assumptions &amp; citations" in html.text
    for fmt in ("docx", "pdf"):
        r = c.post(f"/api/projects/{pid}/report?fmt={fmt}")
        assert r.status_code == 200 and len(r.content) > 1000, fmt
    assert c.post(f"/api/projects/{pid}/report?fmt=csv").status_code == 400
    assert c.post("/api/projects/nope/report?fmt=html").status_code == 404


def test_report_block_fallbacks():
    # Bad carrier items -> aggregation skipped (debug-log fallback branch)
    bad = {**P, "carrier_savings_items": [{"carrier_id": "nope", "values": {}}]}
    pid_bad = _project_with(bad, "CovExt BadCarrier")
    assert c.post(f"/api/projects/{pid_bad}/report?fmt=html").status_code == 200
    # Legacy carrier_savings dict (dict + non-dict values). API creation validates
    # carrier_savings objects by design, so seed the stored payload via repositories.
    from app import repositories
    # (non-dict carrier_savings values are rejected by build_cashflow before the
    # report block — that isinstance guard is defensive-only; dict rows here.)
    legacy = {**P, "carrier_savings": {"air_compressed": {"qty_saved": 5, "annual_money_saved": 100}}}
    pid_leg = repositories.create_project("CovExt Legacy", legacy, "analyst")
    assert isinstance(pid_leg, str) and pid_leg
    assert c.post(f"/api/projects/{pid_leg}/report?fmt=html").status_code == 200
    # Explicit-params project without technology (no citation row, no resolvable tech)
    bare = {"capex_usd_kw": 691, "capacity_factor": 0.174, "life_years": 25, "capacity_kw": 1000}
    pid_bare = _project_with(bare, "CovExt BareInputs")
    assert c.post(f"/api/projects/{pid_bare}/report?fmt=html").status_code == 200


# ------------------------------------------------------------------ system router branches
def test_system_modules_root_ready_and_me():
    mods = c.get("/api/modules")
    assert mods.status_code == 200 and mods.json()["count"] == len(mods.json()["modules"]) >= 10
    root = c.get("/")
    assert root.status_code == 200 and root.json()["service"] == "EEFA API"
    ready = c.get("/api/ready")
    assert ready.status_code == 200 and ready.json()["ready"] is True
    me = c.get("/api/me")
    assert me.status_code == 200 and me.json()["username"] == "analyst"


def test_system_ready_503_and_login_validation_envelope(monkeypatch):
    def _boom():
        raise RuntimeError("db down")
    monkeypatch.setattr("app.core.db.get_engine", _boom)
    assert c.get("/api/ready").status_code == 503
    bad_pw = c.post("/api/v1/auth/login", json={"username": "analyst", "password": "wrong"})
    assert bad_pw.status_code == 401
    # Missing fields -> RequestValidationError envelope with field_errors (errors.py)
    invalid = c.post("/api/v1/auth/login", json={})
    assert invalid.status_code == 422
    body = invalid.json()
    assert body["error"]["code"] == "validation_error" and body["error"]["field_errors"]


def test_auth_middleware_rejects_bad_and_invalid_claims_tokens():
    bad = c.get("/api/projects", headers={"Authorization": "Bearer not-a-real-token"})
    assert bad.status_code == 401
    from app.core.security import create_access_token
    forged = create_access_token("mallory", "superuser")  # role not in ROLES
    r = c.get("/api/projects", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401
    bare = TestClient(app, raise_server_exceptions=False)
    assert bare.get("/api/projects").status_code == 401  # no token at all


# ------------------------------------------------------------------ core/config branches
def test_config_database_url_variants(monkeypatch):
    from app.core.config import Settings
    assert Settings(_env_file=None, db="postgres://u:p@h:5432/db").database_url == \
        "postgresql+psycopg://u:p@h:5432/db"
    assert Settings(_env_file=None, db="sqlite:///x.db").database_url == "sqlite:///x.db"
    assert Settings(_env_file=None, db="plain/path.db").database_url == "sqlite:///plain/path.db"
    monkeypatch.setenv("EEFA_DB", "envfile.db")
    assert Settings(_env_file=None).database_url == "sqlite:///envfile.db"
    monkeypatch.delenv("EEFA_DB", raising=False)
    assert Settings(_env_file=None, db="").database_url.endswith("eefa.db")


def test_config_display_cors_and_secret_branches():
    from app.core.config import Settings
    s = Settings(_env_file=None, db="postgres://u:p@h:5432/db", cors_origins=" a ,,b, ")
    assert s.database_display == "postgresql+psycopg://***@h:5432/db"
    assert s.cors_origins_list == ["a", "b"]
    assert Settings(_env_file=None, jwt_secret="s3cr3t-value").effective_jwt_secret == "s3cr3t-value"
    assert Settings(_env_file=None, jwt_secret="").effective_jwt_secret == \
        "eefa-local-dev-secret-change-me-in-production"
    assert Settings(_env_file=None, db="sqlite:///x.db").database_display == "sqlite:///x.db"


def test_config_read_version_fallback(monkeypatch, tmp_path):
    import importlib.metadata
    from app.core import config as cfg
    monkeypatch.setattr(cfg, "_BACKEND_DIR", tmp_path / "nonexistent")
    try:
        expected = importlib.metadata.version("eefa-backend")
    except importlib.metadata.PackageNotFoundError:
        expected = "0.0.0"
    assert cfg.read_version() == expected


# ------------------------------------------------------------------ core/db branches
def test_db_session_rollback_and_rebuild_after_reset():
    from app.core import db as dbmod
    dbmod._ensure_initialized()
    dbmod._ensure_initialized()  # early-return branch
    dbmod.reset_engine_for_tests()  # dispose branch (engine exists)
    with pytest.raises(RuntimeError, match="boom"):
        with dbmod.session_scope() as s:
            assert s is not None  # factory rebuilt inside session_scope
            raise RuntimeError("boom")
    dbmod.init_db(seed=True)  # users exist -> continue branches
    dbmod.init_db(seed=False)  # seed early-return branch


def test_db_postgres_engine_branch(monkeypatch):
    from types import SimpleNamespace

    from app.core import db as dbmod
    with monkeypatch.context() as mp:
        mp.setattr(dbmod, "get_settings",
                   lambda: SimpleNamespace(database_url="postgresql+psycopg://u:p@localhost:5432/eefa"))
        dbmod.reset_engine_for_tests()
        eng = dbmod.get_engine()
        assert eng.dialect.name == "postgresql"
    # Settings patch undone; leave a working sqlite engine for the rest of the suite.
    dbmod.reset_engine_for_tests()
    assert dbmod.get_engine().dialect.name == "sqlite"
    dbmod._ensure_initialized()


def test_db_seed_env_password_override_and_restore(monkeypatch):
    from app.core import db as dbmod
    from app.core.models import User

    def _delete_analyst():
        with dbmod.session_scope() as s:
            s.query(User).filter_by(username="analyst").delete()

    _delete_analyst()
    try:
        monkeypatch.setenv("EEFA_SEED_ANALYST_PASSWORD", "reseeded-123")
        dbmod.init_db(seed=True)
        r = c.post("/api/v1/auth/login", json={"username": "analyst", "password": "reseeded-123"})
        assert r.status_code == 200, r.text
    finally:
        _delete_analyst()
        monkeypatch.delenv("EEFA_SEED_ANALYST_PASSWORD", raising=False)
        dbmod.init_db(seed=True)  # restored with the documented dev password
    r2 = c.post("/api/v1/auth/login", json={"username": "analyst", "password": "analyst123"})
    assert r2.status_code == 200, r2.text


# ------------------------------------------------------------------ core/errors + logging units
def test_error_body_request_id_paths():
    from types import SimpleNamespace

    from app.core.errors import error_body
    with_rid = SimpleNamespace(state=SimpleNamespace(request_id="rid-42"))
    assert error_body(400, "x", request=with_rid)["error"]["request_id"] == "rid-42"
    without_rid = SimpleNamespace(state=SimpleNamespace())
    body = error_body(418, "teapot", request=without_rid)
    assert body["error"]["code"] == "http_418" and body["error"]["message"] == "teapot"
    assert error_body(404, "gone")["error"]["code"] == "not_found"


def test_error_handlers_value_and_unhandled_on_mini_app():
    from fastapi import FastAPI

    from app.core.errors import register_error_handlers
    from app.core.logging import RequestIdMiddleware
    mini = FastAPI()
    register_error_handlers(mini)
    mini.add_middleware(RequestIdMiddleware)

    @mini.get("/ve")
    def _ve():
        raise ValueError("bad value")

    @mini.get("/ex")
    def _ex():
        raise RuntimeError("kaboom")

    mc = TestClient(mini, raise_server_exceptions=False)
    ve = mc.get("/ve")
    assert ve.status_code == 422 and ve.json()["error"]["code"] == "validation_error"
    assert mc.get("/ex").status_code == 500


def test_logging_formatter_exc_info_and_password_verify():
    import logging

    from app.core.logging import JsonFormatter
    from app.core.security import verify_password
    try:
        raise ValueError("formatter probe")
    except ValueError:
        record = logging.LogRecord("t", logging.ERROR, __file__, 1, "probe", (), sys.exc_info())
    out = JsonFormatter().format(record)
    assert '"error"' in out and "formatter probe" in out
    assert verify_password("anything", "garbage-stored-hash") is False


# ------------------------------------------------------------------ main lifespan
def test_main_lifespan_runs_with_and_without_worker(monkeypatch):
    import app.main as main_mod
    with TestClient(app) as live:
        assert live.get("/api/health").status_code == 200
    monkeypatch.setattr(main_mod.settings, "outbox_worker", True)
    with TestClient(app) as live2:
        assert live2.get("/api/health").status_code == 200
