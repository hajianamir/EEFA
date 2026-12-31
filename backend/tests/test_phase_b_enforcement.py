"""Phase-B enforcement tests (auditor Phase B: D20/D21 residuals, F2/F3/F4/F5).

Failing-before evidence (pre-fix behaviour):
- F4: carrier aggregate endpoint records the raw X-Actor header as audit actor.
- F3: /api/monte-carlo silently drops the correlations parameter.
- F5/D20: /api/lcoe defaults technology=solar_pv and ignores typo keys (200).
- check_wired: module absent pre-fix.
"""
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
os.environ.setdefault("EEFA_OUTBOX_WORKER", "0")
os.environ.setdefault("EEFA_JWT_SECRET", "eefa-test-secret-never-in-production-0123456789")
os.environ.setdefault("EEFA_DB", tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

ELEC_ITEM = {"carrier_id": "electricity",
             "values": {"baseline_consumption_value": 10000, "project_consumption_value": 7000,
                        "tariff_year1": 80, "baseline_loss_rate": 0.07, "project_loss_rate": 0.05}}


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def analyst_headers(client):
    r = client.post("/api/v1/auth/login", json={"username": "analyst", "password": "analyst123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_d19_actor_header_spoof_not_in_audit(client, analyst_headers):
    # Invariant (regression guard): even though routes still accept x-actor
    # headers pre-refactor, the audit actor must be the JWT user. The
    # repository layer enforces this today (repositories._actor); Phase B
    # removes the dead header params so the invariant is structural.
    hdrs = dict(analyst_headers, **{"x-actor": "manager", "x-user-role": "manager"})
    r = client.post("/api/v1/savings/aggregate", json={"items": [ELEC_ITEM], "carbon_price_usd_t": 50}, headers=hdrs)
    assert r.status_code == 200, r.text
    audit = client.get("/api/v1/audit?limit=10", headers=analyst_headers).json()["audit"]
    agg_rows = [a for a in audit if a.get("action") == "savings_aggregate"]
    assert agg_rows, "no savings_aggregate audit row found"
    assert agg_rows[0]["actor"] == "analyst", f"audit actor spoofed via header: {agg_rows[0]['actor']}"


def test_d13_api_correlations_forwarded(client, analyst_headers):
    body = {"payload": {
        "inputs": {"technology": "solar_pv", "capacity_kw": 1000, "electricity_price_usd_mwh": 80,
                   "discount_rate": 0.07, "tax_rate": 0.0},
        "distributions": {"capex_usd_kw": {"dist": "normal", "mean": 691, "std": 50},
                          "electricity_price_usd_mwh": {"dist": "normal", "mean": 80, "std": 5}},
        "n": 6, "seed": 3,
        "correlations": {"capex_usd_kw|electricity_price_usd_mwh": 0.9}}}
    r = client.post("/api/monte-carlo", json=body, headers=analyst_headers)
    assert r.status_code == 200, r.text
    used = r.json().get("correlations_used")
    assert used == {"capex_usd_kw|electricity_price_usd_mwh": pytest.approx(0.9)}, used


def test_d11_lcoe_requires_technology(client, analyst_headers):
    r = client.post("/api/lcoe", json={"payload": {"discount_rate": 0.07}}, headers=analyst_headers)
    assert r.status_code == 422, r.text


def test_d20_lcoe_unknown_key_rejected(client, analyst_headers):
    r = client.post("/api/lcoe", json={"payload": {"technology": "solar_pv", "bogus_typo_key": 3}},
                    headers=analyst_headers)
    assert r.status_code == 422, r.text


def test_d20_cashflow_typo_rejected(client, analyst_headers):
    r = client.post("/api/cashflow", json={"payload": {"technology": "solar_pv", "capex_usd_per_kw_typo": 5}},
                    headers=analyst_headers)
    assert r.status_code == 422, r.text


def test_d20_carbon_typo_rejected(client, analyst_headers):
    r = client.post("/api/carbon", json={"payload": {"generation_mwh": 100, "baseline_ef_t_mwh": 0.5,
                                                      "bogus_typo_key": 1}}, headers=analyst_headers)
    assert r.status_code == 422, r.text


def test_wired_checker_detects_orphan(tmp_path):
    pkg = tmp_path / "app"
    (pkg / "sub").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "main.py").write_text("from . import used\n")
    (pkg / "used.py").write_text("X = 1\n")
    (pkg / "orphan.py").write_text("Y = 2\n")
    (pkg / "sub" / "__init__.py").write_text("")
    (pkg / "sub" / "deep.py").write_text("Z = 3\n")
    sys.path.insert(0, str(tmp_path))
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
    try:
        from scripts.check_wired import find_unreachable
        unreachable = find_unreachable(tmp_path / "app", entries={"app.main"})
    finally:
        sys.path.remove(str(tmp_path))
    assert "app.orphan" in unreachable
    assert "app.used" not in unreachable
