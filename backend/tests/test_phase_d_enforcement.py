"""Phase-D enforcement tests (auditor Phase D: F6 coverage bar, D32 gate parsing).

Failing-before evidence:
- F6: scripts/check_coverage.py exits 1 on the pre-fix suite
  (levelized branches 60.2% < 75%, savings 62.5% < 75%). The formula/service
  branch tests below lift both packages over the bar; several assert the
  previously-unreached guard/error branches directly.
- D32: check_compliance.compliance_report_refs did not exist; the gate could
  not detect phantom test references in COMPLIANCE_REPORT.md.
"""
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
os.environ.setdefault("EEFA_DB", tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import pytest  # noqa: E402

from app.modules.assumptions import tech  # noqa: E402
from app.modules.levelized import get_metric  # noqa: E402
from app.modules.levelized.formulas.common import crf  # noqa: E402
from app.modules.levelized.formulas.lcoa import lcoa_value  # noqa: E402
from app.modules.levelized.formulas.lcof import allocate_joint_costs, lcof_value  # noqa: E402
from app.modules.levelized.formulas.lcoh_h2 import crf_lcoh_h2, stack_replacement_annual  # noqa: E402
from app.modules.levelized.formulas.lcoh_heat import crf_lcoh_heat, task54_lcoh  # noqa: E402
from app.modules.levelized.formulas.lcoex import (  # noqa: E402
    CHEMICAL_EXERGY_KWH_PER_KG,
    carnot_factor,
    exergy_factor,
    lcoex_chain,
    lcoex_from_energy_cost,
)
from app.modules.levelized.formulas.lcow import lcow_crf, lcow_npc  # noqa: E402

ELEC_VALUES = {"baseline_consumption_value": 10000, "project_consumption_value": 7000,
               "tariff_year1": 80, "baseline_loss_rate": 0.07, "project_loss_rate": 0.05}


# ---------------------------------------------------------------- CRF/common
def test_crf_zero_rate_is_straight_line():
    assert crf(0.0, 10) == pytest.approx(0.1)


def test_crf_nonpositive_life_raises():
    with pytest.raises(ValueError, match="life must be positive"):
        crf(0.05, 0)


# --------------------------------------------------------------------- LCOA
def test_lcoa_value_hand_total():
    v, trace = lcoa_value(1_000_000, 50_000, 200_000, 10_000, 30_000, 0, 0, 0, 0.07, 20, 100_000)
    expected = (crf(0.07, 20) * 1_000_000 + 50_000 + 200_000 + 10_000 + 30_000) / 100_000
    assert v == pytest.approx(expected)
    assert trace["annualized_capex_usd"] == pytest.approx(crf(0.07, 20) * 1_000_000)


def test_lcoa_value_zero_production_raises():
    with pytest.raises(ValueError, match="ammonia production must be positive"):
        lcoa_value(1_000_000, 0, 0, 0, 0, 0, 0, 0, 0.07, 20, 0)


# --------------------------------------------------------------------- LCOF
def test_allocate_joint_costs_shares_sum_to_joint():
    out = allocate_joint_costs(1000.0, {"a": 0.25, "b": 0.75})
    assert out == {"a": 250.0, "b": 750.0}
    assert sum(out.values()) == pytest.approx(1000.0)


def test_allocate_joint_costs_zero_total_raises():
    with pytest.raises(ValueError, match="positive total"):
        allocate_joint_costs(1000.0, {"a": 0.0})


def test_allocate_joint_costs_bad_sum_raises():
    with pytest.raises(ValueError, match="must sum to 1.0"):
        allocate_joint_costs(1000.0, {"a": 0.5, "b": 0.4})


def test_lcof_value_direct_mode():
    v, trace = lcof_value(1_000_000, 50_000, 100_000, 0.07, 20, 1_000_000, 33.3)
    mwh = 1_000_000 * 33.3 / 3600.0
    assert v == pytest.approx((crf(0.07, 20) * 1_000_000 + 150_000) / mwh)
    assert trace["annual_mwh_lhv"] == pytest.approx(mwh)


def test_lcof_value_joint_allocation_mode():
    v, trace = lcof_value(999_000, 0, 100_000, 0.07, 20, 1_000_000, 33.3,
                          product_share=0.5, joint_annual_usd=200_000)
    mwh = 1_000_000 * 33.3 / 3600.0
    assert v == pytest.approx((100_000 + 50_000) / mwh)
    assert trace["joint_annual_usd"] == 200_000
    assert trace["allocated_joint_usd"] == pytest.approx(100_000)


def test_lcof_value_zero_output_raises():
    with pytest.raises(ValueError, match="energy output must be positive"):
        lcof_value(1_000_000, 0, 0, 0.07, 20, 0, 33.3)


# ------------------------------------------------------------------ LCOH-H2
def test_stack_replacement_schedule_and_pv():
    annual, trace = stack_replacement_annual(1_000_000, 0.2, 5, 20, 0.07)
    assert trace["replacement_years"] == [5, 10, 15]
    pv = 200_000 * (1.07 ** -5 + 1.07 ** -10 + 1.07 ** -15)
    assert annual == pytest.approx(crf(0.07, 20) * pv)


def test_stack_replacement_interval_beyond_lifetime_is_zero():
    annual, trace = stack_replacement_annual(1_000_000, 0.2, 25, 20, 0.07)
    assert annual == 0.0
    assert trace["replacement_years"] == []


def test_crf_lcoh_h2_zero_output_raises():
    with pytest.raises(ValueError, match="hydrogen output must be positive"):
        crf_lcoh_h2(1_000_000, 0, 0, 0, 0, 0, 0, 0, 0.07, 20, 0)


# ----------------------------------------------------------------- LCOH-heat
def test_task54_zero_heat_denominator_raises():
    with pytest.raises(ValueError, match="discounted heat output must be positive"):
        task54_lcoh(1_000_000, 0, 50_000, 0.0, 0, 0, 0, 0.0, 0.07, 20)


def test_crf_lcoh_heat_zero_output_raises():
    with pytest.raises(ValueError, match="annual heat output must be positive"):
        crf_lcoh_heat(1_000_000, 0, 0, 0, 0, 0.07, 20, 0)


# --------------------------------------------------------------------- LCOW
def test_lcow_crf_value_and_zero_guard():
    v, _ = lcow_crf(1_000_000, 200_000, 0.07, 20, 730_000)
    assert v == pytest.approx((crf(0.07, 20) * 1_000_000 + 200_000) / 730_000)
    with pytest.raises(ValueError, match="product water must be positive"):
        lcow_crf(1_000_000, 200_000, 0.07, 20, 0)


def test_lcow_npc_zero_guard():
    with pytest.raises(ValueError, match="product water must be positive"):
        lcow_npc(1_000_000, 200_000, 10_000, 0.02, 0.07, 20, 0)


# -------------------------------------------------------------------- LCOEx
def test_szargut_anchors():
    # Kocher et al. 2026 / Szargut 1988 Model II anchors (kWh/kg).
    assert CHEMICAL_EXERGY_KWH_PER_KG["hydrogen"] == pytest.approx(32.532, rel=1e-3)
    assert CHEMICAL_EXERGY_KWH_PER_KG["methane"] == pytest.approx(14.40, rel=1e-3)
    assert CHEMICAL_EXERGY_KWH_PER_KG["ammonia"] == pytest.approx(5.511, rel=1e-3)


def test_carnot_factor_value_and_guards():
    assert carnot_factor(373.15, 298.15) == pytest.approx(1 - 298.15 / 373.15)
    with pytest.raises(ValueError, match="must be positive"):
        carnot_factor(0, 298.15)
    with pytest.raises(ValueError, match="below reference"):
        carnot_factor(250.0, 298.15)


def test_exergy_factor_work_heat_and_guards():
    assert exergy_factor("electricity_work") == 1.0
    assert exergy_factor("heat", t_out_k=373.15) == pytest.approx(carnot_factor(373.15, 298.15))
    with pytest.raises(ValueError, match="T_out is required"):
        exergy_factor("heat")
    with pytest.raises(ValueError, match="unknown output_type"):
        exergy_factor("bogus_type")


def test_exergy_factor_fuel_paths():
    h2 = CHEMICAL_EXERGY_KWH_PER_KG["hydrogen"]
    assert exergy_factor("fuel_chemical", substance="hydrogen") == pytest.approx(h2)
    assert exergy_factor("fuel_chemical", substance="hydrogen", lhv_kwh_per_kg=33.33) == pytest.approx(h2 / 33.33)
    with pytest.raises(ValueError, match="unknown substance"):
        exergy_factor("fuel_chemical", substance="bogus")
    with pytest.raises(ValueError, match="unknown substance"):
        exergy_factor("fuel_chemical")
    assert exergy_factor("water_separation") == pytest.approx(0.0139, abs=1e-3)


def test_lcoex_from_energy_cost_and_guard():
    assert lcoex_from_energy_cost(50.0, 0.5) == pytest.approx(100.0)
    with pytest.raises(ValueError, match="exergy factor must be positive"):
        lcoex_from_energy_cost(50.0, 0.0)


def test_lcoex_chain_identity_and_guards():
    v, trace = lcoex_chain(0.08, 0.4, 1_000_000, 50_000, 0.07, 20, 1e8)
    # Level OPEX identity: system term == (CRF*CAPEX + OPEX)/Ex_out (Kocher form).
    assert trace["system_term"] == pytest.approx((crf(0.07, 20) * 1_000_000 + 50_000) / 1e8)
    assert v == pytest.approx(0.08 / 0.4 + trace["system_term"])
    with pytest.raises(ValueError, match="exergetic efficiency"):
        lcoex_chain(0.08, 0.0, 1_000_000, 50_000, 0.07, 20, 1e8)
    with pytest.raises(ValueError, match="exergy output must be positive"):
        lcoex_chain(0.08, 0.4, 1_000_000, 50_000, 0.07, 20, 0)


# --------------------------------------------------------- levelized base.py
def test_lcoa_preset_applied_in_merged_values():
    m = get_metric("lcoa")
    out = m.merged_values({"pathway": "green_soec"})
    assert out["efficiency_lhv"] == 0.80
    assert out["emission_intensity_kg_per_t"] == 50


def test_lcoa_validate_unknown_pathway_error():
    m = get_metric("lcoa")
    errors, _ = m.validate({"pathway": "bogus_pathway"})
    assert any("Unknown pathway" in e for e in errors), errors


def test_lcoa_validate_range_warning():
    m = get_metric("lcoa")
    _, warnings = m.validate({"pathway": "green_pem", "operating_hours_yr": 100,
                              "h2_source": "purchased", "capacity_t_per_day": 100})
    assert any("outside published range" in w for w in warnings), warnings


# --------------------------------------------------------------- assumptions
def test_tech_unknown_key_raises():
    with pytest.raises(KeyError, match="Unknown technology"):
        tech("bogus_technology_xyz")


# ------------------------------------------------------------------ savings
def test_savings_duplicate_carrier_items_merge():
    from app.modules.savings import aggregate_savings

    from app.modules.carriers import get_carrier
    r1 = get_carrier("electricity").calculate(dict(ELEC_VALUES))
    agg = aggregate_savings([
        {"carrier_id": "electricity", "values": dict(ELEC_VALUES)},
        {"carrier_id": "electricity", "values": dict(ELEC_VALUES)},
    ])
    line = agg["finance_ready_carrier_savings"]["electricity"]
    assert line["annual_money_saved"] == pytest.approx(2 * r1["year1_savings_usd"])
    assert line["qty_saved"] == pytest.approx(2 * line["qty_saved"] / 2)  # merged, positive
    assert line["unit_price"] == pytest.approx(line["annual_money_saved"] / line["qty_saved"])


def test_savings_merge_driver_mismatch_raises(monkeypatch):
    import app.modules.savings as savings_mod
    from app.modules.carriers import get_carrier

    base_result = get_carrier("electricity").calculate(dict(ELEC_VALUES))

    class Stub:
        def __init__(self, driver: str) -> None:
            self._driver = driver

        def calculate(self, v):
            r = dict(base_result)
            r["driver_saved"] = {"driver": self._driver, "quantity": 100.0, "unit": "kWh"}
            return r

    seq = iter([Stub("energy_kwh"), Stub("other_driver")])
    monkeypatch.setattr(savings_mod, "get_carrier", lambda cid: next(seq))
    with pytest.raises(ValueError, match="Cannot merge"):
        savings_mod.aggregate_savings([
            {"carrier_id": "electricity", "values": dict(ELEC_VALUES)},
            {"carrier_id": "electricity", "values": dict(ELEC_VALUES)},
        ])


# ------------------------------------------------------------- D32 gate refs
def test_d32_gate_rejects_phantom_test_reference():
    from check_compliance import compliance_report_refs

    fixture = "# fake report\n\n| # | Criterion | Evidence |\n| 1 | x | `test_phantom_xyz_never_defined` |\n"
    missing = compliance_report_refs(fixture)
    assert missing == ["test_phantom_xyz_never_defined"]


def test_d32_gate_accepts_real_references():
    from pathlib import Path

    from check_compliance import compliance_report_refs

    report = (Path(__file__).resolve().parents[2] / "docs" / "COMPLIANCE_REPORT.md").read_text(encoding="utf-8")
    missing = compliance_report_refs(report)
    assert missing == [], f"phantom refs in COMPLIANCE_REPORT.md: {missing}"


# --------------------------------------------------------------------- D29
def test_d29_citations_parity_with_yaml():
    """Code CITATIONS == YAML registry citations (drift fails here)."""
    import yaml

    from app.modules.assumptions import CITATIONS

    doc = yaml.safe_load(open(Path(__file__).resolve().parents[2] / "docs/assumptions/assumptions.yaml", encoding="utf-8"))
    yaml_cits = {e["key"]: {k: str(v) for k, v in e["citation"].items()} for e in doc["technologies"]}
    assert CITATIONS == yaml_cits


def test_d29_assumptions_api_serves_citations():
    from fastapi.testclient import TestClient

    from app.main import app
    from app.modules.assumptions import ASSUMPTION_VERSION, CITATIONS

    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"username": "analyst", "password": "analyst123"})
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    r = client.get("/api/assumptions", headers=headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["version"] == ASSUMPTION_VERSION
    solar = body["technologies"]["solar_pv"]
    assert solar["citation"] == CITATIONS["solar_pv"]
    for field in ("standard", "edition", "locator", "retrieved", "verification_status"):
        assert solar["citation"][field], field
    assert set(body["technologies"]) == set(CITATIONS)


def test_d29_report_html_has_citation_appendix_not_raw_json():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"username": "analyst", "password": "analyst123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    golden = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 80,
              "discount_rate": 0.07, "debt_fraction": 0.6, "debt_rate": 0.05, "debt_tenor_years": 15}
    created = client.post("/api/v1/projects", json={"name": "Citation Demo", "inputs": golden}, headers=headers)
    assert created.status_code == 201, created.text
    pid = created.json()["id"]
    rep = client.post(f"/api/v1/projects/{pid}/report?fmt=html", headers=headers)
    assert rep.status_code == 200, rep.text
    body = rep.text
    assert "Assumptions &amp; citations" in body
    assert "Assumption registry version:" in body
    assert "Citation:" in body
    assert '"capacity_kw":' not in body  # no raw inputs JSON dump anymore
