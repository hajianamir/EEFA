"""Risk service (Phase-A enforcement split, N5/D16): sensitivity,
two-way grids, driver analysis, Monte Carlo with convergence diagnostics.
"""
from __future__ import annotations
import copy, math, random, statistics
from typing import Any

from ..finance import build_cashflow
from .formulas import (
    _validate_distributions,
    _correlation_matrix,
    _cholesky,
    _phi,
    _draw_from_u,
    _pct,
    _summ,
    _lcoe_from_inputs,
)
from .repository import _effective_base


def _run_metric(base_inp: Any, overrides: dict[str, Any], metric: str) -> Any:
    m = copy.deepcopy(base_inp)
    m.update(overrides)
    ind = build_cashflow(m)["indicators"]
    return ind.get(metric)


def sensitivity(base_inp: Any, params: dict[str, tuple[float, float]], metric: Any="npv_usd") -> dict[str, Any]:
    """One-way tornado + spider data. `params`: {param: (low_pct, high_pct)}."""
    rows, spider, effective = [], {}, {}
    # validate/resolve every parameter BEFORE running the base case (D14):
    # a non-numeric or unknown parameter fails here with a clear message.
    for p_ in params:
        effective[p_] = _effective_base(base_inp, p_)
    base_val = _run_metric(base_inp, {}, metric)
    for p, spec in params.items():
        try:
            lo_pct, hi_pct = spec
        except Exception:
            raise ValueError(f"Sensitivity spec for '{p}' must be a (low_pct, high_pct) pair, got {spec!r}.")
        b = effective[p]
        vals = {}
        for label, pct in (("low", float(lo_pct)), ("high", float(hi_pct))):
            v = _run_metric(base_inp, {p: b * (1 + pct)}, metric)
            vals[label] = v
        rows.append({"parameter": p, "base_value": b, "low_pct": lo_pct, "high_pct": hi_pct,
                     "value_low": vals["low"], "value_high": vals["high"],
                     "swing": abs((vals["high"] or 0) - (vals["low"] or 0))})
        spider[p] = [{"pct": pct, "value": (base_val if pct == 0 else _run_metric(base_inp, {p: b * (1 + pct)}, metric))}
                     for pct in (-0.2, -0.1, 0.0, 0.1, 0.2)]
    rows.sort(key=lambda r: -r["swing"])
    return {"base": base_val, "metric": metric, "tornado": rows, "spider": spider, "effective_base": effective}


def two_way_sensitivity(base_inp: Any, param_a: str, param_b: str, pcts_a: list[float], pcts_b: list[float],
                        metric: Any="npv_usd") -> dict[str, Any]:
    """Two-way sensitivity grid (spider/grid surface)."""
    ba = _effective_base(base_inp, param_a)
    bb = _effective_base(base_inp, param_b)
    grid = []
    for pa in pcts_a:
        row = []
        for pb in pcts_b:
            row.append(_run_metric(base_inp, {param_a: ba * (1 + float(pa)), param_b: bb * (1 + float(pb))}, metric))
        grid.append(row)
    return {"metric": metric, "param_a": param_a, "param_b": param_b,
            "pcts_a": list(pcts_a), "pcts_b": list(pcts_b), "grid": grid,
            "base_a": ba, "base_b": bb}


def driver_analysis(base_inp: Any, params: dict[str, tuple[float, float]], metric: Any="npv_usd", test_pct: Any=0.10) -> dict[str, Any]:
    """Rank parameters by variance contribution proxy: swing² share from
    symmetric ±test_pct perturbations (elementary-effects style)."""
    base_val = _run_metric(base_inp, {}, metric)
    drivers = []
    for p in params:
        b = _effective_base(base_inp, p)
        lo = _run_metric(base_inp, {p: b * (1 - test_pct)}, metric) or 0.0
        hi = _run_metric(base_inp, {p: b * (1 + test_pct)}, metric) or 0.0
        drivers.append({"parameter": p, "base_value": b, "value_low": lo, "value_high": hi,
                        "swing": abs(hi - lo), "effect_per_10pct": (hi - lo) / 2.0})
    tot = sum(d["swing"] ** 2 for d in drivers)
    for d in drivers:
        d["variance_contribution_pct"] = (100.0 * d["swing"] ** 2 / tot) if tot > 0 else 0.0
    drivers.sort(key=lambda d: -d["variance_contribution_pct"])
    return {"base": base_val, "metric": metric, "test_pct": test_pct, "drivers": drivers,
            "note": "Variance contribution approximated by squared symmetric-perturbation swing (elementary effects); not a full Sobol decomposition."}


def monte_carlo(base_inp: Any, distributions: dict[str, Any], n: Any=1000, seed: Any=42, correlations: Any=None) -> dict[str, Any]:
    """Monte Carlo over NPV, IRR, (screening) LCOE and min-DSCR.

    ``correlations``: {(param_a, param_b): rho} (or 'a|b' keys, nested dicts,
    or a full matrix) imposed via a Gaussian copula. Seeded and reproducible.
    """
    from .schemas import validate_distribution_specs  # local: boundary contract (see schemas.py)
    validate_distribution_specs(distributions)
    _validate_distributions(distributions)
    params = list(distributions.keys())
    corr_mat = _correlation_matrix(params, correlations)
    L = _cholesky(corr_mat)
    # Seeded RNG: Monte Carlo reproducibility requires a fixed seed (not security-sensitive).
    rng = random.Random(seed)  # nosec B311
    n = int(n)
    if n < 1:
        raise ValueError("Monte Carlo sample size n must be >= 1.")
    npvs: list[float] = []
    irrs: list[float] = []
    lcoes: list[float] = []
    dscrs: list[float] = []
    running: dict[float, float] = {}
    for i in range(n):
        z_raw = [rng.gauss(0.0, 1.0) for _ in params]
        z_corr = [sum(L[r][c] * z_raw[c] for c in range(len(params))) for r in range(len(params))]
        m = copy.deepcopy(base_inp)
        for j, p in enumerate(params):
            spec = distributions[p]
            v = _draw_from_u(spec, _phi(z_corr[j]), z_corr[j], p)
            b = spec.get("bounds")
            if isinstance(b, (list, tuple)) and len(b) == 2:
                v = max(float(b[0]), min(float(b[1]), v))
            if p == "capacity_factor":
                v = max(0.01, min(0.99, v))
            if p == "life_years":
                v = int(round(v))
            m[p] = v
        ind = build_cashflow(m)["indicators"]
        npvs.append(float(ind["npv_usd"]))
        if ind.get("irr") is not None:
            irrs.append(float(ind["irr"]))
        lv = _lcoe_from_inputs(m)
        if lv is not None and math.isfinite(lv):
            lcoes.append(float(lv))
        if ind.get("min_dscr") is not None:
            dscrs.append(float(ind["min_dscr"]))
        if (i + 1) in (n // 4, n // 2, (3 * n) // 4, n):
            running[(i + 1) / n] = statistics.mean(npvs)
    srt = sorted(npvs)
    p5, p95 = _pct(srt, 0.05), _pct(srt, 0.95)

    def var_cvar(alpha: float) -> Any:
        # alpha = tail probability (0.05 -> 95% confidence)
        k = max(1, int(math.ceil(alpha * len(srt))))
        worst = srt[:k]
        var_loss = -_pct(srt, alpha)
        cvar_loss = -statistics.mean(worst)
        return var_loss, cvar_loss

    var95, cvar95 = var_cvar(0.05)
    var99, cvar99 = var_cvar(0.01)
    # histogram with counts (D13)
    if srt and srt[-1] > srt[0]:
        nb = 10
        width = (srt[-1] - srt[0]) / nb
        counts = [0] * nb
        for x in npvs:
            bi = min(nb - 1, int((x - srt[0]) / width)) if width > 0 else 0
            counts[bi] += 1
        histogram = [{"bin_low": round(srt[0] + i * width, 2), "bin_high": round(srt[0] + (i + 1) * width, 2),
                      "count": counts[i]} for i in range(nb)]
    elif srt:
        histogram = [{"bin_low": round(srt[0], 2), "bin_high": round(srt[0], 2), "count": len(srt)}]
    else:
        histogram = []
    # convergence diagnostics (Geweke-style first-10% vs last-50% z + running-mean drift)
    conv: dict[str, Any] = {"running_mean_fractions": {str(k): v for k, v in running.items()}}
    if len(npvs) >= 20:
        n1 = max(2, len(npvs) // 10)
        n2 = len(npvs) // 2
        first, last = npvs[:n1], npvs[-n2:]
        denom = math.sqrt((statistics.pvariance(first) / n1 if n1 > 1 else 0.0) +
                          (statistics.pvariance(last) / n2 if n2 > 1 else 0.0))
        z_g = ((statistics.mean(first) - statistics.mean(last)) / denom) if denom > 0 else 0.0
        conv["geweke_z"] = z_g
        drift = abs(statistics.mean(npvs) - statistics.mean(npvs[:len(npvs) // 2])) if len(npvs) >= 4 else 0.0
        conv["running_mean_drift_usd"] = drift
        conv["converged"] = bool(abs(z_g) < 2.0)
    else:
        conv["geweke_z"] = None
        conv["converged"] = None

    def trim(vals: Any, cap: Any=200) -> Any:
        if not vals:
            return []
        step = max(1, len(vals) // cap)
        return [round(x, 6) for x in vals[::step][:cap]]

    return {
        "n": n, "seed": seed, "parameters": params,
        "correlations_used": {f"{params[i]}|{params[j]}": corr_mat[i][j]
                              for i in range(len(params)) for j in range(i + 1, len(params))} or None,
        "npv_mean": statistics.mean(npvs) if npvs else None,
        "npv_median": statistics.median(npvs) if npvs else None,
        "npv_std": statistics.pstdev(npvs) if len(npvs) > 1 else 0.0,
        "npv_p5": p5, "npv_p95": p95,
        "prob_npv_positive": (sum(1 for x in npvs if x > 0) / len(npvs)) if npvs else None,
        "irr_median": statistics.median(irrs) if irrs else None,
        "irr_mean": statistics.mean(irrs) if irrs else None,
        "lcoe_median_usd_mwh": statistics.median(lcoes) if lcoes else None,
        "lcoe_mean_usd_mwh": statistics.mean(lcoes) if lcoes else None,
        "min_dscr_median": statistics.median(dscrs) if dscrs else None,
        "distributions": {"npv_usd": _summ(npvs), "irr": _summ(irrs),
                          "lcoe_screening_usd_mwh": _summ(lcoes), "min_dscr": _summ(dscrs)},
        "var_95_npv_loss": var95, "cvar_95_npv_loss": cvar95,
        "var_95_loss_magnitude_usd": max(0.0, var95), "cvar_95_loss_magnitude_usd": max(0.0, cvar95),
        "var_99_npv_loss": var99, "cvar_99_npv_loss": cvar99,
        "var_99_loss_magnitude_usd": max(0.0, var99), "cvar_99_loss_magnitude_usd": max(0.0, cvar99),
        "var_cvar_convention": "VaR/CVaR are signed in loss units on the full NPV distribution: VaR95 = -NPV p5, CVaR95 = -mean(worst 5% NPVs). Negative = tail is a gain; *_loss_magnitude clamps at 0.",
        "convergence": conv,
        "histogram": histogram,
        "npv_samples": trim(npvs), "irr_samples": trim(irrs),
        "lcoe_samples": trim(lcoes), "min_dscr_samples": trim(dscrs),
    }
