"""Module: finance. Finance & Investment Appraisal + KPIs + Pro-forma statements.

Phase-A remediation (D1–D5, D10–D12). Design decisions, all documented in the
returned ``trace``:

* **Single CFADS definition** used for debt sculpting, sizing and DSCR alike:
  ``CFADS = EBITDA - taxes paid - ΔWorkingCapital - ΔReserves`` where taxes paid
  = corporate income tax (on EBT after interest and withholding-tax-as-cost)
  + withholding tax on interest.  Sculpting iterates to a fixed point so the
  interest path used for tax equals the interest path in the final rows.
* **Tax-loss ledger**: losses are carried forward FIFO with a configurable
  expiry (``tax_loss_carryforward_years``; absent = indefinite, a documented
  generic assumption, override per jurisdiction) and an optional utilisation
  cap (% of taxable income). Jurisdiction string is recorded in the trace.
* **Real pro-forma statements**: income statement, cash-flow statement and
  balance sheet per period with opening sources=uses identity at close
  (equity + debt drawn + grant = CAPEX + land + measure CAPEX + fees + VAT
  bridge + reserves), retained-earnings roll-forward and a balance check that
  must be 0 (±0.01) every period.
* **Saving-measure CAPEX (D1)** is a project use of funds: summed from
  ``carrier_savings`` lines (``capex_measure_usd``) or the explicit
  ``capex_measure_usd`` input, spent at close (``saving_measure_year`` 0) or in
  the given operating year, and depreciated over its remaining/measure life.
* Construction period with capitalised IDC and commitment fees; DSRA/MRA;
  PPA vs merchant revenue curves with capture factor; curtailment and
  availability/forced-outage; capacity + ancillary revenues; insurance, land
  lease and contract O&M with own escalations; VAT (recoverable bridge or
  capitalised); withholding tax; multi-currency via ``fx_usd_per_unit``;
  sub-annual periods (1/4/12) and mid-year convention; multi-tranche/floating
  debt; DSCR covenants (lock-up/default) with optional equity cure;
  asset sale with recapture taxation of the gain; decommissioning as a
  distinct terminal outflow (expensed through EBT with provision add-back so
  the balance sheet identity holds); working-capital components; generic
  other revenue/cost items and green-finance fees.
* Robust IRR: all roots are found by sign-change scan + bisection
  (``irr_all``); ``irr`` returns the root closest to zero. XIRR uses real
  dates. Discounted payback supports the mid-year convention.
"""
from __future__ import annotations

import math
import statistics
from datetime import date, datetime
from typing import Any

from .assumptions import TECHNOLOGIES
from .schemas import PASSTHROUGH_KEYS, FinanceInput
from .valuation import crf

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
                dep[t] += b * table[t] / 100.0 * (100.0 if max(table) > 1 else 1.0) if False else b * table[t]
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


# --------------------------------------------------------------------------- #
#  Main cash-flow engine
# --------------------------------------------------------------------------- #
def build_cashflow(inp: dict[str, Any]) -> dict[str, Any]:
    """Full project cash-flow model with pro-forma statements (Phase A).

    Validates ``inp`` through :class:`FinanceInput` (unknown keys and
    out-of-range values raise clear English errors; D10/D11), applies the
    single CFADS definition (D2), tax-loss carryforward (D3), saving-measure
    CAPEX (D1) and real 3-statement accounting (D4), plus the D5 project-
    finance components as documented optional inputs.
    """
    if not isinstance(inp, dict):
        raise TypeError("build_cashflow expects a dict of inputs")
    raw = dict(inp)
    passthrough = {k: raw.pop(k) for k in list(raw) if k in PASSTHROUGH_KEYS}
    try:
        model = FinanceInput(**raw)
    except Exception as ex:  # pydantic ValidationError -> clear English ValueError
        raise ValueError(f"Invalid cash-flow inputs: {ex}") from ex
    v = model.model_dump(exclude_none=True)

    tech_key = v.get("technology")
    if tech_key is not None and tech_key not in TECHNOLOGIES:
        raise ValueError(f"Unknown technology '{tech_key}'. Available technologies: {sorted(TECHNOLOGIES)}.")
    tdef = TECHNOLOGIES[tech_key] if tech_key else {}
    if not tech_key and not ("capex_usd_kw" in v and "capacity_factor" in v and "life_years" in v):
        raise ValueError("technology is required (or supply capex_usd_kw, capacity_factor and life_years explicitly); "
                         "refusing to silently default the technology.")

    periods_per_year = int(v.get("periods_per_year", 1))
    if periods_per_year not in (1, 4, 12):
        raise ValueError("periods_per_year must be 1 (annual), 4 (quarterly) or 12 (monthly).")

    # ---- currency (D5 multi-currency): inputs are denominated in `currency`;
    # converted to USD reporting at fx_usd_per_unit. USD inputs force fx=1.
    currency = str(v.get("currency", "USD") or "USD")
    fx_in = _num(v.get("fx_usd_per_unit"), 1.0)
    warnings: list[str] = []
    if currency.upper() == "USD":
        fx = 1.0
        if fx_in != 1.0:
            warnings.append(f"fx_usd_per_unit={fx_in} ignored because currency is USD (reporting currency).")
    else:
        fx = fx_in
    def M(x: Any) -> Any:
        return float(x) * fx

    # ---- resolve core parameters (technology defaults recorded in trace) ----
    cap_kw = _num(v.get("capacity_kw"), 1000.0)
    cf_factor = _num(v.get("capacity_factor"), tdef.get("cf", 0.3))
    life = int(v.get("life_years", tdef.get("life", 25)))
    capex_kw = M(_num(v.get("capex_usd_kw"), tdef.get("capex_kw", 1000.0)))
    base_capex = capex_kw * cap_kw
    fixed_om_kw = M(_num(v.get("fixed_om_usd_kw_yr"), tdef.get("fixed_om_kw", 15.0)))
    var_om = M(_num(v.get("var_om_usd_mwh"), tdef.get("var_om_mwh", 0.0)))
    fuel = M(_num(v.get("fuel_usd_mwh"), tdef.get("fuel_mwh", 0.0)))
    price_merchant0 = M(_num(v.get("electricity_price_usd_mwh"), 70.0))
    r_rev = _num(v.get("revenue_escalation"), 0.02)
    r_cost = _num(v.get("cost_escalation"), 0.02)
    r_fuel = _num(v.get("fuel_escalation"), r_cost)
    degr = _num(v.get("degradation"), 0.005)
    discount = _num(v.get("discount_rate"), 0.07)
    tax_rate = _num(v.get("tax_rate"), 0.25)
    tax_jurisdiction = str(v.get("tax_jurisdiction", "generic (no jurisdiction-specific schedule applied)"))
    carry_years = v.get("tax_loss_carryforward_years", None)  # None = indefinite
    loss_limit_pct = v.get("tax_loss_utilization_limit_pct", 100.0)
    dep_method = str(v.get("depreciation_method", "linear"))
    if dep_method not in DEPRECIATION_METHODS:
        raise ValueError(f"Unknown depreciation_method '{dep_method}'. Use one of {sorted(DEPRECIATION_METHODS)}.")
    dep_rate = _num(v.get("depreciation_rate"), 0.10)
    bonus_pct = _num(v.get("bonus_depreciation_pct"), 0.0)
    itc_pct = _num(v.get("itc_pct"), 0.0)
    ptc_mwh = M(_num(v.get("ptc_usd_mwh"), 0.0))
    ptc_years = int(v.get("ptc_years", 10))
    carbon_price = M(_num(v.get("carbon_price_usd_t"), 0.0))
    carbon_t_per_year = _num(v.get("carbon_credits_t_per_year"), 0.0)
    carbon_costs = M(_num(v.get("carbon_annual_cost_usd"), 0.0))
    wc_pct_net = v.get("working_capital_pct_revenue")
    wc_recv = v.get("wc_receivables_pct_revenue")
    wc_pay = v.get("wc_payables_pct_revenue")
    wc_inv = v.get("wc_inventory_pct_revenue")
    if wc_recv is not None or wc_pay is not None or wc_inv is not None:
        wc_pct_net_eff = _num(wc_recv) - _num(wc_pay) + _num(wc_inv)
    else:
        wc_pct_net_eff = _num(wc_pct_net, 0.05)
    target_dscr = _num(v.get("target_dscr"), 1.30)
    salvage_pct = _num(v.get("salvage_pct_capex"), 0.0)
    grant_usd = M(_num(v.get("grant_usd"), 0.0))
    construction_years = int(v.get("construction_years", 0))
    commitment_fee_pct = _num(v.get("commitment_fee_pct"), 0.0)
    dsra_months = _num(v.get("dsra_months_of_debt_service"), 0.0)
    mra_usd = M(_num(v.get("mra_usd"), 0.0))
    insurance0 = M(_num(v.get("insurance_usd_yr"), 0.0))
    r_ins = _num(v.get("insurance_escalation"), r_cost)
    land_cost = M(_num(v.get("land_cost_usd"), 0.0))
    land_lease0 = M(_num(v.get("land_lease_usd_yr"), 0.0))
    r_land = _num(v.get("land_lease_escalation"), r_cost)
    contract_om0 = M(_num(v.get("contract_om_usd_yr"), 0.0))
    r_contract = _num(v.get("contract_om_escalation"), r_cost)
    ppa_share = _num(v.get("ppa_share_pct"), 0.0) / 100.0
    ppa_years = int(v.get("ppa_years", 0))
    ppa_price0 = v.get("ppa_price_usd_mwh")
    ppa_curve = v.get("ppa_price_curve_usd_mwh")
    merchant_curve = v.get("merchant_price_curve_usd_mwh")
    capture_factor = _num(v.get("capture_price_factor"), 1.0)
    if ppa_share > 0 and ppa_years > 0 and ppa_price0 is None and not ppa_curve:
        raise ValueError("ppa_share_pct > 0 requires ppa_price_usd_mwh or ppa_price_curve_usd_mwh "
                         "(PPA price must not be silently defaulted to the merchant price).")
    capacity_rev_kw = M(_num(v.get("capacity_revenue_usd_kw_yr"), 0.0))
    capacity_credit = v.get("capacity_credit", tdef.get("capacity_credit"))
    if capacity_rev_kw > 0 and capacity_credit is None:
        capacity_credit = 1.0
        warnings.append("capacity_credit not supplied and technology has none: assuming 1.0 for capacity revenue (recorded assumption).")
    capacity_credit = _num(capacity_credit, 0.0)
    ancillary_mwh = M(_num(v.get("ancillary_revenue_usd_mwh"), 0.0))
    curtailment_pct = _num(v.get("curtailment_pct"), 0.0)
    availability = _num(v.get("availability_pct"), 100.0) / 100.0 * (1 - _num(v.get("forced_outage_pct"), 0.0) / 100.0)
    mid_year = bool(v.get("mid_year_convention", False))
    vat_pct = _num(v.get("vat_pct_capex"), 0.0)
    vat_recoverable = bool(v.get("vat_recoverable", True))
    wht_pct = _num(v.get("withholding_tax_on_interest_pct"), 0.0)
    cov_lockup = v.get("covenant_dscr_lockup")
    cov_default = v.get("covenant_dscr_default")
    cure_enabled = bool(v.get("equity_cure_enabled", False))
    cure_max = M(_num(v.get("equity_cure_max_usd_yr"), 0.0))
    asset_sale_year = v.get("asset_sale_year")
    asset_sale_price = v.get("asset_sale_price_usd")
    if asset_sale_year is not None and asset_sale_price is None:
        raise ValueError("asset_sale_year requires asset_sale_price_usd.")
    if asset_sale_price is not None:
        asset_sale_price = M(asset_sale_price)
    decom_usd = M(_num(v.get("decommissioning_usd"), 0.0))
    if decom_usd == 0 and v.get("decommissioning_kw") is not None:
        decom_usd = M(_num(v.get("decommissioning_kw"))) * cap_kw
    green_fee0 = M(_num(v.get("green_finance_fee_usd_yr"), 0.0))

    # ---- savings lines + measure CAPEX (D1) ----
    savings_raw = v.get("carrier_savings") or {}
    if not isinstance(savings_raw, dict):
        raise ValueError("carrier_savings must be an object mapping carrier keys to {qty_saved, unit_price, escalation, capex_measure_usd?}.")
    savings: dict[str, dict[str, float]] = {}
    measure_capex_from_lines = 0.0
    for key, s in savings_raw.items():
        if not isinstance(s, dict):
            raise ValueError(f"carrier_savings['{key}'] must be an object with qty_saved/unit_price.")
        try:
            line = {"qty_saved": _num(s.get("qty_saved")), "unit_price": M(_num(s.get("unit_price"))),
                    "escalation": _num(s.get("escalation"), r_rev),
                    "capex_measure_usd": M(_num(s.get("capex_measure_usd")))}
        except (TypeError, ValueError) as ex:
            raise ValueError(f"carrier_savings['{key}'] has a non-numeric value: {ex}") from ex
        savings[key] = line
        measure_capex_from_lines += line["capex_measure_usd"]
    if v.get("capex_measure_usd") is not None:
        measure_capex_total = M(_num(v.get("capex_measure_usd")))
        measure_capex_source = "explicit capex_measure_usd input"
    else:
        measure_capex_total = measure_capex_from_lines
        measure_capex_source = "summed from carrier_savings lines (capex_measure_usd)"
    measure_year = int(v.get("saving_measure_year", 0))  # 0 = at close; >=1 operating year
    if measure_year > life:
        raise ValueError(f"saving_measure_year={measure_year} exceeds life_years={life}.")
    measure_life = int(v.get("saving_measure_life_years", 0)) or None
    measure0 = measure_capex_total if measure_year == 0 else 0.0

    grant_itc = itc_pct / 100.0 * base_capex
    grant_total = grant_usd + grant_itc
    vat_amount = vat_pct / 100.0 * (base_capex + land_cost + measure0)
    vat_nonrec = 0.0 if vat_recoverable else vat_amount
    vat_receivable0 = vat_amount if vat_recoverable else 0.0

    # eligible (debt-fundable) uses at close, before IDC/fees
    eligible0 = base_capex + land_cost + measure0 + vat_nonrec
    fundable = max(0.0, eligible0 - grant_total)

    # ---- generation / revenue / cost annual arrays (operating years) ----
    gen1 = cap_kw * cf_factor * 8760.0 / 1000.0
    gen_avail, gen_sold, revs, opex_arr, ebitda_arr = [], [], [], [], []
    rev_detail: list[dict[str, float]] = []
    cost_detail: list[dict[str, float]] = []
    other_rev_items = v.get("other_revenue_items") or []
    other_cost_items = v.get("other_cost_items") or []
    for it in list(other_rev_items) + list(other_cost_items):
        if not isinstance(it, dict) or "year1_usd" not in it:
            raise ValueError("other_revenue_items/other_cost_items entries require {name, year1_usd, escalation?, start_year?, years?}.")
    for y in range(1, life + 1):
        gen_y = gen1 * (1 - degr) ** (y - 1) * availability
        sold_y = gen_y * (1 - curtailment_pct / 100.0)
        # PPA / merchant split
        ppa_frac = ppa_share if y <= ppa_years else 0.0
        if merchant_curve:
            m_price = M(float(merchant_curve[y - 1])) if y - 1 < len(merchant_curve) else M(float(merchant_curve[-1]))
        else:
            m_price = price_merchant0 * (1 + r_rev) ** (y - 1) * capture_factor
        if ppa_curve:
            p_price = M(float(ppa_curve[y - 1])) if y - 1 < len(ppa_curve) else M(float(ppa_curve[-1]))
        elif ppa_price0 is not None:
            p_price = M(float(ppa_price0)) * (1 + r_rev) ** (y - 1)
        else:
            p_price = m_price
        merchant_rev = sold_y * (1 - ppa_frac) * m_price
        ppa_rev = sold_y * ppa_frac * p_price
        rev = merchant_rev + ppa_rev
        if y <= ptc_years:
            rev += sold_y * ptc_mwh
        carbon_rev = carbon_t_per_year * carbon_price * (1 + r_rev) ** (y - 1)
        rev += carbon_rev - carbon_costs * (1 + r_cost) ** (y - 1)
        cap_rev = capacity_rev_kw * capacity_credit * cap_kw * (1 + r_rev) ** (y - 1)
        anc_rev = ancillary_mwh * sold_y * (1 + r_rev) ** (y - 1)
        rev += cap_rev + anc_rev
        sav_rev = 0.0
        for s in savings.values():
            sav_rev += s["qty_saved"] * s["unit_price"] * (1 + s["escalation"]) ** (y - 1)
        rev += sav_rev
        oth_rev = 0.0
        for it in other_rev_items:
            sy = int(it.get("start_year", 1)); ny = it.get("years")
            if y >= sy and (ny is None or y < sy + int(ny)):
                oth_rev += M(_num(it.get("year1_usd"))) * (1 + _num(it.get("escalation"), r_rev)) ** (y - sy)
        rev += oth_rev
        fixed_om = fixed_om_kw * cap_kw * (1 + r_cost) ** (y - 1)
        var_cost = var_om * gen_y
        fuel_cost = fuel * gen_y * (1 + r_fuel) ** (y - 1)
        ins_cost = insurance0 * (1 + r_ins) ** (y - 1)
        land_cost_y = land_lease0 * (1 + r_land) ** (y - 1)
        contract_cost = contract_om0 * (1 + r_contract) ** (y - 1)
        green_cost = green_fee0 * (1 + r_cost) ** (y - 1)
        oth_cost = 0.0
        for it in other_cost_items:
            sy = int(it.get("start_year", 1)); ny = it.get("years")
            if y >= sy and (ny is None or y < sy + int(ny)):
                oth_cost += M(_num(it.get("year1_usd"))) * (1 + _num(it.get("escalation"), r_cost)) ** (y - sy)
        opex = fixed_om + var_cost + fuel_cost + ins_cost + land_cost_y + contract_cost + green_cost + oth_cost
        gen_avail.append(gen_y); gen_sold.append(sold_y); revs.append(rev); opex_arr.append(opex)
        ebitda_arr.append(rev - opex)
        rev_detail.append({"merchant": merchant_rev, "ppa": ppa_rev, "capacity": cap_rev, "ancillary": anc_rev,
                           "carbon_revenue": carbon_rev, "carrier_savings": sav_rev, "other": oth_rev})
        cost_detail.append({"fixed_om": fixed_om, "variable_om": var_cost, "fuel": fuel_cost, "insurance": ins_cost,
                            "land_lease": land_cost_y, "contract_om": contract_cost, "green_finance_fees": green_cost, "other": oth_cost})
    wc_stock = [0.0] * life
    for y in range(1, life + 1):
        wc_stock[y - 1] = 0.0 if y == life else wc_pct_net_eff * revs[y - 1]
    wc_change_arr = []
    prev = 0.0
    for y in range(life):
        wc_change_arr.append(wc_stock[y] - prev)
        prev = wc_stock[y]

    # ---- debt tranches ----
    debt_frac = _num(v.get("debt_fraction"), 0.0)
    debt_rate = _num(v.get("debt_rate"), 0.05)
    debt_tenor = int(v.get("debt_tenor_years", 15))
    sculpted_default = bool(v.get("debt_sculpted", False))
    rate_esc_default = _num(v.get("debt_rate_escalation"), 0.0)
    tranches_in = v.get("debt_tranches")
    if tranches_in:
        tranches: list[dict[str, Any]] = []
        for i, tr in enumerate(tranches_in):
            if not isinstance(tr, dict):
                raise ValueError(f"debt_tranches[{i}] must be an object.")
            tenor_i = int(tr.get("tenor_years", debt_tenor))
            if tenor_i < 1:
                raise ValueError(f"debt_tranches[{i}].tenor_years must be >= 1.")
            rate_i = _num(tr.get("rate", debt_rate))
            if rate_i <= -1:
                raise ValueError(f"debt_tranches[{i}].rate must be > -1.")
            tranches.append({
                "name": str(tr.get("name", f"tranche_{i+1}")),
                "amount_usd": (M(_num(tr.get("amount_usd"))) if tr.get("amount_usd") is not None else None),
                "fraction_of_debt": (_num(tr.get("fraction_of_debt")) if tr.get("fraction_of_debt") is not None else None),
                "rate": rate_i, "tenor_years": tenor_i,
                "sculpted": bool(tr.get("sculpted", sculpted_default)),
                "rate_escalation": _num(tr.get("rate_escalation"), rate_esc_default),
            })
    else:
        tranches = [{"name": "senior", "amount_usd": None, "fraction_of_debt": 1.0, "rate": debt_rate,
                     "tenor_years": debt_tenor, "sculpted": sculpted_default, "rate_escalation": rate_esc_default}]

    def resolve_principals(weights_cap: dict[str, float] | None = None) -> Any:
        """Tranche cash principals from amounts / fractions / debt_fraction."""
        out = []
        total_explicit = sum(t["amount_usd"] for t in tranches if t["amount_usd"] is not None)
        frac_sum = sum(t["fraction_of_debt"] for t in tranches if t["fraction_of_debt"] is not None)
        for t in tranches:
            if t["amount_usd"] is not None:
                p = t["amount_usd"]
            elif t["fraction_of_debt"] is not None:
                base = fundable if total_explicit == 0 else max(0.0, eligible0 - grant_total)
                p = debt_frac * base * (t["fraction_of_debt"] / frac_sum if frac_sum else 0.0) if total_explicit == 0 else t["fraction_of_debt"] * total_explicit
            else:
                p = 0.0
            if weights_cap is not None:
                p = min(p, weights_cap.get(t["name"], p))
            out.append({**t, "principal_usd": max(0.0, p)})
        return out

    # ---- construction spend / IDC / commitment fees ----
    spend_annual = []
    if construction_years > 0:
        profile_in = v.get("capex_spend_profile")
        if profile_in:
            if len(profile_in) != construction_years or sum(float(x) for x in profile_in) <= 0:
                raise ValueError("capex_spend_profile must have one positive entry per construction year.")
            ssum = sum(float(x) for x in profile_in)
            if abs(ssum - 1.0) > 1e-9:
                warnings.append(f"capex_spend_profile sums to {ssum:.4f}; normalised to 1.0.")
            profile = [float(x) / ssum for x in profile_in]
        else:
            profile = [1.0 / construction_years] * construction_years
        spend_annual = [(base_capex + land_cost + measure0) * profile[i] for i in range(construction_years)]
    else:
        profile = []

    def construction_calc(principals_total: float, wavg_rate: float) -> Any:
        """Returns (idc_total, fees_total, debt_drawn_by_year, idc_by_year)."""
        if construction_years <= 0:
            return 0.0, 0.0, [], [], []
        idc_rate_use = _num(v.get("idc_rate"), wavg_rate)
        frac_debt = (principals_total / fundable) if fundable > 0 else 0.0
        frac_debt = min(max(frac_debt, 0.0), 1.0)
        bal = 0.0
        idc_by, draws_by, fees_by = [], [], []
        fees_total = 0.0
        committed = principals_total
        for i in range(construction_years):
            draw = frac_debt * spend_annual[i]
            avg_bal = bal + 0.5 * draw
            undrawn_avg = max(0.0, committed - (bal + draw) + 0.5 * draw)
            fee = commitment_fee_pct / 100.0 * undrawn_avg * (1.0)  # % per annum on avg undrawn
            fees_total += fee
            fees_by.append(fee)
            idc_y = avg_bal * idc_rate_use + 0.5 * (frac_debt * fee) * idc_rate_use
            idc_by.append(idc_y)
            draws_by.append(draw + frac_debt * fee)
            bal += draw + frac_debt * fee + idc_y
        return sum(idc_by), fees_total, draws_by, idc_by, fees_by

    def dep_annual_for(basis: float) -> Any:
        return _depreciation_schedule(basis, life, dep_method, dep_rate, bonus_pct)

    def measure_dep_annual() -> Any:
        if measure_year == 0 or measure_capex_total <= 0 or measure_year > life:
            return [0.0] * life
        mlife = measure_life or (life - measure_year + 1)
        arr = [0.0] * life
        amt = measure_capex_total / mlife
        for y in range(measure_year, min(life, measure_year + mlife - 1) + 1):
            arr[y - 1] = amt
        return arr

    measure_dep = measure_dep_annual()
    grant_amort_annual = grant_total / life if life else 0.0

    def tax_for_years(interest_path: Any, basis_dep: Any) -> Any:
        """Annual (tax, used, created, balance) with loss ledger (levered)."""
        led = _LossLedger(carry_years, loss_limit_pct)
        out = []
        for y in range(1, life + 1):
            ebt = ebitda_arr[y - 1] - basis_dep[y - 1] - measure_dep[y - 1] + grant_amort_annual \
                - interest_path[y] - wht_pct / 100.0 * interest_path[y]
            if y == life:
                ebt += salvage_pct * eligible0 - decom_usd
            if asset_sale_year is not None and y == int(asset_sale_year):
                ebt += 0.0  # gain added in main loop (needs book); est excludes - documented approx
            used, after, created = led.apply(y, ebt)
            out.append((round(after * tax_rate, 10), used, created, led.balance()))
        return out

    def cfads_estimate(interest_path: Any, service_path: Any, basis_dep: Any) -> Any:
        taxes = tax_for_years(interest_path, basis_dep)
        dsra_bal = 0.0
        cfads = []
        for y in range(1, life + 1):
            tgt = (dsra_months / 12.0) * service_path[y] if dsra_months > 0 and y < len(service_path) else 0.0
            d_res = tgt - dsra_bal
            dsra_bal = tgt
            mra_d = 0.0
            cfads.append(ebitda_arr[y - 1] - taxes[y - 1][0] - wht_pct / 100.0 * interest_path[y]
                         - wc_change_arr[y - 1] - d_res - mra_d)
        return cfads

    # ---- solve debt (sculpting fixed point, D2) ----
    idc_total = 0.0
    fees_total = 0.0
    principals = resolve_principals()
    schedules_by_tranche: list[list[dict[str, Any]]] = []
    combined_sched: list[dict[str, Any]] = []
    debt_capacity_capped = False
    for _outer in range(8):
        basis = eligible0 + idc_total + fees_total
        dep_base = dep_annual_for(max(0.0, basis - land_cost))
        any_sculpted = any(t["sculpted"] for t in principals)
        interest_path = [0.0] * (life + 2)
        service_path = [0.0] * (life + 2)
        inner_principals = [dict(t) for t in principals]
        for _inner in range(60 if any_sculpted else 1):
            cfads_est = cfads_estimate(interest_path, service_path, dep_base)
            new_principals = []
            total_p = sum(t["principal_usd"] for t in inner_principals) or 1.0
            for t in inner_principals:
                p = t["principal_usd"]
                if t["sculpted"] and p > 0:
                    share = p / total_p if len(inner_principals) > 1 else 1.0
                    r_i = t["rate"]
                    cap = sum((cfads_est[y] * share / target_dscr) / (1 + r_i) ** (y + 1)
                              for y in range(min(t["tenor_years"], life)))
                    if cap < p * 0.999999:
                        debt_capacity_capped = True
                    p = min(p, max(0.0, cap))
                new_principals.append({**t, "principal_usd": p})
            # build schedules
            scheds = []
            for t in new_principals:
                share = (t["principal_usd"] / sum(x["principal_usd"] for x in new_principals)) if sum(x["principal_usd"] for x in new_principals) > 0 else 0.0
                cf_use = [c * (share if len(new_principals) > 1 and t["sculpted"] else 1.0) for c in cfads_est] if t["sculpted"] else cfads_est
                scheds.append(debt_schedule(t["principal_usd"], t["rate"], t["tenor_years"], cf_use,
                                            sculpted=t["sculpted"], target_dscr=target_dscr,
                                            rate_escalation=t["rate_escalation"]))
            def combine(scheds_: Any) -> Any:
                comb = []
                maxlen = max((len(s) for s in scheds_), default=0)
                for yi in range(maxlen):
                    interest = sum(s[yi]["interest"] for s in scheds_ if yi < len(s))
                    princp = sum(s[yi]["principal"] for s in scheds_ if yi < len(s))
                    service = sum(s[yi]["debt_service"] for s in scheds_ if yi < len(s))
                    closing = sum(s[yi]["closing_balance"] for s in scheds_ if yi < len(s))
                    opening = sum(s[yi]["opening_balance"] for s in scheds_ if yi < len(s))
                    comb.append({"year": yi + 1, "interest": interest, "principal": princp, "debt_service": service,
                                 "opening_balance": opening, "closing_balance": closing,
                                 "rate": (interest / opening if opening > 0 else 0.0)})
                return comb
            combined = combine(scheds)
            new_interest = [0.0] * (life + 2)
            new_service = [0.0] * (life + 2)
            for row in combined:
                new_interest[row["year"]] = row["interest"]
                new_service[row["year"]] = row["debt_service"]
            new_interest[0] = combined[0]["interest"] if combined else 0.0
            new_service[0] = combined[0]["debt_service"] if combined else 0.0
            delta = max([abs(new_interest[i] - interest_path[i]) for i in range(life + 1)] + [0.0])
            pdiff = max([abs(a["principal_usd"] - b["principal_usd"]) for a, b in zip(new_principals, inner_principals)] + [0.0])
            interest_path, service_path = new_interest, new_service
            inner_principals = new_principals
            schedules_by_tranche, combined_sched = scheds, combined
            if not any_sculpted or (delta < 1e-6 and pdiff < 1e-6):
                break
        principals = inner_principals
        total_drawn = sum(t["principal_usd"] for t in principals)
        wavg_rate = (sum(t["principal_usd"] * t["rate"] for t in principals) / total_drawn) if total_drawn > 0 else debt_rate
        new_idc, new_fees, draws_by, idc_by, fees_by = construction_calc(total_drawn, wavg_rate)
        if abs(new_idc - idc_total) < 1e-6 and abs(new_fees - fees_total) < 1e-6:
            idc_total, fees_total = new_idc, new_fees
            break
        idc_total, fees_total = new_idc, new_fees

    debt_drawn_cash = sum(t["principal_usd"] for t in principals)
    try:
        _last_draws_by, _last_fees_by = draws_by, fees_by  # noqa: F821 - set in debt loop when construction>0
    except NameError:
        _last_draws_by, _last_fees_by = [], []
    # balance COD includes drawn cash + capitalised IDC + debt share of fees already in draws;
    # construction_calc draws include fee debt-share, IDC accrued added to balance:
    debt_balance_cod = debt_drawn_cash + (idc_total if construction_years > 0 else 0.0)
    # NOTE: schedules were built on principal_usd (cash drawn). If IDC>0 the COD
    # balance exceeds schedule opening by IDC; we add IDC to the first-year
    # opening/closing path by treating IDC as an addition to principal repaid
    # last: adjust final schedule year closing/principal so total principal
    # repaid = debt_balance_cod. For transparency rebuild schedules on
    # principal+IDC allocated pro-rata when construction>0.
    if construction_years > 0 and idc_total > 0 and debt_drawn_cash > 0:
        scale = debt_balance_cod / debt_drawn_cash
        principals = [{**t, "principal_usd": t["principal_usd"] * scale} for t in principals]
        # debt_drawn_cash stays the cash drawn; balance principals now include IDC
        basis = eligible0 + idc_total + fees_total
        dep_base = dep_annual_for(max(0.0, basis - land_cost))
        cfads_est = cfads_estimate([0.0] * (life + 2), [0.0] * (life + 2), dep_base)
        schedules_by_tranche = []
        for t in principals:
            cf_use = cfads_est
            if t["sculpted"]:
                # sculpt to the (already sized) principal using cfads_est approx:
                cf_use = cfads_est
            schedules_by_tranche.append(debt_schedule(t["principal_usd"], t["rate"], t["tenor_years"], cf_use,
                                                      sculpted=t["sculpted"], target_dscr=target_dscr,
                                                      rate_escalation=t["rate_escalation"]))
        combined_sched = []
        maxlen = max((len(s) for s in schedules_by_tranche), default=0)
        for yi in range(maxlen):
            interest = sum(s[yi]["interest"] for s in schedules_by_tranche if yi < len(s))
            princp = sum(s[yi]["principal"] for s in schedules_by_tranche if yi < len(s))
            service = sum(s[yi]["debt_service"] for s in schedules_by_tranche if yi < len(s))
            closing = sum(s[yi]["closing_balance"] for s in schedules_by_tranche if yi < len(s))
            opening = sum(s[yi]["opening_balance"] for s in schedules_by_tranche if yi < len(s))
            combined_sched.append({"year": yi + 1, "interest": interest, "principal": princp, "debt_service": service,
                                   "opening_balance": opening, "closing_balance": closing,
                                   "rate": (interest / opening if opening > 0 else 0.0)})
    if debt_capacity_capped:
        warnings.append("Sculpted debt was capped at debt capacity (PV of CFADS/target DSCR); proceeds below the requested debt_fraction.")
    basis = eligible0 + idc_total + fees_total
    dep_base = dep_annual_for(max(0.0, basis - land_cost))
    annual_interest = [0.0] * life
    annual_principal = [0.0] * life
    annual_service = [0.0] * life
    annual_rate = [0.0] * life
    for row in combined_sched:
        yy = int(row["year"])
        if 1 <= yy <= life:
            annual_interest[yy - 1] = row["interest"]
            annual_principal[yy - 1] = row["principal"]
            annual_service[yy - 1] = row["debt_service"]
            annual_rate[yy - 1] = row.get("rate", 0.0)

    # DSRA at COD (from year-1 service)
    dsra0 = (dsra_months / 12.0) * (annual_service[0] if annual_service else 0.0)
    # Equity injection total (sources = uses at COD)
    uses_cash = eligible0 + fees_total + vat_receivable0 + dsra0 + mra_usd
    equity_total = max(0.0, uses_cash - debt_drawn_cash - grant_total)
    capex_total_indicator = base_capex + land_cost + measure0 + vat_nonrec

    sale_book_note = ""
    # ---- operating loop (annual tax/interest; periods expand flows evenly) ----
    led = _LossLedger(carry_years, loss_limit_pct)
    rows: list[dict[str, Any]] = []
    is_rows, cfs_rows, bs_rows = [], [], []
    book = max(0.0, basis - land_cost)  # depreciable PPE book (excl. land)
    land_book = land_cost
    share_capital = equity_total
    retained = 0.0
    cash = 0.0
    vat_receivable = vat_receivable0
    dsra_bal = dsra0
    mra_bal = mra_usd
    debt_bal = debt_balance_cod
    wc_prev = 0.0
    tax_ledger_hist = []
    annual_cfads: list[float] = []
    annual_dscr: list[Any] = []
    sold_flag = False
    for y in range(1, life + 1):
        dep_y = 0.0 if sold_flag else (dep_base[y - 1] + measure_dep[y - 1])
        if measure_year == y and measure_capex_total > 0 and not sold_flag:
            book += measure_capex_total  # measure asset enters PPE in its implementation year (D1)
        ebitda = ebitda_arr[y - 1]
        interest_y = annual_interest[y - 1]
        wht_y = wht_pct / 100.0 * interest_y
        sale_gain = 0.0
        sale_proceeds = 0.0
        if asset_sale_year is not None and y == int(asset_sale_year) and not sold_flag:
            book_before_sale = book - dep_y + land_book
            sale_proceeds = float(asset_sale_price or 0.0)
            sale_gain = sale_proceeds - book_before_sale
            sale_book_note = f"Asset sold in year {y}: proceeds {sale_proceeds:,.2f}, book {book_before_sale:,.2f}, gain {sale_gain:,.2f} taxed in EBT (recapture). "
        salvage_proceeds = salvage_pct * eligible0 if (y == life and not sold_flag and asset_sale_year is None) else 0.0
        residual_book = max(0.0, book - dep_y) if not sold_flag else 0.0
        salvage_y = salvage_proceeds - residual_book if salvage_proceeds else 0.0
        year_open_book = book
        sale_disposal_ppe = (year_open_book - dep_y) if (asset_sale_year is not None and y == int(asset_sale_year) and not sold_flag) else 0.0
        sale_disposal_land = land_book if (asset_sale_year is not None and y == int(asset_sale_year) and not sold_flag) else 0.0
        decom_y = decom_usd if y == life else 0.0
        ebt = ebitda - dep_y + grant_amort_annual + sale_gain + salvage_y - decom_y - interest_y - wht_y
        used, taxable, created = led.apply(y, ebt)
        tax_y = taxable * tax_rate
        tax_ledger_hist.append({"year": y, "loss_used": round(used, 2), "loss_created": round(created, 2),
                                "loss_balance": round(led.balance(), 2), "tax": round(tax_y, 2)})
        ni = ebt - tax_y
        # unlevered tax is computed once, in the project-series pass below
        # (own loss ledger, no interest/WHT).
        # reserves movements (annual)
        service_next = annual_service[y] if y < len(annual_service) else 0.0
        dsra_target = (dsra_months / 12.0) * service_next if dsra_months > 0 else 0.0
        if debt_bal - annual_principal[y - 1] <= 1e-9:
            dsra_target = 0.0
        d_dsra = dsra_target - dsra_bal
        dsra_bal = dsra_target
        d_mra = -mra_bal if y == life else 0.0
        if y == life:
            mra_bal = 0.0
        wc_now = wc_stock[y - 1]
        d_wc = wc_now - wc_prev
        cfads_y = ebitda - tax_y - wht_y - d_wc - d_dsra - d_mra
        annual_cfads.append(cfads_y)
        service_y = annual_service[y - 1]
        dscr_y = (cfads_y / service_y) if service_y > 1e-9 else None
        annual_dscr.append(dscr_y)
        # covenants + equity cure (annual)
        covenant_status = "ok"
        distributions_blocked = False
        cure_y = 0.0
        if dscr_y is not None:
            if cov_default is not None and dscr_y < cov_default:
                covenant_status = "default"
            elif cov_lockup is not None and dscr_y < cov_lockup:
                covenant_status = "lockup"
            if covenant_status in ("lockup", "default"):
                distributions_blocked = True
                if cure_enabled and cure_max >= 0:
                    target = cov_lockup if cov_lockup is not None else cov_default
                    need = max(0.0, target * service_y - cfads_y) if target is not None else 0.0
                    if need > 0 and need <= cure_max + 1e-9:
                        cure_y = need
                        covenant_status = "cured"
                        distributions_blocked = False
                    elif need > 0:
                        warnings.append(f"Year {y}: equity cure required {need:,.2f} USD exceeds equity_cure_max_usd_yr={cure_max:,.2f}; covenant breach uncured (DSCR {dscr_y:.3f}).")
        # VAT recovery in first operating year
        vat_rec_y = vat_receivable if y == 1 else 0.0
        if y == 1:
            vat_receivable = 0.0
        measure_cash_y = measure_capex_total if (measure_year == y) else 0.0
        # period expansion
        P = periods_per_year
        for p in range(P):
            dep_p = dep_y / P
            book = max(0.0, book - dep_p) if not sold_flag else book
            if asset_sale_year is not None and y == int(asset_sale_year) and p == P - 1:
                # sold at year-end: zero books after final period of sale year
                pass
            princ_p = annual_principal[y - 1] / P
            if P == 1:
                int_p = interest_y
            else:
                r_ann = annual_rate[y - 1]
                r_p = (1 + r_ann) ** (1.0 / P) - 1 if r_ann > -1 else 0.0
                int_p = debt_bal * r_p
            debt_bal = max(0.0, debt_bal - princ_p)
            cfads_p = cfads_y / P
            ni_p = ni / P
            tax_p = tax_y / P
            wht_p = wht_y / P
            d_wc_p = d_wc / P
            d_res_p = (d_dsra + d_mra) / P
            vat_p = vat_rec_y / P
            cure_p = cure_y / P
            decom_p = decom_y / P
            salvage_p = salvage_y / P
            sale_p = sale_proceeds / P
            gain_p = sale_gain / P
            # cash roll: NI + dep - grant amort(non-cash) - ΔWC - principal - ΔReserves
            #                 + VAT recovered - measure CAPEX + sale gain&book via proceeds
            #                 + cure + decom expense add-back - decom cash paid
            # (interest & WHT & tax already in NI; salvage gain in NI = cash, book 0)
            cash_before = cash
            measure_p = measure_cash_y / P
            # NB: decom_p expense is in NI (provision); +decom_p add-back and
            # -decom_p cash paid net to zero here, leaving NI's after-tax
            # effect - exactly the provision accounting (see module docstring).
            cash += (ni_p + dep_p - grant_amort_annual / P - d_wc_p - princ_p - d_res_p
                     + vat_p - measure_p + cure_p
                     + (sale_disposal_ppe + sale_disposal_land) / P)
            retained += ni_p
            share_capital += cure_p
            # balance components at period end
            if sold_flag:
                ppe_now, land_now = 0.0, 0.0
            elif sale_disposal_ppe or sale_disposal_land:
                frac_done = (p + 1) / P
                ppe_now = max(0.0, year_open_book - dep_y * frac_done - sale_disposal_ppe * frac_done)
                land_now = land_book * (1 - frac_done)
            else:
                ppe_now, land_now = book, land_book
            wc_now_p = wc_now if p == P - 1 else (wc_prev + d_wc * (p + 1) / P)
            if y == life and p == P - 1:
                wc_now_p = 0.0
            dsra_now = dsra_bal if p == P - 1 else dsra_bal - d_dsra * (P - 1 - p) / P
            mra_now = mra_bal if p == P - 1 else mra_bal - d_mra * (P - 1 - p) / P
            vat_now = vat_receivable if p == P - 1 else (vat_receivable0 / P * (P - 1 - p) if y == 1 else 0.0)
            total_assets = ppe_now + land_now + wc_now_p + vat_now + dsra_now + mra_now + cash
            deferred_now = max(0.0, grant_total - grant_amort_annual * ((y - 1) * P + p + 1) / P)
            total_le = debt_bal + deferred_now + share_capital + retained
            bal_check = total_assets - total_le
            equity_cf_p = cfads_p - (int_p + princ_p) - decom_p + salvage_p + sale_p + vat_p - measure_p - cure_p
            if p == P - 1 and y == life:
                pass  # WC recovery already inside CFADS via ΔWC
            dscr_p = (cfads_p / (int_p + princ_p)) if (int_p + princ_p) > 1e-9 else None
            row = {
                "year": y, "period": (y - 1) * P + p + 1,
                "generation_mwh": round(gen_sold[y - 1] / P, 2),
                "generation_available_mwh": round(gen_avail[y - 1] / P, 2),
                "curtailment_mwh": round((gen_avail[y - 1] - gen_sold[y - 1]) / P, 2),
                "revenue": round(revs[y - 1] / P, 2), "opex_cash": round(opex_arr[y - 1] / P, 2),
                "ebitda": round(ebitda / P, 2), "depreciation": round(dep_p, 2),
                "grant_amortization": round(grant_amort_annual / P, 2),
                "ebit": round((ebitda - dep_y) / P, 2),
                "interest": round(int_p, 2), "withholding_tax": round(wht_p, 2),
                "ebt": round(ebt / P, 2), "tax": round(tax_p, 2), "tax_loss_used": round(used / P, 2),
                "loss_carryforward_balance": round(led.balance(), 2),
                "net_income": round(ni_p, 2), "cfads": round(cfads_p, 2),
                "debt_service": round(int_p + princ_p, 2), "principal": round(princ_p, 2),
                "debt_balance": round(debt_bal, 2),
                "dscr": (round(dscr_p, 4) if dscr_p is not None else None),
                "working_capital": round(wc_now_p, 2),
                "vat_receivable": round(vat_now, 2),
                "dsra_balance": round(dsra_now, 2), "mra_balance": round(mra_now, 2),
                "decommissioning": round(decom_p, 2), "salvage": round(salvage_p, 2),
                "asset_sale_proceeds": round(sale_p, 2),
                "equity_cure": round(cure_p, 2), "covenant_status": covenant_status,
                "distributions_blocked": distributions_blocked,
                "equity_cashflow": round(equity_cf_p, 2),
                "ppe_book": round(ppe_now, 2), "land_book": round(land_now, 2),
                "cash_balance": round(cash, 2),
                "total_assets": round(total_assets, 2),
                "total_liabilities_equity": round(total_le, 2),
                "balance_check": round(bal_check, 2),
                "revenue_detail": {k: round(val / P, 2) for k, val in rev_detail[y - 1].items()},
                "cost_detail": {k: round(val / P, 2) for k, val in cost_detail[y - 1].items()},
            }
            rows.append(row)
            is_rows.append({"year": y, "period": row["period"], "revenue": row["revenue"], "opex_cash": row["opex_cash"],
                            "ebitda": row["ebitda"], "depreciation": row["depreciation"],
                            "grant_amortization": row["grant_amortization"], "asset_sale_gain": round(gain_p, 2),
                            "ebit": row["ebit"], "interest": row["interest"], "withholding_tax": row["withholding_tax"],
                            "ebt": row["ebt"], "tax": row["tax"], "net_income": row["net_income"]})
            cfs_rows.append({"year": y, "period": row["period"], "net_income": row["net_income"],
                             "add_back_depreciation": row["depreciation"],
                             "less_grant_amortization_noncash": round(-grant_amort_annual / P, 2),
                             "working_capital_change": round(-d_wc_p, 2),
                             "vat_recovered": round(vat_p, 2),
                             "measure_capex": round(-measure_p, 2),
                             "asset_sale_proceeds": round(sale_p, 2),
                             "decommissioning_cash": round(-decom_p, 2),
                             "equity_cure_inflow": round(cure_p, 2),
                             "principal_repaid": round(-princ_p, 2),
                             "reserve_change": round(-d_res_p, 2),
                             "net_cash_flow": round(cash - cash_before, 2), "cash_balance": row["cash_balance"]})
            bs_rows.append({"year": y, "period": row["period"], "ppe_book": row["ppe_book"], "land_book": row["land_book"],
                            "working_capital": row["working_capital"], "vat_receivable": row["vat_receivable"],
                            "dsra": row["dsra_balance"], "mra": row["mra_balance"], "cash": row["cash_balance"],
                            "total_assets": row["total_assets"], "debt": row["debt_balance"],
                            "deferred_grant_income": round(deferred_now, 2),
                            "share_capital": round(share_capital, 2), "retained_earnings": round(retained, 2),
                            "total_liabilities_and_equity": row["total_liabilities_equity"],
                            "balance_check": row["balance_check"]})
        wc_prev = wc_now
        if asset_sale_year is not None and y == int(asset_sale_year) and not sold_flag:
            sold_flag = True
            book = 0.0
            land_book = 0.0
    if sale_book_note:
        warnings.append(sale_book_note.strip())
    if passthrough:
        warnings.append(f"Ignored project-metadata inputs (not cash-flow inputs): {sorted(passthrough)}.")
    neg_cash_years = sorted({r["year"] for r in rows if r["cash_balance"] < -0.01})
    if neg_cash_years:
        warnings.append(f"Cash balance is negative in operating year(s) {neg_cash_years}: the project as sized needs additional liquidity (equity cure / reserve draw) not automatically funded.")

    # ---- equity & project cash-flow series (timeline indices) ----
    P = periods_per_year
    start_date = _to_date(v.get("operation_start_date", "2026-01-01"))
    dates = [start_date]
    for i in range(construction_years * P):
        dates.append(_add_months(start_date, (i + 1) * (12 // P)))
    for j in range(life * P):
        dates.append(_add_months(start_date, (construction_years * P + j + 1) * (12 // P)))
    equity_cfs: list[float] = []
    proj_cfs: list[float] = []
    if construction_years == 0:
        equity_cfs.append(-equity_total)
        proj_cfs.append(-(eligible0 - grant_total))
    else:
        equity_cfs.append(0.0)
        proj_cfs.append(0.0)
        for ci in range(construction_years):
            for _p in range(P):
                spend_p = spend_annual[ci] / P
                fee_p = (_last_fees_by[ci] if ci < len(_last_fees_by) else fees_total / construction_years) / P
                vat_p = (vat_receivable0 * (spend_annual[ci] / (base_capex + land_cost + measure0)) / P) if (base_capex + land_cost + measure0) > 0 else 0.0
                draw_p = (_last_draws_by[ci] if ci < len(_last_draws_by) else debt_drawn_cash / construction_years) / P
                equity_cfs.append(-(spend_p + fee_p + vat_p - draw_p))
                proj_cfs.append(-(spend_p + fee_p + vat_p))
        # COD: reserves funded by equity; grant received
        equity_cfs[-1] += -(dsra0 + mra_usd) + grant_total
        proj_cfs[-1] += grant_total
    # operating periods
    unlev_tax_by_year = []
    led_u2 = _LossLedger(carry_years, loss_limit_pct)
    for y in range(1, life + 1):
        dep_y = dep_base[y - 1] + measure_dep[y - 1]
        gain_y = 0.0
        # recompute sale gain approx for unlevered (book at sale) - reuse levered gain via stored rows sum
        gain_rows = [r for r in rows if r["year"] == y]
        if gain_rows and asset_sale_year is not None and y == int(asset_sale_year):
            gain_y = sum(r.get("asset_sale_proceeds", 0.0) for r in gain_rows) - 0.0
            # gain = proceeds - book: recover from IS rows
            gain_y = sum(next((ir["asset_sale_gain"] for ir in is_rows if ir["period"] == r["period"]), 0.0) for r in gain_rows)
        salv_y = salvage_pct * eligible0 if (y == life and asset_sale_year is None) else 0.0
        decom_y = decom_usd if y == life else 0.0
        ebt_u = ebitda_arr[y - 1] - dep_y + grant_amort_annual + gain_y + salv_y - decom_y
        _, taxable_u2, _ = led_u2.apply(y, ebt_u)
        unlev_tax_by_year.append(taxable_u2 * tax_rate)
    for r in rows:
        y = r["year"]
        proj_p = (ebitda_arr[y - 1] / P - unlev_tax_by_year[y - 1] / P - wc_change_arr[y - 1] / P
                  - (decom_usd / P if y == life else 0.0)
                  + (r["vat_receivable"] * 0)  # placeholder replaced below
                  )
        proj_cfs.append(proj_p)
        equity_cfs.append(r["equity_cashflow"])
    # fix project series precisely (VAT recovery year 1, sale proceeds, measure capex)
    base_idx = len(equity_cfs) - len(rows)
    for i, r in enumerate(rows):
        y = r["year"]
        idx = base_idx + i
        val = ebitda_arr[y - 1] / P - unlev_tax_by_year[y - 1] / P - wc_change_arr[y - 1] / P
        if y == life:
            val -= decom_usd / P
        if y == 1:
            val += vat_receivable0 / P
        if asset_sale_year is not None and y == int(asset_sale_year):
            val += (asset_sale_price or 0.0) / P
        if y == life and asset_sale_year is None:
            val += salvage_pct * eligible0 / P
        if measure_year == y:
            val -= measure_capex_total / P
        proj_cfs[idx] = val
    # NOTE construction-period project flows already include spend; ops start index aligns with dates[ops_start_idx]=COD
    # trim/pad dates to cf length
    while len(dates) < len(proj_cfs):
        dates.append(_add_months(dates[-1], 12 // P))
    dates = dates[:len(proj_cfs)]

    def pv_series(cfs: Any, annual_rate: Any) -> Any:
        if P == 1 and not mid_year:
            return npv(annual_rate, cfs)
        tot = 0.0
        for i, cf in enumerate(cfs):
            t_years = i / P - (0.5 / P if mid_year else 0.0)
            tot += cf / (1 + annual_rate) ** t_years
        return tot

    def irr_annualized(cfs: Any) -> Any:
        roots_p = irr_all(cfs)
        out = []
        for rp in roots_p:
            out.append((1 + rp) ** P - 1 if rp > -1 else rp)
        return out, (min(out, key=abs) if out else None)

    proj_irrs, proj_irr = irr_annualized(proj_cfs)
    eq_irrs, eq_irr = irr_annualized(equity_cfs)
    proj_xirr = xirr(proj_cfs, dates)
    eq_xirr = xirr(equity_cfs, dates)
    pv_in = pv_out = 0.0
    for i, cf in enumerate(proj_cfs):
        t_years = i / P - (0.5 / P if mid_year else 0.0)
        d = cf / (1 + discount) ** t_years
        if d > 0:
            pv_in += d
        else:
            pv_out += -d
    # LLCR (annual)
    llcrs = []
    tenor_max = max((t["tenor_years"] for t in principals), default=0)
    for idx in range(min(tenor_max, life)):
        closing = combined_sched[idx]["closing_balance"] if idx < len(combined_sched) else 0.0
        if closing <= 1e-9:
            continue
        r_d = combined_sched[idx].get("rate", debt_rate) if idx < len(combined_sched) else debt_rate
        pv = sum(annual_cfads[j] / (1 + r_d) ** (j - idx + 1) for j in range(idx, min(max(tenor_max, idx + 1), life)))
        llcrs.append(pv / closing)
    dscrs = [d for d in annual_dscr if d is not None]
    avg_nopat = statistics.mean([r["ebit"] * (1 - tax_rate) for r in rows]) if rows else 0.0
    # discounted payback in years (convert period index)
    def payback_years(cfs: Any, rate_annual: Any, mid: Any) -> Any:
        if P == 1:
            return payback(cfs, rate_annual, mid_year=mid)
        pr = (1 + rate_annual) ** (1.0 / P) - 1
        v = payback(cfs, pr, mid_year=mid)
        return (v / P) if v is not None else None

    bal_checks = [abs(r["balance_check"]) for r in rows] if rows else [0.0]
    indicators = {
        "npv_usd": round(pv_series(proj_cfs, discount), 2),
        "equity_npv_usd": round(pv_series(equity_cfs, discount), 2),
        "irr": proj_irr, "equity_irr": eq_irr,
        "irr_all": proj_irrs, "equity_irr_all": eq_irrs,
        "multiple_irrs": len(proj_irrs) > 1, "multiple_equity_irrs": len(eq_irrs) > 1,
        "xirr_project": proj_xirr, "xirr_equity": eq_xirr,
        "mirr": mirr(equity_cfs, debt_rate, discount),
        "payback_years": payback_years(proj_cfs, 0.0, False),
        "discounted_payback_years": payback_years(proj_cfs, discount, mid_year),
        "benefit_cost_ratio": (pv_in / pv_out if pv_out else None),
        "min_dscr": (min(dscrs) if dscrs else None), "avg_dscr": (statistics.mean(dscrs) if dscrs else None),
        "llcr_at_close": (llcrs[0] if llcrs else None),
        "min_llcr": (min(llcrs) if llcrs else None),
        "roic_avg": (avg_nopat / capex_total_indicator if capex_total_indicator else None),
        "capex_total_usd": round(capex_total_indicator, 2),
        "base_capex_usd": round(base_capex, 2),
        "land_cost_usd": round(land_cost, 2),
        "capex_measure_usd": round(measure_capex_total, 2),
        "capex_measure_source": measure_capex_source,
        "idc_usd": round(idc_total, 2),
        "commitment_fees_usd": round(fees_total, 2),
        "dsra_usd": round(dsra0, 2), "mra_usd": round(mra_usd, 2),
        "vat_usd": round(vat_amount, 2), "vat_recoverable": vat_recoverable,
        "debt_usd": round(debt_balance_cod, 2),
        "debt_drawn_cash_usd": round(debt_drawn_cash, 2),
        "equity_usd": round(equity_total, 2),
        "grant_itc_usd": round(grant_total, 2),
        "total_carbon_credits_t": carbon_t_per_year * life,
        "decommissioning_usd": round(decom_usd, 2),
        "covenant_status": ("default" if any(r["covenant_status"] == "default" for r in rows)
                            else "lockup" if any(r["covenant_status"] == "lockup" for r in rows)
                            else "cured" if any(r["covenant_status"] == "cured" for r in rows) else "ok"),
        "balance_check_last_year": (rows[-1]["balance_check"] if rows else 0.0),
        "balance_check_max_abs_usd": round(max(bal_checks), 6) if bal_checks else 0.0,
        "cfads_definition": "CFADS = EBITDA - taxes paid (income tax on EBT after interest & withholding cost, plus withholding tax) - change in working capital - change in DSRA/MRA reserves",
    }
    trace = {
        "cfads_definition": indicators["cfads_definition"],
        "tax": {"jurisdiction": tax_jurisdiction,
                "loss_carryforward_years": ("indefinite" if carry_years is None else carry_years),
                "loss_utilization_limit_pct": loss_limit_pct,
                "depreciation_method": dep_method, "bonus_depreciation_pct": bonus_pct},
        "construction": {"construction_years": construction_years, "idc_usd": round(idc_total, 2),
                         "commitment_fees_usd": round(fees_total, 2),
                         "note": "IDC capitalised into debt balance and depreciable basis; commitment fees on average undrawn commitment capitalised (documented simplification)."},
        "debt_tranches": [{"name": t["name"], "principal_usd": round(t["principal_usd"], 2), "rate": t["rate"],
                           "tenor_years": t["tenor_years"], "sculpted": t["sculpted"]} for t in principals],
        "currency": {"transaction_currency": currency, "fx_usd_per_unit_applied": fx,
                     "note": "Monetary inputs are denominated in transaction currency and converted to USD reporting." if fx != 1 else "USD reporting."},
        "vat": {"pct_capex": vat_pct, "recoverable": vat_recoverable, "amount_usd": round(vat_amount, 2)},
        "timeline": {"periods_per_year": P, "mid_year_convention": mid_year,
                     "operation_start_date": str(v.get("operation_start_date", "2026-01-01"))},
        "reserves": {"dsra_months_of_debt_service": dsra_months, "dsra_at_close_usd": round(dsra0, 2), "mra_usd": round(mra_usd, 2)},
        "covenants": {"lockup_dscr": cov_lockup, "default_dscr": cov_default, "equity_cure_enabled": cure_enabled,
                      "equity_cure_max_usd_yr": cure_max},
        "assumptions_applied": {
            "technology": tech_key, "capacity_kw": cap_kw, "capacity_factor": cf_factor, "life_years": life,
            "capex_usd_kw": capex_kw, "availability_factor": availability, "curtailment_pct": curtailment_pct,
            "ppa_share_pct": ppa_share * 100, "capture_price_factor": capture_factor,
        },
        "passthrough_metadata_ignored": sorted(passthrough.keys()),
        "asset_sale_note": sale_book_note.strip() or None,
    }
    return {"inputs": inp, "years": rows, "project_cashflows": [round(x, 2) for x in proj_cfs],
            "equity_cashflows": [round(x, 2) for x in equity_cfs], "debt_schedule": combined_sched,
            "indicators": indicators, "income_statement": is_rows, "cash_flow_statement": cfs_rows,
            "balance_sheet": bs_rows, "tax_loss_ledger": tax_ledger_hist,
            "trace": trace, "warnings": warnings}
