"""Shared financial helpers for levelized-cost formulas (identical convention to valuation.crf)."""
from __future__ import annotations

def crf(r: float, n: int) -> float:
    """Capital recovery factor CRF = r(1+r)^n/((1+r)^n-1); r=0 -> 1/n."""
    if n <= 0: raise ValueError("life must be positive")
    if abs(r) < 1e-12: return 1.0 / n
    return r * (1 + r) ** n / ((1 + r) ** n - 1)

def npv_sum(rate: float, annual: float, years: int, growth: float = 0.0) -> float:
    """PV of a level (optionally growing) annual amount: sum_{t=1..n} annual*(1+g)^(t-1)/(1+r)^t."""
    return sum(annual * (1 + growth) ** (t - 1) / (1 + rate) ** t for t in range(1, years + 1))

def annuity_pv(rate: float, years: int) -> float:
    return sum(1.0 / (1 + rate) ** t for t in range(1, years + 1))
