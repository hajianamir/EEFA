"""Module: finance. Finance & Investment Appraisal + KPIs + Pro-forma inputs (Sec 5.4/5.5).
Public API is importable from app.modules.finance; cross-module calls use public functions only.
"""
from __future__ import annotations
import math, statistics
from typing import Any
from .assumptions import tech, TECHNOLOGIES
from .valuation import crf

def npv(rate, cashflows) -> float:
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(cashflows))

def irr(cashflows, lo=-0.99, hi=10.0):
    vals = list(cashflows)
    if not vals or all(v == 0 for v in vals): return None
    flo, fhi = npv(lo, vals), npv(hi, vals)
    if flo * fhi > 0: return None
    for _ in range(200):
        mid = (lo + hi) / 2; fm = npv(mid, vals)
        if abs(fm) < 1e-9: return mid
        if flo * fm < 0: hi, fhi = mid, fm
        else: lo, flo = mid, fm
    return (lo + hi) / 2

def mirr(cashflows, finance_rate, reinvest_rate):
    n = len(cashflows) - 1
    pv_costs = sum(-cf / (1 + finance_rate) ** t for t, cf in enumerate(cashflows) if cf < 0)
    fv_pos = sum(cf * (1 + reinvest_rate) ** (n - t) for t, cf in enumerate(cashflows) if cf > 0)
    if pv_costs <= 0 or fv_pos <= 0: return None
    return (fv_pos / pv_costs) ** (1.0 / n) - 1

def payback(cashflows, rate=0.0):
    disc = [cf / (1 + rate) ** t for t, cf in enumerate(cashflows)]
    cum = 0.0
    for t, cf in enumerate(disc):
        prev = cum; cum += cf
        if cum >= 0 and t > 0 and cf != 0:
            return (t - 1) + abs(prev) / abs(cf)
    return None

def wacc(*, debt_fraction, cost_debt_pre_tax, cost_equity, tax_rate=0.0) -> float:
    """EN 17463 VALERI: WACC is the imputed (calculation) interest rate."""
    if not (0 <= debt_fraction <= 1): raise ValueError("debt_fraction must be in [0,1]")
    return debt_fraction * cost_debt_pre_tax * (1 - tax_rate) + (1 - debt_fraction) * cost_equity

def capm(risk_free, beta, equity_risk_premium, country_risk_premium=0.0) -> float:
    return risk_free + beta * equity_risk_premium + country_risk_premium

def debt_schedule(principal, annual_rate, tenor, cfads, sculpted=False, target_dscr=1.30, rate_escalation=0.0):
    """Annuity or DSCR-sculpted amortisation. Returns list of dicts (year>=1)."""
    rows, bal = [], float(principal)
    if principal <= 0 or tenor <= 0: return rows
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
        if t == int(tenor): princ = bal
        bal = max(0.0, bal - princ)
        rows.append({"year": t, "opening_balance": bal + princ, "interest": interest, "principal": princ,
                     "debt_service": interest + princ, "closing_balance": bal, "rate": rate})
        if bal <= 1e-9 and not sculpted: break
    return rows

def build_cashflow(inp: dict[str, Any]) -> dict[str, Any]:
    """Full project cash-flow model. inp keys documented in Help Center."""
    cap_kw = float(inp.get("capacity_kw", 1000.0)); tdef = tech(inp["technology"]) if inp.get("technology") in TECHNOLOGIES else {}
    cf_factor = float(inp.get("capacity_factor", tdef.get("cf", 0.3)))
    life = int(inp.get("life_years", tdef.get("life", 25)))
    capex_kw = float(inp.get("capex_usd_kw", tdef.get("capex_kw", 1000.0)))
    fixed_om_kw = float(inp.get("fixed_om_usd_kw_yr", tdef.get("fixed_om_kw", 15.0)))
    var_om = float(inp.get("var_om_usd_mwh", tdef.get("var_om_mwh", 0.0)))
    fuel = float(inp.get("fuel_usd_mwh", tdef.get("fuel_mwh", 0.0)))
    price = float(inp.get("electricity_price_usd_mwh", 70.0))
    r_rev = float(inp.get("revenue_escalation", 0.02)); r_cost = float(inp.get("cost_escalation", 0.02))
    r_fuel = float(inp.get("fuel_escalation", r_cost)); degr = float(inp.get("degradation", 0.005))
    discount = float(inp.get("discount_rate", 0.07)); tax_rate = float(inp.get("tax_rate", 0.25))
    dep_method = inp.get("depreciation_method", "linear"); dep_rate = float(inp.get("depreciation_rate", 0.10))
    itc_pct = float(inp.get("itc_pct", 0.0)); ptc_mwh = float(inp.get("ptc_usd_mwh", 0.0)); ptc_years = int(inp.get("ptc_years", 10))
    carbon_price = float(inp.get("carbon_price_usd_t", 0.0)); carbon_t_per_year = float(inp.get("carbon_credits_t_per_year", 0.0))
    carbon_costs = float(inp.get("carbon_annual_cost_usd", 0.0))
    wc_pct = float(inp.get("working_capital_pct_revenue", 0.05))
    debt_frac = float(inp.get("debt_fraction", 0.0)); debt_rate = float(inp.get("debt_rate", 0.05))
    debt_tenor = int(inp.get("debt_tenor_years", 15)); sculpted = bool(inp.get("debt_sculpted", False))
    target_dscr = float(inp.get("target_dscr", 1.30)); salvage_pct = float(inp.get("salvage_pct_capex", 0.0))
    savings = inp.get("carrier_savings") or {}  # {carrier:{qty_saved, unit_price, escalation}}
    capex_total = capex_kw * cap_kw
    grant = float(inp.get("grant_usd", 0.0)) + itc_pct * capex_total
    gen1 = cap_kw * cf_factor * 8760.0 / 1000.0
    # first pass revenues/costs (pre-tax, pre-interest) for debt sizing
    revs, gen_arr, ebitda_arr = [], [], []
    for t in range(1, life + 1):
        gen = gen1 * (1 - degr) ** (t - 1)
        rev = gen * price * (1 + r_rev) ** (t - 1)
        if t <= ptc_years: rev += gen * ptc_mwh
        rev += carbon_t_per_year * carbon_price * (1 + r_rev) ** (t - 1) - carbon_costs * (1 + r_cost) ** (t - 1)
        for s in (savings.values() if isinstance(savings, dict) else []):
            rev += float(s.get("qty_saved", 0)) * float(s.get("unit_price", 0)) * (1 + float(s.get("escalation", r_rev))) ** (t - 1)
        opex = (fixed_om_kw * cap_kw * (1 + r_cost) ** (t - 1) + (var_om_mwh if False else var_om) * gen + fuel * gen * (1 + r_fuel) ** (t - 1))
        revs.append(rev); gen_arr.append(gen); ebitda_arr.append(rev - opex)
    debt0 = max(0.0, (capex_total - grant) * debt_frac)
    cfads_est = ebitda_arr
    if sculpted and debt0 > 0:
        # Size debt so sculpted service (CFADS/target DSCR) exactly amortises it:
        # debt capacity = PV at debt rate of CFADS_est/target over the tenor.
        dep_straight = capex_total / life
        cfads_est, wc_e = [], 0.0
        for t_idx, eb in enumerate(ebitda_arr):
            tax_est = max(0.0, (eb - dep_straight)) * tax_rate
            wc_now = wc_pct * revs[t_idx]; cfads_est.append(eb - tax_est - (wc_now - wc_e)); wc_e = wc_now
        capacity_debt = sum((cfads_est[t_idx] / target_dscr) / (1 + debt_rate) ** (t_idx + 1)
                            for t_idx in range(min(debt_tenor, life)))
        debt0 = min(debt0, max(0.0, capacity_debt))
    sched_cfads = cfads_est if sculpted else ebitda_arr
    sched = debt_schedule(debt0, debt_rate, debt_tenor, sched_cfads, sculpted=sculpted, target_dscr=target_dscr,
                          rate_escalation=float(inp.get("debt_rate_escalation", 0.0)))
    rows, book = [], capex_total
    cum_ni = 0.0; cash = 0.0; wc_prev = 0.0; equity0 = (capex_total - grant) - debt0
    for t in range(1, life + 1):
        gen, rev, ebitda = gen_arr[t-1], revs[t-1], ebitda_arr[t-1]
        opex_cash = rev - ebitda
        if dep_method == "declining":
            dep = book * dep_rate if t <= life else 0.0
            if t == life: dep = book  # fully depreciate by end of life
        else:
            dep = capex_total / life
        book = max(0.0, book - dep)
        ds = sched[t-1] if t-1 < len(sched) else {"interest": 0.0, "principal": 0.0, "debt_service": 0.0, "closing_balance": 0.0}
        ebit = ebitda - dep
        ebt = ebit - ds["interest"]
        tax = max(0.0, ebt * tax_rate)
        # tax losses carried forward are ignored in this transparent simplification
        ni = ebt - tax
        wc = wc_pct * rev
        wc_asset = 0.0 if t == life else wc  # working capital recovered at end of life
        wc_change = wc_asset - wc_prev; wc_prev = wc_asset
        cfads = ebitda - tax - wc_change
        equity_cf = cfads - ds["debt_service"]
        if t == life:
            equity_cf += salvage_pct * capex_total
        cum_ni += ni
        cash += ni + dep - wc_change - ds["principal"]
        dscr = cfads / ds["debt_service"] if ds["debt_service"] > 1e-9 else None
        rows.append({"year": t, "generation_mwh": round(gen, 2), "revenue": round(rev, 2), "opex_cash": round(opex_cash, 2),
            "ebitda": round(ebitda, 2), "depreciation": round(dep, 2), "ebit": round(ebit, 2), "interest": round(ds["interest"], 2),
            "tax": round(tax, 2), "net_income": round(ni, 2), "cfads": round(cfads, 2), "debt_service": round(ds["debt_service"], 2),
            "principal": round(ds["principal"], 2), "debt_balance": round(ds["closing_balance"], 2), "dscr": (round(dscr, 4) if dscr is not None else None),
            "working_capital": round(wc_asset, 2), "equity_cashflow": round(equity_cf, 2), "ppe_book": round(book, 2), "cash_balance": round(cash, 2)})
    equity_cfs = [-equity0] + [r["equity_cashflow"] for r in rows]
    proj_cfs = [-(capex_total - grant)] + [r["cfads"] - r["interest"] * 0 for r in rows]  # unlevered approx: CFADS already after tax
    # unlevered project CF: EBITDA - tax(unlevered approx uses same tax) - wc ; recompute simple:
    proj_cfs = [-(capex_total - grant)]
    for r in rows:
        unlev_tax = max(0.0, (r["ebit"]) * tax_rate)
        proj_cfs.append(r["ebitda"] - unlev_tax - (r["working_capital"] - (rows[r["year"]-2]["working_capital"] if r["year"] > 1 else 0.0)))
    if rows: proj_cfs[-1] += salvage_pct * capex_total + rows[-1]["working_capital"]
    pv_in = sum(cf / (1+discount)**t for t, cf in enumerate(proj_cfs) if cf > 0)
    pv_out = -sum(cf / (1+discount)**t for t, cf in enumerate(proj_cfs) if cf < 0)
    # LLCR at financial close and minimum over life
    llcrs = []
    for idx, ds in enumerate(sched):
        pv = sum(rows[j]["cfads"] / (1+debt_rate) ** (j-idx+1) for j in range(idx, min(len(sched), life)))
        llcrs.append(pv / ds["closing_balance"] if ds["closing_balance"] > 1e-9 else None)
    dscrs = [r["dscr"] for r in rows if r["dscr"] is not None]
    avg_nopat = statistics.mean([r["ebit"] * (1-tax_rate) for r in rows]) if rows else 0.0
    indicators = {
        "npv_usd": round(npv(discount, proj_cfs), 2), "equity_npv_usd": round(npv(discount, equity_cfs), 2),
        "irr": irr(proj_cfs), "equity_irr": irr(equity_cfs),
        "mirr": mirr(equity_cfs, debt_rate, discount), "payback_years": payback(proj_cfs),
        "discounted_payback_years": payback(proj_cfs, discount), "benefit_cost_ratio": (pv_in/pv_out if pv_out else None),
        "min_dscr": (min(dscrs) if dscrs else None), "avg_dscr": (statistics.mean(dscrs) if dscrs else None),
        "llcr_at_close": (llcrs[0] if llcrs else None), "min_llcr": (min([x for x in llcrs if x is not None]) if any(x is not None for x in llcrs) else None),
        "roic_avg": (avg_nopat / capex_total if capex_total else None),
        "capex_total_usd": capex_total, "debt_usd": debt0, "equity_usd": equity0, "grant_itc_usd": grant,
        "total_carbon_credits_t": carbon_t_per_year * life,
        "balance_check_last_year": round(rows[-1]["ppe_book"] + rows[-1]["cash_balance"] + rows[-1]["working_capital"] - (rows[-1]["debt_balance"] + equity0 + sum(r["net_income"] for r in rows)), 2) if rows else None,
    }
    return {"inputs": inp, "years": rows, "project_cashflows": [round(x,2) for x in proj_cfs],
            "equity_cashflows": [round(x,2) for x in equity_cfs], "debt_schedule": sched, "indicators": indicators}

