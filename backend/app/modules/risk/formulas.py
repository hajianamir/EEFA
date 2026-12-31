"""Risk formulas (Phase-A enforcement split, N5/D16): distributions,
copula/Cholesky, percentiles, VaR/CVaR helpers. Entry points in service.py.
"""
from __future__ import annotations
import math, statistics
from typing import Any

from ..assumptions import TECHNOLOGIES
from ..valuation import lcoe as screening_lcoe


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
