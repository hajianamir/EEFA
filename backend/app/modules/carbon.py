"""Module: carbon. Carbon Module + ICVCM CCP + MRV + CBDC settlement simulation (Sec 5.3).

Phase-A remediation (D15):
* The methodology registry is the versioned data file
  ``docs/carbon/methodologies.yaml`` (validated in tests against
  ``docs/carbon/methodologies.schema.json``), with methodology_id, name,
  version, approval body/date, validity, source URL and applicability.
  Entries are honestly marked ``seed_unverified`` until rechecked against
  the current ICVCM list — no approval dates are fabricated.
* ``direct_measurement`` defaults to **None** and must be set explicitly;
  DACCU / nature-based / removal claims are blocked unless it is True.
* Buffer and uncertainty deductions are methodology-specific where the
  registry carries values; otherwise the documented EEFA defaults apply
  **with a warning** (uncertainty above the registry cap is capped + warned,
  never silent, never an error).
* CBDC settlement is an explicit state machine
  (draft → validated → escrowed → settled → reconciled → audited) with an
  escrow lock, atomic delivery-vs-payment at the ``settled`` transition and
  a reconciliation report. It is a **settlement simulation** (no real CBDC),
  following the BIS Project Genesis pattern.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
from typing import Any

_REGISTRY_PATH = Path(__file__).resolve().parents[3] / "docs" / "carbon" / "methodologies.yaml"
_REGISTRY_CACHE: dict[str, Any] | None = None


def _load_registry() -> dict[str, Any]:
    global _REGISTRY_CACHE
    if _REGISTRY_CACHE is not None:
        return _REGISTRY_CACHE
    try:
        import yaml  # local import: PyYAML is a backend dependency
        with open(_REGISTRY_PATH, encoding="utf-8") as fh:
            _REGISTRY_CACHE = yaml.safe_load(fh) or {}
    except Exception:
        _REGISTRY_CACHE = {"registry_version": "unavailable", "uncertainty_deduction_cap_pct": 30, "methodologies": []}
    return _REGISTRY_CACHE


def methodology_registry() -> list[dict[str, Any]]:
    return list(_load_registry().get("methodologies") or [])


def _methodology_record(methodology: str) -> Any:
    for rec in methodology_registry():
        if rec.get("methodology_id") == methodology:
            return rec
    return None


# Backwards-compatible view (id -> display label) derived from the registry file.
CCP_APPROVED_METHODOLOGIES = {
    rec["methodology_id"]: f"{rec['name']} ({rec.get('approval_body', 'ICVCM CCP')})"
    for rec in methodology_registry() if rec.get("ccp_listed")
}

EEFA_DEFAULT_BUFFER_PCT = 5.0  # percent (converted to fraction at resolution; API buffer_pct is a fraction)


def carbon_credits(*, generation_mwh: Any, baseline_ef_t_mwh: Any, project_ef_t_mwh: Any=0.0, leakage_t: Any=0.0, additionality: Any=True,
                   uncertainty_pct: Any=0.0, buffer_pct: Any=None, methodology: Any="VMR0017", removal_type: Any="reduction",
                   direct_measurement: Any=None, removal_t: Any=0.0) -> dict[str, Any]:
    """Net creditable tCO2e (ICVCM CCP-aligned guardrails).

    ``direct_measurement`` must be explicit (True/False) — None is blocked for
    removal-type claims. ``buffer_pct=None`` resolves to the methodology's
    registry buffer, else the documented EEFA default of 5% with a warning.
    Uncertainty deductions are capped at the registry cap (default 30%)
    with a warning when exceeded.
    """
    errors, warnings = [], []
    record = _methodology_record(methodology)
    ccp_approved = bool(record and record.get("ccp_listed"))
    if not ccp_approved:
        errors.append(f"Methodology '{methodology}' is not ICVCM CCP-approved (not in docs/carbon/methodologies.yaml). "
                      f"Approved: {sorted(CCP_APPROVED_METHODOLOGIES)}")
    if removal_type in ("daccu", "nature-based", "removal"):
        if direct_measurement is None:
            errors.append("direct_measurement must be explicitly set (True or False) for DACCU / nature-based / removal "
                          "methodologies; no default is assumed (Phase-A safety fix).")
        elif not direct_measurement:
            errors.append("Direct measurement is required for DACCU and nature-based removals (Verra/Gold Standard).")
    if not additionality:
        warnings.append("Additionality not demonstrated: credits would not be CCP-eligible.")
    # buffer resolution (methodology-specific where transcribed).
    # API convention (legacy, kept): buffer_pct is a FRACTION in [0,1]
    # (0.05 = 5%). The registry file stores percent; converted here.
    if buffer_pct is not None:
        eff_buffer = float(buffer_pct)
        if not (0.0 <= eff_buffer <= 1.0):
            raise ValueError("buffer_pct must be a fraction in [0,1] (e.g. 0.05 for 5%).")
        buffer_source = "user-supplied buffer_pct"
    elif record is not None and record.get("buffer_pct") is not None:
        eff_buffer = float(record["buffer_pct"]) / 100.0
        buffer_source = f"methodology registry buffer_pct for {methodology} (percent in registry file)"
    else:
        eff_buffer = EEFA_DEFAULT_BUFFER_PCT / 100.0
        buffer_source = "EEFA default 5% (no methodology-specific buffer transcribed in registry)"
        warnings.append(f"No methodology-specific buffer_pct in the registry for '{methodology}': applying the EEFA "
                        "default buffer of 5%. Cite the methodology's own buffer requirement in project documentation.")
    # uncertainty resolution (cap + warn outside published range)
    cap = None
    if record is not None and record.get("uncertainty_cap_pct") is not None:
        cap = float(record["uncertainty_cap_pct"])
    if cap is None:
        cap = float(_load_registry().get("uncertainty_deduction_cap_pct") or 30.0)
    unc_in = float(uncertainty_pct)
    if unc_in > cap:
        warnings.append(f"uncertainty_pct={unc_in} exceeds the published deduction cap of {cap}% for methodology "
                        f"'{methodology}'; deduction capped at {cap}% (warning recorded, not an error).")
    eff_unc = min(unc_in, cap)
    gross = generation_mwh * (baseline_ef_t_mwh - project_ef_t_mwh) - leakage_t + removal_t
    after_unc = gross * (1 - eff_unc / 100.0)
    net = after_unc * (1 - eff_buffer) if additionality else 0.0
    return {"gross_tco2e": gross, "net_credits_tco2e": max(0.0, net), "uncertainty_deduction_pct": eff_unc,
            "uncertainty_pct_supplied": unc_in, "uncertainty_cap_pct": cap,
            "buffer_pct": eff_buffer, "buffer_pct_percent": eff_buffer * 100.0, "buffer_source": buffer_source,
            "ccp_approved": ccp_approved, "additional": additionality,
            "errors": errors, "warnings": warnings, "methodology": methodology,
            "methodology_title": CCP_APPROVED_METHODOLOGIES.get(methodology),
            "methodology_record": record, "direct_measurement": direct_measurement,
            "registry_version": _load_registry().get("registry_version")}


CBDC_STATES = ["draft", "validated", "escrowed", "settled", "reconciled", "audited"]
_FORWARD = {s: CBDC_STATES[i + 1] if i + 1 < len(CBDC_STATES) else None for i, s in enumerate(CBDC_STATES)}


def cbdc_settlement(credits_t: Any, price_usd_t: Any, buyer_cbdc_balance: Any, seller: Any="project", buyer: Any="buyer", fee_pct: Any=0.001,
                    advance_to: Any="settled") -> dict[str, Any]:
    """CBDC settlement **simulation** as an explicit atomic state machine.

    draft → validated → escrowed → settled → reconciled → audited.
    Escrow locks the buyer's CBDC amount and the seller's credits; the
    ``settled`` transition performs delivery-vs-payment atomically (both legs
    or neither). Insufficient buyer balance stops at ``validated`` with no
    escrow and no delivery. ``advance_to`` (default ``settled``) controls how
    far the simulation runs; reconciled/audited produce a reconciliation
    report over the hash-chained ledger.
    """
    if advance_to not in CBDC_STATES:
        raise ValueError(f"advance_to must be one of {CBDC_STATES} (got {advance_to!r}).")
    gross = credits_t * price_usd_t
    fee = gross * fee_pct
    amount = gross + fee
    token_id = "C-" + hashlib.sha256(f"{credits_t}|{price_usd_t}|{seller}|{buyer}".encode()).hexdigest()[:12]

    ledger: list[dict[str, Any]] = []

    def entry(state: Any, payload: Any, prev: Any=None) -> Any:
        prev_hash = prev if prev is not None else (ledger[-1]["hash"] if ledger else "GENESIS")
        h = hashlib.sha256(f"{prev_hash}|{state}|{payload}".encode()).hexdigest()[:16]
        rec = {"hash": h, "prev_hash": prev_hash, "payload": payload, "state": state}
        ledger.append(rec)
        return rec

    history: list[str] = []
    state = "draft"
    history.append(state)
    entry("draft", f"MINT {credits_t} tCO2e credit batch {token_id} to {seller}; DvP simulation created (no real CBDC).")
    reconciliation = None
    escrow = None
    dvp = {"atomic": False, "buyer_debit_usd": 0.0, "seller_credit_usd": 0.0, "platform_fee_usd": fee,
           "credits_delivered_t": 0.0}
    buyer_after = float(buyer_cbdc_balance)
    status = "draft"
    if credits_t <= 0 or price_usd_t < 0:
        status = "invalid_credits"
        return {"status": status, "state": state, "state_history": history, "simulation": True,
                "simulation_label": "CBDC settlement simulation (no real CBDC issued)",
                "atomic_delivery_vs_payment": False, "gross_usd": gross, "fee_usd": fee,
                "total_cbdc_usd": amount, "credits_t": credits_t, "buyer_balance_after": buyer_after,
                "escrow": None, "dvp": dvp, "reconciliation": None, "ledger": ledger}
    # validated
    state = str(_FORWARD[state])  # draft -> validated is always a real transition (never the terminal None)
    history.append(state)
    entry(state, f"VALIDATED batch {token_id}: {credits_t} tCO2e at {price_usd_t} USD/t; buyer {buyer} balance {buyer_cbdc_balance} CBDC checked.")
    status = state
    target_idx = CBDC_STATES.index(advance_to)
    # escrowed
    if target_idx >= CBDC_STATES.index("escrowed"):
        if buyer_cbdc_balance < amount:
            status = "insufficient_cbdc_balance"
            entry("validated", f"ESCROW FAILED: buyer balance {buyer_cbdc_balance} < required {amount:.2f} CBDC; no delivery (atomicity preserved).")
            return {"status": status, "state": state, "state_history": history, "simulation": True,
                    "simulation_label": "CBDC settlement simulation (no real CBDC issued)",
                    "atomic_delivery_vs_payment": False, "gross_usd": gross, "fee_usd": fee,
                    "total_cbdc_usd": amount, "credits_t": credits_t, "buyer_balance_after": buyer_after,
                    "escrow": None, "dvp": dvp, "reconciliation": None, "ledger": ledger}
        state = "escrowed"
        history.append(state)
        escrow = {"buyer_cbdc_locked_usd": amount, "credits_locked_t": credits_t,
                  "seller": seller, "buyer": buyer, "token_id": token_id}
        entry(state, f"ESCROW {token_id}: {amount:.2f} CBDC locked from {buyer}; {credits_t} credits locked from {seller}.")
        status = state
    # settled (atomic DvP)
    if target_idx >= CBDC_STATES.index("settled") and state == "escrowed":
        state = "settled"
        history.append(state)
        buyer_after = float(buyer_cbdc_balance) - amount
        dvp = {"atomic": True, "buyer_debit_usd": amount, "seller_credit_usd": gross,
               "platform_fee_usd": fee, "credits_delivered_t": credits_t}
        entry(state, f"DvP SETTLED atomically: {amount:.2f} CBDC {buyer}->{seller} (fee {fee:.2f}) vs {credits_t} credits {seller}->{buyer} (batch {token_id}).")
        escrow = {**(escrow or {}), "released": True}
        status = state
    # reconciled
    if target_idx >= CBDC_STATES.index("reconciled") and state == "settled":
        state = "reconciled"
        history.append(state)
        tip = ledger[-1]["hash"] if ledger else None
        chain_ok = all(ledger[i]["prev_hash"] == ledger[i - 1]["hash"] for i in range(1, len(ledger)))
        reconciliation = {
            "token_id": token_id, "credits_t": credits_t, "price_usd_t": price_usd_t,
            "buyer_debit_usd": dvp["buyer_debit_usd"], "seller_credit_usd": dvp["seller_credit_usd"],
            "platform_fee_usd": fee, "credits_delivered_t": dvp["credits_delivered_t"],
            "buyer_balance_after_usd": buyer_after, "ledger_tip_hash": tip,
            "hash_chain_intact": chain_ok,
            "matched": bool(chain_ok and abs(dvp["buyer_debit_usd"] - amount) < 1e-9
                            and dvp["credits_delivered_t"] == credits_t),
            "note": "Reconciliation over the simulated hash-chained ledger; matched=True iff debit, delivery and chain all agree.",
        }
        entry(state, f"RECONCILED batch {token_id}: debit {amount:.2f} = seller {gross:.2f} + fee {fee:.2f}; credits {credits_t} delivered; chain intact={chain_ok}.")
        status = state
    # audited
    if target_idx >= CBDC_STATES.index("audited") and state == "reconciled":
        state = "audited"
        history.append(state)
        entry(state, f"AUDITED batch {token_id}: settlement simulation audit trail complete (states: {' -> '.join(history)}).")
        status = state
        if reconciliation is not None:
            reconciliation["audited"] = True
    settled = state in ("settled", "reconciled", "audited")
    return {"status": status, "state": state, "state_history": history, "simulation": True,
            "simulation_label": "CBDC settlement simulation (no real CBDC issued; BIS Project Genesis pattern)",
            "atomic_delivery_vs_payment": bool(settled and dvp["atomic"]),
            "gross_usd": gross, "fee_usd": fee, "total_cbdc_usd": amount,
            "credits_t": credits_t, "buyer_balance_after": buyer_after if settled else float(buyer_cbdc_balance),
            "escrow": escrow, "dvp": dvp, "reconciliation": reconciliation, "ledger": ledger}


MRV_STAGES = ["monitoring_plan", "monitoring", "reporting", "verification", "issuance", "cbdc_settlement"]


def mrv_next_stage(completed: list[str]) -> dict[str, Any]:
    done = [s for s in MRV_STAGES if s in completed]
    nxt = next((s for s in MRV_STAGES if s not in done), None)
    return {"completed": done, "next_stage": nxt, "complete": nxt is None,
            "missing_in_order": [s for s in MRV_STAGES[:MRV_STAGES.index(nxt)] if s not in done] if nxt else []}
