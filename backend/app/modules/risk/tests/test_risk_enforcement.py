"""Phase-A enforcement/coverage tests for the risk package (N5/D16, F6)."""
import pytest

from app.modules.risk import driver_analysis, monte_carlo, sensitivity, two_way_sensitivity

BASE = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 80,
        "discount_rate": 0.07, "debt_fraction": 0.6, "debt_rate": 0.05, "debt_tenor_years": 15, "tax_rate": 0.25}


def test_monte_carlo_triangular_and_uniform_seeded() -> None:
    dists = {"capacity_factor": {"dist": "triangular", "min": 0.15, "max": 0.25, "mode": 0.2},
             "electricity_price_usd_mwh": {"dist": "uniform", "min": 60, "max": 100}}
    a = monte_carlo(BASE, dists, n=24, seed=7)
    b = monte_carlo(BASE, dists, n=24, seed=7)
    assert a["npv_samples"] == b["npv_samples"]  # seeded reproducibility
    assert a["distributions"]["npv_usd"]["n"] == 24


def test_monte_carlo_guards() -> None:
    with pytest.raises(ValueError, match="requires mean > 0"):
        monte_carlo(BASE, {"capex_usd_kw": {"dist": "lognormal", "mean": 0, "sigma": 0.2}}, n=5)
    with pytest.raises(ValueError, match="Unknown distribution"):
        monte_carlo(BASE, {"capex_usd_kw": {"dist": "cauchy", "mean": 1}}, n=5)
    with pytest.raises(ValueError, match="not positive semidefinite"):
        monte_carlo(BASE, {"capex_usd_kw": {"dist": "normal", "mean": 691},
                           "electricity_price_usd_mwh": {"dist": "normal", "mean": 70}},
                    n=5, correlations=[[1.0, 2.0], [2.0, 1.0]])
    with pytest.raises(ValueError, match="must be in \\[-1,1\\]"):
        monte_carlo(BASE, {"capex_usd_kw": {"dist": "normal", "mean": 691},
                           "electricity_price_usd_mwh": {"dist": "normal", "mean": 70}},
                    n=5, correlations={"capex_usd_kw|electricity_price_usd_mwh": 1.5})
    with pytest.raises(ValueError, match="sample size"):
        monte_carlo(BASE, {"capex_usd_kw": {"dist": "normal", "mean": 691}}, n=0)


def test_sensitivity_and_drivers_guards_and_two_way() -> None:
    s = sensitivity(BASE, {"capex_usd_kw": (-0.1, 0.1)}, metric="npv_usd")
    assert s["tornado"] and s["effective_base"]["capex_usd_kw"] > 0
    with pytest.raises(ValueError, match="must be numeric"):
        sensitivity(dict(BASE, capex_usd_kw="high"), {"capex_usd_kw": (-0.1, 0.1)})
    tw = two_way_sensitivity(BASE, "capex_usd_kw", "electricity_price_usd_mwh", [-0.1, 0.1], [0.0, 0.1])
    assert len(tw["grid"]) == 2 and len(tw["grid"][0]) == 2
    d = driver_analysis(BASE, {"capex_usd_kw": (-0.1, 0.1)})
    assert d["drivers"][0]["parameter"] == "capex_usd_kw"
