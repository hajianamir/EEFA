"""Module: carbon. Carbon Module + ICVCM CCP + MRV + CBDC Settlement (Sec 5.3).
Public API is importable from app.modules.carbon; cross-module calls use public functions only.
"""
from __future__ import annotations
import hashlib
from typing import Any

CCP_APPROVED_METHODOLOGIES = {
 "VMR0017":"Verra VCS Grid-connected renewable electricity (CCP-approved 2026)",
 "VM0047":"Verra ARR (CCP-approved)", "VM0044":"Verra Biochar (CCP-approved)",
 "VM0045":"Verra Improved Forest Management (CCP-approved)",
 "ACM0001":"Landfill gas flaring/use (CCP-approved)", "ACM0008":"Coal mine methane (CCP-approved)",
 "VM0050":"Verra cookstoves (CCP-approved)", "VM0052":"Verra coal transition (CCP-approved 2026)",
 "GS-RECH":"Gold Standard Reduced Emissions from Cooking and Heating (CCP-approved 2026)",
 "GS-MECD":"Gold Standard cookstoves (CCP-approved 2026)", "GS-JUST":"Gold Standard JUST fossil generator replacement (CCP-approved 2026)",
}
def carbon_credits(*, generation_mwh, baseline_ef_t_mwh, project_ef_t_mwh=0.0, leakage_t=0.0, additionality=True,
                   uncertainty_pct=0.0, buffer_pct=0.05, methodology="VMR0017", removal_type="reduction",
                   direct_measurement=True, removal_t=0.0) -> dict[str, Any]:
    errors, warnings = [], []
    if methodology not in CCP_APPROVED_METHODOLOGIES:
        errors.append(f"Methodology '{methodology}' is not ICVCM CCP-approved. Approved: {sorted(CCP_APPROVED_METHODOLOGIES)}")
    if removal_type in ("daccu", "nature-based", "removal") and not direct_measurement:
        errors.append("Direct measurement is required for DACCU and nature-based removals (Verra/Gold Standard).")
    if not additionality: warnings.append("Additionality not demonstrated: credits would not be CCP-eligible.")
    gross = generation_mwh * (baseline_ef_t_mwh - project_ef_t_mwh) - leakage_t + removal_t
    after_unc = gross * (1 - uncertainty_pct/100.0) if uncertainty_pct <= 30 else gross * 0.70
    net = after_unc * (1 - buffer_pct) if additionality else 0.0
    return {"gross_tco2e": gross, "net_credits_tco2e": max(0.0, net), "uncertainty_deduction_pct": uncertainty_pct,
            "buffer_pct": buffer_pct, "ccp_approved": methodology in CCP_APPROVED_METHODOLOGIES, "additional": additionality,
            "errors": errors, "warnings": warnings, "methodology": methodology,
            "methodology_title": CCP_APPROVED_METHODOLOGIES.get(methodology)}

def cbdc_settlement(credits_t, price_usd_t, buyer_cbdc_balance, seller="project", buyer="buyer", fee_pct=0.001) -> dict[str, Any]:
    """Simulated tokenised-credit delivery-vs-payment (BIS Project Genesis pattern)."""
    gross = credits_t * price_usd_t; fee = gross * fee_pct; amount = gross + fee
    settled = buyer_cbdc_balance >= amount and credits_t > 0
    def entry(payload, prev="GENESIS"):
        h = hashlib.sha256(f"{prev}|{payload}".encode()).hexdigest()[:16]
        return {"hash": h, "prev_hash": prev, "payload": payload}
    ledger = []
    e1 = entry(f"MINT {credits_t} tCO2e to {seller}"); ledger.append(e1)
    e2 = entry(f"TOKENISE credit batch -> token id C-{abs(hash((credits_t,price_usd_t)))%10**8}", e1["hash"]); ledger.append(e2)
    status = "settled" if settled else "insufficient_cbdc_balance"
    e3 = entry(f"DvP {status}: {amount:.2f} CBDC vs {credits_t} credits {seller}->{buyer}", e2["hash"]); ledger.append(e3)
    return {"status": status, "atomic_delivery_vs_payment": settled, "gross_usd": gross, "fee_usd": fee, "total_cbdc_usd": amount,
            "credits_t": credits_t, "buyer_balance_after": buyer_cbdc_balance - amount if settled else buyer_cbdc_balance, "ledger": ledger}

MRV_STAGES = ["monitoring_plan", "monitoring", "reporting", "verification", "issuance", "cbdc_settlement"]
def mrv_next_stage(completed: list[str]) -> dict[str, Any]:
    done = [s for s in MRV_STAGES if s in completed]
    nxt = next((s for s in MRV_STAGES if s not in done), None)
    return {"completed": done, "next_stage": nxt, "complete": nxt is None,
            "missing_in_order": [s for s in MRV_STAGES[:MRV_STAGES.index(nxt)] if s not in done] if nxt else []}

