"""Carbon formulas (Phase-A enforcement split, N5/D16): CBDC settlement
state machine (simulation) and MRV stage logic. Credit computation lives
in service.py; registry access in repository.py.
"""
from __future__ import annotations
import hashlib
from typing import Any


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
