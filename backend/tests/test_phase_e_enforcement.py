"""Phase E re-audit enforcement tests (defensibility close-out).

Failing-before evidence (probed live 2026-12-30 pre-fix):
- Secondary calc endpoints with an empty payload returned HTTP 500
  (KeyError/TypeError unhandled): /api/rov, /api/mcda, /api/portfolio,
  /api/forecast, /api/narrative, /api/environmental, /api/climate,
  /api/dispatch. After the fix they return the 422 validation envelope.
- `if False else` dead conditional in modules/rov.py chance-node EV.
- try/except NameError band-aid (`# noqa: F821`) for _last_draws_by in
  modules/finance/service.py (the debt loop always assigns draws_by).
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
_r = c.post("/api/v1/auth/login", json={"username": "analyst", "password": "analyst123"})
assert _r.status_code == 200, _r.text
c.headers.update({"Authorization": f"Bearer {_r.json()['access_token']}"})

SECONDARY_ENDPOINTS = ["/api/rov", "/api/mcda", "/api/portfolio", "/api/forecast",
                       "/api/narrative", "/api/environmental", "/api/climate", "/api/dispatch"]


@pytest.mark.parametrize("endpoint", SECONDARY_ENDPOINTS)
def test_secondary_calc_missing_required_keys_is_422_not_500(endpoint):
    r = c.post(endpoint, json={"payload": {}})
    assert r.status_code == 422, (endpoint, r.status_code, r.text[:200])
    assert r.json()["error"]["code"] == "validation_error"


def test_secondary_calc_unknown_kwarg_is_422():
    r = c.post("/api/environmental", json={"payload": {"technology": "solar_pv",
                                                       "capacity_kw": 100, "bogus_kwarg": 1}})
    assert r.status_code == 422, r.text[:200]


def test_secondary_calc_valid_payloads_still_200():
    assert c.post("/api/environmental",
                  json={"payload": {"technology": "solar_pv", "capacity_kw": 1000}}).status_code == 200
    assert c.post("/api/climate", json={"payload": {"scenario": "SSP2-4.5",
                                                    "annual_generation_mwh": 1000,
                                                    "annual_opex": 100}}).status_code == 200


# ------------------------------------------------------------------ D33 cleanups
def test_no_dead_if_false_else_in_rov_source():
    src = Path(__file__).resolve().parents[2] / "backend" / "app" / "modules" / "rov.py"
    assert "if False else" not in src.read_text(encoding="utf-8")


def test_no_nameerror_bandaid_in_finance_service():
    src = Path(__file__).resolve().parents[2] / "backend" / "app" / "modules" / "finance" / "service.py"
    text = src.read_text(encoding="utf-8")
    assert "# noqa: F821" not in text
    assert "except NameError" not in text


def test_no_placeholder_proj_cfs_pass_in_finance_service():
    src = Path(__file__).resolve().parents[2] / "backend" / "app" / "modules" / "finance" / "service.py"
    text = src.read_text(encoding="utf-8")
    assert "filled precisely in the project-series pass" not in text
    assert "base_idx = len(equity_cfs) - len(rows)" not in text


def test_rov_chance_ev_semantics_pinned():
    """Chance EV = probability-weighted child values (terminal cashflows are
    NPV'd at the terminal node); the removed dead branch never evaluated."""
    from app.modules.rov import rov_tree
    tree = {"type": "decision", "name": "pick", "children": [
        {"name": "gamble", "node": {"type": "chance", "name": "gamble", "children": [
            {"probability": 0.25, "node": {"type": "terminal", "payoff": 100000}},
            {"probability": 0.75, "node": {"type": "terminal", "payoff": 20000}}]}},
        {"name": "safe", "node": {"type": "terminal", "payoff": 30000}}]}
    r = rov_tree(tree, discount_rate=0.07, static_npv=30000)
    assert r["expanded_npv_usd"] == pytest.approx(0.25 * 100000 + 0.75 * 20000)
    assert r["optimal_first_choice"] == "gamble"
    # Terminal cashflows ARE discounted (npv at the terminal node).
    cf_tree = {"type": "terminal", "cashflows": [0, 110000]}
    assert rov_tree(cf_tree, discount_rate=0.10)["expanded_npv_usd"] == pytest.approx(100000)


def test_finance_no_construction_path_still_builds():
    """construction_years=0 / no-debt path exercises the former band-aid site."""
    from app import engine as eng
    cf = eng.build_cashflow({"technology": "solar_pv", "capacity_kw": 1000,
                             "electricity_price_usd_mwh": 80, "discount_rate": 0.07,
                             "debt_fraction": 0.0, "debt_tenor_years": 15})
    assert cf["indicators"]["npv_usd"] is not None
    golden = eng.build_cashflow({"technology": "solar_pv", "capacity_kw": 10000,
                                 "electricity_price_usd_mwh": 80, "discount_rate": 0.07,
                                 "debt_fraction": 0.6, "debt_rate": 0.05, "debt_tenor_years": 15})
    assert golden["indicators"]["npv_usd"] == pytest.approx(4444961.09, rel=1e-9)
