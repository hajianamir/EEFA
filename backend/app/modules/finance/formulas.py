"""Finance formulas (Phase-A enforcement split, N5/D16): pure discounting,
IRR/XIRR, debt schedules, depreciation and the tax-loss ledger. The
cash-flow service lives in service.py; input contracts in schemas.py.
"""
from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any

from ..valuation import crf


MACRS_TABLES = {
    "macrs_5": [0.20, 0.32, 0.192, 0.1152, 0.1152, 0.0576],
    "macrs_7": [0.1429, 0.2449, 0.1749, 0.1249, 0.0893, 0.0892, 0.0893, 0.0446],
}
DEPRECIATION_METHODS = {"linear", "declining", *MACRS_TABLES.keys()}


# --------------------------------------------------------------------------- #
#  Discounting utilities (D12)
# --------------------------------------------------------------------------- #
def npv(rate: Any, cashflows: Any) -> float:
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(cashflows))


def _npv_at(rate: Any, vals: Any) -> Any:
    if rate <= -1:
        return float("nan")
    logdf = -math.log1p(rate)
    total = 0.0
    for tt, cf in enumerate(vals):
        e = tt * logdf
        if e > 700:
            return math.copysign(float("inf"), cf) if cf else total
        total += cf * math.exp(e)
    return total


def irr_all(cashflows: Any, lo: Any=-0.9999, hi: Any=100.0) -> list[float]:
    """All IRR roots via sign-change scan + bisection (robust to multiple IRRs
    and to roots outside [−99%, 1000%])."""
    vals = [float(c) for c in cashflows]
    if not vals or all(v == 0 for v in vals):
        return []
    grid = [lo, -0.99, -0.95, -0.9, -0.75, -0.5, -0.3, -0.2, -0.1, -0.05, -0.02, 0.0,
            0.02, 0.05, 0.08, 0.1, 0.13, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0,
            1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0, 50.0, hi]
    grid = [g for g in grid if lo <= g <= hi]
    pts = [(g, _npv_at(g, vals)) for g in grid]
    roots: list[float] = []
    for (r0, f0), (r1, f1) in zip(pts, pts[1:]):
        if f0 == 0.0:
            roots.append(r0)
            continue
        if f0 * f1 < 0:
            a, b, fa = r0, r1, f0
            for _ in range(200):
                m = 0.5 * (a + b)
                fm = _npv_at(m, vals)
                if abs(fm) < 1e-10 or (b - a) < 1e-12:
                    a = b = m
                    break
                if fa * fm < 0:
                    b = m
                else:
                    a, fa = m, fm
            roots.append(0.5 * (a + b))
    # de-duplicate
    out: list[float] = []
    for r in sorted(roots):
        if not out or abs(r - out[-1]) > 1e-6 * max(1.0, abs(r)):
            out.append(r)
    return out


def irr(cashflows: Any, lo: Any=-0.99, hi: Any=10.0) -> Any:
    """Primary IRR: the root closest to zero (see irr_all for every root)."""
    roots = irr_all(cashflows, lo=lo, hi=hi)
    return min(roots, key=abs) if roots else None


def _to_date(d: Any) -> date:
    if isinstance(d, datetime):
        return d.date()
    if isinstance(d, date):
        return d
    return date.fromisoformat(str(d))


def xirr(cashflows: Any, dates: Any, lo: Any=-0.9999, hi: Any=100.0) -> Any:
    """XIRR with real dates (ACT/365). Newton with bisection fallback."""
    vals = [float(c) for c in cashflows]
    ds = [_to_date(d) for d in dates]
    if len(vals) != len(ds) or not vals or all(v == 0 for v in vals):
        return None
    d0 = ds[0]
    yrs = [(d - d0).days / 365.0 for d in ds]

    def f(r: Any) -> Any:
        if r <= -1:
            return float("nan")
        tot = 0.0
        for cf, y in zip(vals, yrs):
            e = -y * math.log1p(r)
            if e > 700:
                return math.copysign(float("inf"), cf) if cf else tot
            tot += cf * math.exp(e)
        return tot

    def fp(r: Any) -> Any:
        if r <= -1:
            return float("nan")
        tot = 0.0
        for cf, y in zip(vals, yrs):
            if cf == 0:
                continue
            e = -(y + 1) * math.log1p(r)
            if e > 700:
                return math.copysign(float("inf"), -y * cf)
            tot += -y * cf * math.exp(e)
        return tot

    r = 0.1
    for _ in range(100):
        fr, fpr = f(r), fp(r)
        if abs(fr) < 1e-9:
            return r
        if fpr == 0:
            break
        step = fr / fpr
        r_new = r - step
        if not (lo < r_new < hi) or math.isnan(r_new):
            break
        r = r_new
    # bisection fallback: scan for a bracket
    grid = [lo, -0.9, -0.5, -0.2, 0.0, 0.1, 0.3, 0.5, 1.0, 2.0, 5.0, 10.0, hi]
    pts = [(g, f(g)) for g in grid if lo <= g <= hi]
    for (a, fa), (b, fb) in zip(pts, pts[1:]):
        if fa * fb < 0:
            for _ in range(200):
                m = 0.5 * (a + b)
                fm = f(m)
                if abs(fm) < 1e-10 or (b - a) < 1e-12:
                    return m
                if fa * fm < 0:
                    b = m
                else:
                    a, fa = m, fm
            return 0.5 * (a + b)
    return None


def mirr(cashflows: Any, finance_rate: Any, reinvest_rate: Any) -> Any:
    n = len(cashflows) - 1
    if n <= 0:
        return None
    pv_costs = sum(-cf / (1 + finance_rate) ** t for t, cf in enumerate(cashflows) if cf < 0)
    fv_pos = sum(cf * (1 + reinvest_rate) ** (n - t) for t, cf in enumerate(cashflows) if cf > 0)
    if pv_costs <= 0 or fv_pos <= 0:
        return None
    return (fv_pos / pv_costs) ** (1.0 / n) - 1


def payback(cashflows: Any, rate: Any=0.0, *, mid_year: Any=False) -> Any:
    """(Discounted) payback. With ``mid_year=True`` flows are treated as
    received at period midpoints and crossing is interpolated from the midpoint."""
    vals = list(cashflows)
    if mid_year:
        disc = [cf / (1 + rate) ** (t - 0.5) if t > 0 else cf for t, cf in enumerate(vals)]
    else:
        disc = [cf / (1 + rate) ** t for t, cf in enumerate(vals)]
    cum = 0.0
    for t, cf in enumerate(disc):
        prev = cum
        cum += cf
        if cum >= 0 and t > 0 and cf != 0:
            frac = abs(prev) / abs(cf) if cf else 0.0
            if mid_year:
                return max(0.0, (t - 1) + 0.5 + (frac - 0.5))
            return (t - 1) + frac
    return None


def wacc(*, debt_fraction: Any, cost_debt_pre_tax: Any, cost_equity: Any, tax_rate: Any=0.0) -> float:
    """EN 17463 VALERI: WACC is the imputed (calculation) interest rate."""
    if not (0 <= debt_fraction <= 1):
        raise ValueError("debt_fraction must be in [0,1]")
    return float(debt_fraction * cost_debt_pre_tax * (1 - tax_rate) + (1 - debt_fraction) * cost_equity)


def capm(risk_free: Any, beta: Any, equity_risk_premium: Any, country_risk_premium: Any=0.0) -> float:
    return float(risk_free + beta * equity_risk_premium + country_risk_premium)


def debt_schedule(principal: Any, annual_rate: Any, tenor: Any, cfads: Any, sculpted: Any=False, target_dscr: Any=1.30, rate_escalation: Any=0.0) -> Any:
    """Annuity or DSCR-sculpted amortisation. Returns list of dicts (year>=1)."""
    rows: list[dict[str, Any]] = []
    bal = float(principal)
    if principal <= 0 or tenor <= 0:
        return rows
    r0 = float(annual_rate)
    pmt = bal * crf(r0, tenor) if r0 > 0 else bal / tenor
    for t in range(1, int(tenor) + 1):
        rate = r0 * (1 + rate_escalation) ** (t - 1) if isinstance(rate_escalation, float) else r0
        interest = bal * rate
        if sculpted:
            avail = cfads[t - 1] if t - 1 < len(cfads) else 0.0
            service = min(bal + interest, max(interest, avail / target_dscr)) if avail > 0 else interest
        else:
            service = min(pmt, bal + interest)
        princ = max(0.0, service - interest)
        if t == int(tenor):
            princ = bal
        bal = max(0.0, bal - princ)
        rows.append({"year": t, "opening_balance": bal + princ, "interest": interest, "principal": princ,
                     "debt_service": interest + princ, "closing_balance": bal, "rate": rate})
        if bal <= 1e-9 and not sculpted:
            break
    return rows


# --------------------------------------------------------------------------- #
#  Internal helpers
# --------------------------------------------------------------------------- #
class _LossLedger:
    """FIFO tax-loss carryforward with configurable expiry (D3)."""

    def __init__(self, carry_years: Any, utilization_limit_pct: Any) -> None:
        self.carry_years = carry_years  # None = indefinite; 0 = expire immediately
        self.limit_pct = 100.0 if utilization_limit_pct is None else float(utilization_limit_pct)
        self.entries: list[list[Any]] = []  # [expiry_year_or_None, amount]
        self.history: list[dict[str, Any]] = []

    def balance(self) -> Any:
        return sum(a for _, a in self.entries)

    def apply(self, year: int, taxable_before: float) -> Any:
        """Returns (loss_used, taxable_after, loss_created)."""
        if self.carry_years is not None:
            self.entries = [e for e in self.entries if e[0] is None or year <= e[0]]
        created = 0.0
        used = 0.0
        if taxable_before < 0:
            created = -taxable_before
            if self.carry_years != 0:
                expiry = None if self.carry_years is None else year + int(self.carry_years)
                self.entries.append([expiry, created])
            return 0.0, 0.0, created
        cap = taxable_before * self.limit_pct / 100.0
        remaining = cap
        for e in self.entries:
            if remaining <= 0:
                break
            take = min(e[1], remaining)
            e[1] -= take
            used += take
            remaining -= take
        self.entries = [e for e in self.entries if e[1] > 1e-9]
        after = taxable_before - used
        self.history.append({"year": year, "taxable_before_loss": round(taxable_before, 2),
                             "loss_used": round(used, 2), "loss_created": round(created, 2),
                             "loss_balance_after": round(self.balance(), 2)})
        return used, after, created


def _depreciation_schedule(basis: float, life: int, method: str, rate: float, bonus_pct: float) -> Any:
    """Annual depreciation amounts for `life` years on `basis` (excl. land)."""
    dep = [0.0] * life
    if basis <= 0 or life <= 0:
        return dep
    bonus = basis * (bonus_pct / 100.0) if bonus_pct else 0.0
    bonus = min(bonus, basis)
    b = basis - bonus
    dep[0] += bonus
    if method == "declining":
        book = b
        for t in range(life):
            if t == life - 1:
                dep[t] += book
                book = 0.0
            else:
                d = book * rate
                dep[t] += d
                book -= d
    elif method in MACRS_TABLES:
        table = MACRS_TABLES[method]
        for t in range(life):
            if t < len(table):
                dep[t] += b * table[t]  # MACRS fractions (sum scaled to basis below)
        # MACRS table entries above are fractions summing to ~1.0; guard:
        s = sum(dep[1:]) if life > 1 else dep[0]
        if s > b:
            scale = b / s
            for t in range(1, life):
                dep[t] *= scale
    else:  # linear
        for t in range(life):
            dep[t] += b / life
    return dep


def _add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, [31, 29 if y % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1])
    return date(y, m, day)


def _num(x: Any, default: Any=0.0) -> Any:
    if x is None or x == "":
        return float(default)
    return float(x)
