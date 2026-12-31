"""Module: rov. Real Options Valuation (Sec 5.7): decision trees, ENPV.
Public API is importable from app.modules.rov; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any
from .finance import npv

def rov_tree(node: Any, discount_rate: Any=0.07, static_npv: Any=None) -> dict[str, Any]:
    """Decision/chance/terminal tree, backward induction. Terminal may carry
    'cashflows' (NPV'd at its depth) or 'payoff'."""
    def ev(nd: Any, depth: Any) -> Any:
        t = nd.get("type", "terminal")
        if t == "terminal":
            if "cashflows" in nd: return npv(discount_rate, nd["cashflows"]), nd.get("name","terminal")
            return float(nd.get("payoff", 0.0)), nd.get("name","terminal")
        children = nd.get("children", [])
        if t == "chance":
            total_p = sum(float(c.get("probability", 0)) for c in children) or 1.0
            v = sum(float(c.get("probability",0))/total_p * ev(c["node"], depth+1)[0] / (1+discount_rate)**depth if False else float(c.get("probability",0))/total_p * ev(c["node"], depth+1)[0] for c in children)
            return v, nd.get("name","chance")
        if t == "decision":
            best, best_name, _best_child = -float("inf"), None, None
            for c in children:
                v, _ = ev(c["node"], depth+1)
                if v > best: best, best_name, _best_child = v, c.get("name") or c["node"].get("name"), c
            return best, best_name
        raise ValueError(f"Unknown node type {t}")
    value, choice = ev(node, 0)
    return {"expanded_npv_usd": value, "tree_value_usd": value, "optimal_first_choice": choice,
            "static_npv_usd": static_npv, "option_premium_usd": (value - static_npv if static_npv is not None else None),
            "note": "ENPV = backward-induction tree value with managerial flexibility; option premium = ENPV - static NPV."}

