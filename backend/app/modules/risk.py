"""Module: risk. Quantitative Risk (Sec 5.6): sensitivity, Monte Carlo, VaR/CVaR.
Public API is importable from app.modules.risk; cross-module calls use public functions only.
"""
from __future__ import annotations
import math, random, statistics
from typing import Any
from .finance import build_cashflow

def sensitivity(base_inp, params: dict[str, tuple[float, float]], metric="npv_usd") -> dict[str, Any]:
    import copy
    base = build_cashflow(copy.deepcopy(base_inp))["indicators"]
    rows = []
    for p, (lo_pct, hi_pct) in params.items():
        vals = {}
        for label, pct in (("low", lo_pct), ("high", hi_pct)):
            m = copy.deepcopy(base_inp); m[p] = float(m.get(p, 0)) * (1 + pct)
            ind = build_cashflow(m)["indicators"]
            vals[label] = ind.get("npv_usd") if metric=="npv_usd" else ind.get(metric)
        rows.append({"parameter": p, "low_pct": lo_pct, "high_pct": hi_pct, "value_low": vals["low"], "value_high": vals["high"],
                     "swing": abs((vals["high"] or 0) - (vals["low"] or 0))})
    rows.sort(key=lambda r: -r["swing"])
    return {"base": base.get("npv_usd") if metric=="npv_usd" else base.get(metric), "metric": metric, "tornado": rows}

def _draw(rng, spec):
    d = spec.get("dist", "normal")
    if d == "triangular": return rng.triangular(spec["min"], spec["max"], spec.get("mode", (spec["min"]+spec["max"])/2))
    if d == "uniform": return rng.uniform(spec["min"], spec["max"])
    if d == "lognormal": return math.exp(rng.gauss(math.log(spec["mean"]), spec.get("sigma", 0.2)))
    v = rng.gauss(spec["mean"], spec.get("std", 0.1 * abs(spec["mean"]) or 1.0))
    return v

def monte_carlo(base_inp, distributions: dict, n=1000, seed=42) -> dict[str, Any]:
    import copy
    rng = random.Random(seed); npvs, lcoes_irrs = [], []
    for _ in range(int(n)):
        m = copy.deepcopy(base_inp)
        for p, spec in distributions.items():
            v = _draw(rng, spec)
            lo, hi = spec.get("bounds"), None
            if isinstance(spec.get("bounds"), (list, tuple)):
                v = max(spec["bounds"][0], min(spec["bounds"][1], v))
            if p == "capacity_factor": v = max(0.01, min(0.99, v))
            m[p] = v
        ind = build_cashflow(m)["indicators"]; npvs.append(ind["npv_usd"])
        if ind.get("irr") is not None: lcoes_irrs.append(ind["irr"])
    npvs.sort()
    def pct(p): return npvs[min(len(npvs)-1, max(0, int(p * len(npvs))))]
    p5, p95 = pct(0.05), pct(0.95)
    downside = [x for x in npvs if x < 0]
    return {"n": n, "seed": seed, "npv_mean": statistics.mean(npvs), "npv_median": statistics.median(npvs), "npv_std": statistics.pstdev(npvs) if len(npvs)>1 else 0.0,
            "npv_p5": p5, "npv_p95": p95, "prob_npv_positive": sum(1 for x in npvs if x > 0)/len(npvs),
            "irr_median": statistics.median(lcoes_irrs) if lcoes_irrs else None,
            "var_95_npv_loss": -p5, "cvar_95_npv_loss": -(statistics.mean(downside[:max(1,int(0.05*len(npvs)))]) if downside else p5),
            "histogram": [{"bin": round(pct(i/10),2), "count": None} for i in range(11)], "npv_samples": [round(x,2) for x in npvs[::max(1,len(npvs)//200)]]}

