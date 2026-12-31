"""Module: decision. Policy, Market & Decision-Making (Sec 5.11): MCDA, portfolio optimisation.
Public API is importable from app.modules.decision; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any

def mcda(criteria_scores: dict[str, dict[str, float]], weights: dict[str, float]) -> dict[str, Any]:
    wsum = sum(weights.values()) or 1.0; w = {k: v/wsum for k, v in weights.items()}
    scores = {}
    for alt, crit in criteria_scores.items():
        scores[alt] = sum(w.get(k, 0) * float(v) for k, v in crit.items())
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    return {"weights_normalised": w, "scores": scores, "ranking": [{"rank": i+1, "alternative": a, "score": s} for i,(a,s) in enumerate(ranked)]}

def portfolio_optimize(projects: list[dict[str, Any]], budget_usd: Any) -> dict[str, Any]:
    """Greedy NPV-per-capex knapsack (exact brute-force when <=20 projects)."""
    ids = list(range(len(projects)))
    def npv_of(i: Any) -> Any: return float(projects[i].get("npv_usd", 0))
    def capex_of(i: Any) -> Any: return float(projects[i].get("capex_usd", projects[i].get("capex_total_usd", 0)))
    if len(projects) <= 20 and len(projects) > 0:
        best, best_mask = -float("inf"), 0
        for mask in range(1 << len(projects)):
            c = sum(capex_of(i) for i in ids if mask >> i & 1); v = sum(npv_of(i) for i in ids if mask >> i & 1)
            if c <= budget_usd and v > best: best, best_mask = v, mask
        chosen = [projects[i].get("name", f"project_{i}") for i in ids if best_mask >> i & 1]
        return {"method": "exact_brute_force", "selected": chosen, "total_npv_usd": best,
                "total_capex_usd": sum(capex_of(i) for i in ids if best_mask >> i & 1), "budget_usd": budget_usd}
    order = sorted(ids, key=lambda i: -(npv_of(i)/capex_of(i) if capex_of(i) else -1))
    chosen, spent, val = [], 0.0, 0.0
    for i in order:
        if spent + capex_of(i) <= budget_usd and npv_of(i) > 0:
            chosen.append(projects[i].get("name", f"project_{i}")); spent += capex_of(i); val += npv_of(i)
    return {"method": "greedy_npv_per_capex", "selected": chosen, "total_npv_usd": val, "total_capex_usd": spent, "budget_usd": budget_usd}

