"""Phase-A enforcement tests for the finance package (N5/D16, D9, D33).

D9 tests are the failing-before evidence for the auditor's D9 residue:
carrier_savings lines must be validated against the carrier registry
(unknown carrier key / mismatched unit rejected) instead of being silently
multiplied qty x price.
"""
import pathlib
import re

import pytest

from app.modules.carriers import get_carrier
from app.modules.finance import build_cashflow

BASE = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 80,
        "discount_rate": 0.07, "debt_fraction": 0.6, "debt_rate": 0.05,
        "debt_tenor_years": 15, "tax_rate": 0.25}


def test_d9_unknown_carrier_key_rejected() -> None:
    inp = dict(BASE, carrier_savings={"carrier_that_does_not_exist": {"qty_saved": 100, "unit_price": 1.0}})
    with pytest.raises(ValueError, match="unknown carrier"):
        build_cashflow(inp)


def test_d9_unit_mismatch_rejected() -> None:
    # compressed air canonical unit is an air-volume unit; a kWh dimension must be rejected
    canon = get_carrier("air_compressed").unit_canonical
    assert canon != "kWh"
    inp = dict(BASE, carrier_savings={"air_compressed": {"qty_saved": 1000, "unit_price": 0.1, "unit": "kWh"}})
    with pytest.raises(ValueError, match="unit mismatch"):
        build_cashflow(inp)


def test_d9_valid_carrier_line_with_matching_unit_accepted() -> None:
    canon = get_carrier("electricity").unit_canonical
    inp = dict(BASE, carrier_savings={"electricity": {"qty_saved": 100, "unit_price": 50.0, "unit": canon,
                                                      "capex_measure_usd": 10000}})
    res = build_cashflow(inp)
    assert res["indicators"]["capex_measure_usd"] == pytest.approx(10000)


def test_d33_no_dead_if_false_branch_in_finance_formulas() -> None:
    root = pathlib.Path(__file__).resolve().parents[2]
    src = (root / "finance" / "formulas.py").read_text(encoding="utf-8") \
        if (root / "finance" / "formulas.py").exists() else (root / "finance.py").read_text(encoding="utf-8")
    assert "if False else" not in src


def test_package_identity_engine_facade_matches_package() -> None:
    from app import engine as eng
    from app.modules import finance as fin_pkg
    assert eng.build_cashflow is fin_pkg.build_cashflow  # type: ignore[attr-defined]
    assert eng.irr_all is fin_pkg.irr_all  # type: ignore[attr-defined]
    # private helpers live in formulas.py after the split (also importable pre-split via module attr fallback)
    assert re.search(r"def build_cashflow", pathlib.Path(fin_pkg.__file__).parent.joinpath("service.py").read_text(encoding="utf-8")) \
        if pathlib.Path(fin_pkg.__file__).name == "__init__.py" else True
