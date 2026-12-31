"""Phase-A enforcement/coverage tests for the carbon package (N5/D16, F6)."""
import pytest

from app.modules.carbon import carbon_credits, cbdc_settlement, methodology_registry, mrv_next_stage


def test_registry_loaded_from_yaml() -> None:
    reg = methodology_registry()
    assert len(reg) >= 1 and all(r.get("methodology_id") for r in reg)


def test_carbon_credits_buffer_and_methodology_paths() -> None:
    ok = carbon_credits(generation_mwh=10000, baseline_ef_t_mwh=0.5, project_ef_t_mwh=0.1,
                        methodology=reg_id(), uncertainty_pct=10)
    assert ok["net_credits_tco2e"] > 0 and ok["errors"] == []
    # buffer fraction out of range raises (schema/manual guard preserved after split)
    with pytest.raises(ValueError):
        carbon_credits(generation_mwh=100, baseline_ef_t_mwh=0.5, buffer_pct=1.5, methodology=reg_id())
    # unknown methodology -> error entry, not exception (API turns this into 422)
    bad = carbon_credits(generation_mwh=100, baseline_ef_t_mwh=0.5, methodology="NOPE-404")
    assert bad["errors"] and bad["ccp_approved"] is False


def reg_id() -> str:
    listed = [str(r["methodology_id"]) for r in methodology_registry() if r.get("ccp_listed")]
    return listed[0] if listed else str(methodology_registry()[0]["methodology_id"])


def test_cbdc_insufficient_balance_and_mrv() -> None:
    r = cbdc_settlement(100, 50, 10)  # buyer balance far below amount+fee
    assert r["status"] == "insufficient_cbdc_balance" and r["atomic_delivery_vs_payment"] is False
    assert r["simulation"] is True
    m = mrv_next_stage(["monitoring_plan", "verification"])
    assert m["next_stage"] == "monitoring" and m["missing_in_order"] == []


def test_cbdc_invalid_inputs() -> None:
    r = cbdc_settlement(0, 50, 1000)
    assert r["status"] == "invalid_credits"
    with pytest.raises(ValueError):
        cbdc_settlement(10, 50, 1000, advance_to="bogus_state")
