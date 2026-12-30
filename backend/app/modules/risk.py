"""Module: risk. Quantitative Risk: sensitivity (tornado/spider/two-way/driver
analysis), Monte Carlo with correlated sampling, VaR/CVaR, convergence
diagnostics (Phase-A remediation D13/D14).

Conventions (documented in every return payload):
* VaR/CVaR at level α are computed on the **full** NPV distribution as loss
  magnitudes of the worst α tail: ``VaR_α = −NPV_α-quantile`` and
  ``CVaR_α = −mean(worst α of NPVs)``. Both are signed in loss units: a
  negative value means even the tail is a gain. ``*_loss_magnitude`` variants
  clamp at zero for reporting "no loss at this confidence".
* Sampling is seeded (``random.Random(seed)``) and therefore exactly
  reproducible. Correlations are imposed with a Gaussian copula (Cholesky).
* Sensitivity never silently treats a missing parameter as 0: the effective
  base value is resolved from the inputs or from cited technology defaults,
  and an unresolvable or non-numeric parameter raises a clear English error.
"""
from __future__ import annotations
import copy, math, random, statistics
from typing import Any
from .assumptions import TECHNOLOGIES
from .finance import build_cashflow
from .valuation import lcoe as screening_lcoe

# input-key -> technology-default key resolution for sensitivity (D14)
_TECH_DEFAULT_KEYS = {
    "capex_usd_kw": "capex_kw", "capacity_factor": "cf", "fixed_om_usd_kw_yr": "fixed_om_kw",
    "var_om_usd_mwh": "var_om_mwh", "fuel_usd_mwh": "fuel_mwh", "life_years": "life",
}


def _effective_base(base_inp: dict[str, Any], param: str) -> Any:
    """Resolve the effective base value of `param` or raise (never default to 0)."""
    if param in base_inp and base_inp[param] is not None:
        val = base_inp[param]
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"Sensitivity parameter '{param}' must be numeric (got {type(val).__name__}: {val!r}).")
        return float(val)
    tech_key = base_inp.get("technology")
    if tech_key in TECHNOLOGIES and param in _TECH_DEFAULT_KEYS:
        td = TECHNOLOGIES[tech_key].get(_TECH_DEFAULT_KEYS[param])
        if td is not None:
            return float(td)
    raise ValueError(f"Sensitivity parameter '{param}' was not found in the inputs and has no technology default; "
                     "supply it explicitly in the base inputs (refusing to treat a missing parameter as 0).")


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


def _phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2.0)))


def _cholesky(mat: list[list[float]]) -> list[list[float]]:
    n = len(mat)
    for jitter in (0.0, 1e-12, 1e-9, 1e-6, 1e-4):
        L = [[0.0] * n for _ in range(n)]
        ok = True
        for i in range(n):
            for j in range(i + 1):
                s = sum(L[i][k] * L[j][k] for k in range(j))
                if i == j:
                    v = mat[i][i] + jitter - s
                    if v < 0:
                        ok = False
                        break
                    L[i][j] = math.sqrt(max(v, 0.0))
                else:
                    L[i][j] = (mat[i][j] - s) / L[j][j] if L[j][j] > 0 else 0.0
            if not ok:
                break
        if ok:
            return L
    raise ValueError("Correlation matrix is not positive semidefinite; supply a valid correlation matrix (Gaussian copula requires PSD).")


def _draw_from_u(spec: dict[str, Any], u: float, z: float, param: str) -> float:
    d = spec.get("dist", "normal")
    if d == "uniform":
        lo, hi = float(spec["min"]), float(spec["max"])
        if hi < lo:
            raise ValueError(f"Uniform distribution for '{param}' requires max >= min.")
        return lo + u * (hi - lo)
    if d == "triangular":
        lo, hi = float(spec["min"]), float(spec["max"])
        mode = float(spec.get("mode", (lo + hi) / 2))
        if hi <= lo:
            raise ValueError(f"Triangular distribution for '{param}' requires max > min.")
        if u < (mode - lo) / (hi - lo):
            return lo + math.sqrt(u * (hi - lo) * (mode - lo))
        return hi - math.sqrt((1 - u) * (hi - lo) * (hi - mode))
    if d == "lognormal":
        mean = float(spec.get("mean", 0.0))
        sigma = float(spec.get("sigma", 0.2))
        if mean <= 0:
            raise ValueError(f"Lognormal distribution for '{param}' requires mean > 0 (got {mean}); "
                             "log(mean) is undefined for non-positive means. Supply a positive mean or use a normal distribution.")
        if sigma <= 0:
            raise ValueError(f"Lognormal distribution for '{param}' requires sigma > 0.")
        return math.exp(math.log(mean) + sigma * z)
    # normal (default): use the correlated standard normal directly
    mean_n = spec.get("mean")
    if mean_n is None:
        raise ValueError(f"Normal distribution for '{param}' requires a 'mean'.")
    std = spec.get("std")
    if std is None:
        std = 0.1 * abs(float(mean_n)) or 1.0
    return float(mean_n) + float(std) * z


def _validate_distributions(distributions: dict[str, Any]) -> Any:
    for p, spec in distributions.items():
        if not isinstance(spec, dict):
            raise ValueError(f"Distribution spec for '{p}' must be an object like {{dist, mean, std}}.")
        d = spec.get("dist", "normal")
        if d not in ("normal", "uniform", "triangular", "lognormal"):
            raise ValueError(f"Unknown distribution '{d}' for '{p}'. Use normal, uniform, triangular or lognormal.")
        if d == "lognormal":
            mean = float(spec.get("mean", 0.0))
            if mean <= 0:
                raise ValueError(f"Lognormal distribution for '{p}' requires mean > 0 (got {mean}); "
                                 "log(mean) is undefined for non-positive means.")
            if float(spec.get("sigma", 0.2)) <= 0:
                raise ValueError(f"Lognormal distribution for '{p}' requires sigma > 0.")


def _correlation_matrix(params: list[str], correlations: Any) -> Any:
    n = len(params)
    mat = [[0.0] * n for _ in range(n)]
    for i in range(n):
        mat[i][i] = 1.0
    if not correlations:
        return mat
    idx = {p: i for i, p in enumerate(params)}

    def set_rho(a: Any, b: Any, rho: Any) -> Any:
        if a not in idx or b not in idx:
            raise ValueError(f"Correlation references unknown parameter(s) '{a}','{b}'; sampled parameters are {params}.")
        rho = float(rho)
        if not (-1.0 <= rho <= 1.0):
            raise ValueError(f"Correlation between '{a}' and '{b}' must be in [-1,1] (got {rho}).")
        i, j = idx[a], idx[b]
        mat[i][j] = mat[j][i] = rho

    if isinstance(correlations, dict):
        for k, val in correlations.items():
            if isinstance(val, dict):
                for b, rho in val.items():
                    set_rho(k, b, rho)
            elif isinstance(k, (list, tuple)) and len(k) == 2:
                set_rho(k[0], k[1], val)
            elif isinstance(k, str) and ("|" in k or "," in k):
                a, b = k.replace("|", ",").split(",", 1)
                set_rho(a.strip(), b.strip(), val)
            else:
                raise ValueError(f"Unrecognised correlation key {k!r}; use (param_a, param_b) tuples or 'param_a|param_b' strings.")
    elif isinstance(correlations, (list, tuple)):
        if len(correlations) != n or any(len(r) != n for r in correlations):
            raise ValueError("Correlation matrix must be square with one row/column per sampled parameter.")
        return [[float(correlations[i][j]) for j in range(n)] for i in range(n)]
    return mat


def _lcoe_from_inputs(m: dict[str, Any]) -> Any:
    tech_key = m.get("technology")
    tdef = TECHNOLOGIES.get(tech_key, {}) if tech_key else {}
    try:
        return screening_lcoe(
            capex_kw=float(m.get("capex_usd_kw", tdef.get("capex_kw", 1000.0))),
            fixed_om_kw=float(m.get("fixed_om_usd_kw_yr", tdef.get("fixed_om_kw", 15.0))),
            var_om_mwh=float(m.get("var_om_usd_mwh", tdef.get("var_om_mwh", 0.0))),
            fuel_mwh=float(m.get("fuel_usd_mwh", tdef.get("fuel_mwh", 0.0))),
            cf=float(m.get("capacity_factor", tdef.get("cf", 0.3))),
            life=int(m.get("life_years", tdef.get("life", 25))),
            discount_rate=float(m.get("discount_rate", 0.07)),
            degradation=float(m.get("degradation", 0.0)),
            capacity_kw=float(m.get("capacity_kw", 1000.0)))
    except Exception:
        return None


def _pct(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return float("nan")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = p * (len(sorted_vals) - 1)
    lo = int(math.floor(k))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = k - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def _summ(vals: list[float]) -> Any:
    if not vals:
        return {"n": 0, "mean": None, "median": None, "std": None, "p5": None, "p95": None}
    s = sorted(vals)
    return {"n": len(s), "mean": statistics.mean(s), "median": statistics.median(s),
            "std": statistics.pstdev(s) if len(s) > 1 else 0.0, "p5": _pct(s, 0.05), "p95": _pct(s, 0.95)}


def monte_carlo(base_inp: Any, distributions: dict[str, Any], n: Any=1000, seed: Any=42, correlations: Any=None) -> dict[str, Any]:
    """Monte Carlo over NPV, IRR, (screening) LCOE and min-DSCR.

    ``correlations``: {(param_a, param_b): rho} (or 'a|b' keys, nested dicts,
    or a full matrix) imposed via a Gaussian copula. Seeded and reproducible.
    """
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
