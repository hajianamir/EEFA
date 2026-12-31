from pathlib import Path
import sys, os, tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
os.environ["EEFA_DB"] = tempfile.mktemp(suffix=".db")
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)

def _login(username, password):
    r = c.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

ANALYST_H = _login("analyst", "analyst123")
MANAGER_H = _login("manager", "manager123")
REVIEWER_H = _login("reviewer", "reviewer123")
c.headers.update(ANALYST_H)  # default identity; role headers below are ignored (D19)
P = {"technology":"solar_pv","capacity_kw":10000,"electricity_price_usd_mwh":80,"discount_rate":0.07,
     "debt_fraction":0.6,"debt_rate":0.05,"debt_tenor_years":15}

def test_health_and_techs():
    assert c.get("/api/health").json()["status"] == "ok"
    assert "solar_pv" in c.get("/api/technologies").json()["technologies"]

def test_calculations_endpoints():
    assert c.post("/api/lcoe", json={"payload":{"technology":"onshore_wind"}}).json()["lcoe_usd_mwh"] > 0
    assert c.post("/api/cashflow", json={"payload":P}).json()["indicators"]["npv_usd"] > 0
    assert c.post("/api/valcoe", json={"payload":{"technology":"solar_pv"}}).json()["valcoe_usd_mwh"] > 0
    assert c.post("/api/lcos", json={"payload":{"capex_kwh":300}}).json()["lcos_usd_mwh"] > 0
    bad = c.post("/api/carbon", json={"payload":{"generation_mwh":1000,"baseline_ef_t_mwh":0.5,"methodology":"NOPE","removal_type":"nature-based","direct_measurement":False}})
    assert bad.status_code == 422

def test_project_report_flow_and_roles():
    r = c.post("/api/projects", json={"name":"Demo Solar","inputs":P}, headers={"x-user-role":"analyst","x-actor":"alice"})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert c.post(f"/api/projects/{pid}/scenarios", json={"name":"Low price","inputs":{**P,"electricity_price_usd_mwh":55}}, headers={"x-user-role":"analyst"}).status_code == 201
    comp = c.get(f"/api/projects/{pid}/compare").json()
    assert len(comp["scenarios"]) == 2
    assert c.post(f"/api/projects/{pid}/approve", headers={"x-user-role":"analyst"}).status_code == 403  # manager only
    assert c.post(f"/api/projects/{pid}/approve", headers={**MANAGER_H, "x-actor":"boss"}).json()["status"] == "approved"
    rep = c.post(f"/api/projects/{pid}/report?fmt=xlsx", headers=REVIEWER_H)
    assert rep.status_code == 200 and len(rep.content) > 1000
    assert c.get("/api/audit").json()["audit"]
