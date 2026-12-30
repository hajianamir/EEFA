"""Phase-A enforcement/coverage tests for the valuation package (N5/D16, F6)."""
import pytest

from app.modules.valuation import capacity_value_mwh, firm_lcoe, lcoe, lcos, valcoe


def test_capacity_value_guards() -> None:
    with pytest.raises(ValueError):
        capacity_value_mwh(0.5, 50, 0.0)
    with pytest.raises(ValueError):
        capacity_value_mwh(0.5, 50, 1.5)
    assert capacity_value_mwh(0.5, 50, 0.5) == pytest.approx(0.5 * 50 / (0.5 * 8.76))


def test_lcoe_input_guards() -> None:
    with pytest.raises(ValueError):
        lcoe(capex_kw=100, cf=0.0)
    with pytest.raises(ValueError):
        lcoe(capex_kw=100, cf=1.2)
    with pytest.raises(ValueError):
        lcoe(capex_kw=-5, cf=0.3)
    with pytest.raises(ValueError):
        lcoe(capex_kw=100, cf=0.3, life=0)
    with pytest.raises(ValueError):
        lcoe(capex_kw=100, cf=0.3, discount_rate=-1.0)
    with pytest.raises(ValueError):
        lcoe(capex_kw=100, cf=0.3, capacity_kw=0)


def test_lcos_guards() -> None:
    with pytest.raises(ValueError):
        lcos(capex_kwh=-1)
    with pytest.raises(ValueError):
        lcos(capex_kwh=100, cycles_per_year=0)
    with pytest.raises(ValueError):
        lcos(capex_kwh=100, depth_of_discharge=0)
    with pytest.raises(ValueError):
        lcos(capex_kwh=100, round_trip_efficiency=1.5)
    with pytest.raises(ValueError):
        lcos(capex_kwh=100, life=0)
    with pytest.raises(ValueError):
        lcos(capex_kwh=100, degradation_pct_yr=1.0)
    with pytest.raises(ValueError):
        lcos(capex_kwh=100, replacement_year=99)
    r = lcos(capex_kwh=150, cycles_per_year=250, degradation_pct_yr=0.02, replacement_year=8, replacement_cost_usd_kwh=90)
    assert r["lcos_usd_mwh"] > 0 and r["replacement"]["year"] == 8


def test_valcoe_from_system_values_is_standards_path() -> None:
    v = valcoe(50, energy_value_x=60, energy_value_system=70, capacity_credit_x=0.1, capacity_credit_system=0.5,
               capacity_price_kw_yr=50, cf=0.25, flexibility_value_x_usd_mwh=2.0, flexibility_value_system_usd_mwh=5.0)
    assert v["method"] == "iea_valcoe_from_system_values"
    assert v["standards_claim"]
    assert v["flexibility_adjustment"] == pytest.approx(3.0)


def test_firm_lcoe_firming_model_and_guards() -> None:
    r = firm_lcoe(50, firm_energy_mwh_yr=100000, base_generation_mwh_yr=90000, residual_deficit_mwh_yr=20000,
                  storage_capex_kwh=120, storage_cycles_per_year=250, round_trip_efficiency=0.85)
    assert r["method"] == "simplified_firming_model" and r["standards_claim"] is None
    assert r["firm_lcoe_usd_mwh"] > 50  # firming adds cost over base energy
    with pytest.raises(ValueError):
        firm_lcoe(50, round_trip_efficiency=0)
    with pytest.raises(ValueError):
        firm_lcoe(50, firm_energy_mwh_yr=0, residual_deficit_mwh_yr=10, storage_capex_kwh=100)
