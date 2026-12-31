"""Verify the modular structure (Sec 10): each package importable with its public API."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app.modules import MODULES, assumptions, valuation, finance, savings, carbon, risk, rov, environmental, operations, climate, decision, connectors, reporting

PKGS = [assumptions, valuation, finance, savings, carbon, risk, rov, environmental, operations, climate, decision, connectors, reporting]

def test_registry_covers_all_modules():
    assert len(MODULES) == 13
    for key, meta in MODULES.items():
        for fn in meta["api"]:
            pass
    # every declared API name exists on its package
    by_name = {p.__name__.split(".")[-1]: p for p in PKGS}
    for key, meta in MODULES.items():
        for fn in meta["api"]:
            assert hasattr(by_name[key], fn), f"{key}.{fn} missing"

def test_each_module_direct_call():
    assert valuation.lcoe_for_technology("solar_pv")["lcoe_usd_mwh"] > 0
    assert finance.npv(0.1, [-100, 110]) == pytest.approx(0.0)
    assert savings.carrier_savings({"water": 100}, {"water": 60}, {"water": 2})["water"]["qty_saved"] == 40
    assert carbon.carbon_credits(generation_mwh=1000, baseline_ef_t_mwh=0.5)["net_credits_tco2e"] > 0
    assert risk.sensitivity({"technology": "solar_pv", "capacity_kw": 1000}, {"capex_usd_kw": (-0.1, 0.1)})["tornado"]
    assert rov.rov_tree({"type": "terminal", "payoff": 5}, 0.0)["expanded_npv_usd"] == 5
    assert environmental.environmental(technology="solar_pv", capacity_kw=1000)["lifetime_gwp_tco2e"] > 0
    assert operations.holt_forecast([1, 2, 3], periods=2)["forecast"]
    assert climate.climate_resilience("SSP2-4.5", 1000, 100)["scenario"] == "SSP2-4.5"
    assert decision.mcda({"A": {"e": 80}}, {"e": 1})["ranking"][0]["alternative"] == "A"
    assert connectors.pvgis_url(52.1, 5.1).startswith("https://")
    assert assumptions.tech("solar_pv")["capex_kw"] == 691
    assert reporting.driver_narrative({"indicators": {"npv_usd": 1}}, {"tornado": []})
