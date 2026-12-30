"""Module: environmental. Environmental & Sustainability + Pro-Forma Statements (Sec 5.8/5.9).
Public API is importable from app.modules.environmental; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any
from .assumptions import tech, annual_generation_mwh
from .valuation import lcoe

def environmental(*, technology: Any, capacity_kw: Any, life_years: Any=None, discount_rate: Any=0.07, carbon_price_t: Any=50.0,
                  social_cost_t: Any=50.0, water_price_m3: Any=0.5, lcoe_value: Any=None, embodied_mwh_per_kw: Any=1.2) -> dict[str, Any]:
    d = tech(technology); life = life_years or d["life"]
    gen1 = annual_generation_mwh(capacity_kw, d["cf"]); lifetime_gen = gen1 * life
    tco2 = lifetime_gen * d["gwp_kg_mwh"] / 1000.0
    water = lifetime_gen * d["water_m3_mwh"]
    if lcoe_value is None:
        lcoe_value = lcoe(capex_kw=d["capex_kw"], fixed_om_kw=d["fixed_om_kw"], var_om_mwh=d["var_om_mwh"], fuel_mwh=d["fuel_mwh"], cf=d["cf"], life=life, discount_rate=discount_rate)
    external_mwh = d["gwp_kg_mwh"]/1000.0 * social_cost_t + d["water_m3_mwh"] * water_price_m3
    epbt = (embodied_mwh_per_kw * capacity_kw) / gen1 if gen1 else None
    return {"lifetime_generation_mwh": lifetime_gen, "lifetime_gwp_tco2e": tco2, "lifetime_water_m3": water,
            "epbt_years": epbt, "external_cost_usd_mwh": external_mwh, "social_lcoe_usd_mwh": lcoe_value + external_mwh,
            "lcoe_usd_mwh": lcoe_value, "gwp_kg_mwh": d["gwp_kg_mwh"], "water_m3_mwh": d["water_m3_mwh"]}

def proforma(cashflow_result: Any) -> dict[str, Any]:
    """Pro-forma statements. Phase A: prefers the real 3-statement output of
    finance.build_cashflow (income statement, cash-flow statement, balance
    sheet with per-period balance check); falls back to a derived view for
    legacy result dicts without statements."""
    if cashflow_result.get("income_statement") and cashflow_result.get("balance_sheet"):
        bal = cashflow_result["indicators"].get("balance_check_max_abs_usd", cashflow_result["indicators"].get("balance_check_last_year"))
        return {"income_statement": cashflow_result["income_statement"],
                "cash_flow_statement": cashflow_result.get("cash_flow_statement", []),
                "balance_sheet": cashflow_result["balance_sheet"],
                "balance_check_usd": bal,
                "balance_check_max_abs_usd": bal,
                "source": "finance.build_cashflow statements (Phase-A 3-statement model)"}
    is_rows = [{"year": r["year"], "revenue": r["revenue"], "opex_cash": r["opex_cash"], "depreciation": r["depreciation"],
                "ebit": r["ebit"], "interest": r["interest"], "ebt": round(r["ebit"]-r["interest"],2), "tax": r["tax"], "net_income": r["net_income"]} for r in cashflow_result["years"]]
    cf_rows = [{"year": r["year"], "net_income": r["net_income"], "add_depreciation": r["depreciation"],
                "wc_change": round(-(r["working_capital"] - (cashflow_result["years"][r["year"]-2]["working_capital"] if r["year"]>1 else 0.0)),2),
                "principal_repaid": -r["principal"], "operating_and_financing_cashflow": round(r["net_income"]+r["depreciation"]-(r["working_capital"]-(cashflow_result["years"][r["year"]-2]["working_capital"] if r["year"]>1 else 0.0))-r["principal"],2)} for r in cashflow_result["years"]]
    bs_rows = [{"year": r["year"], "ppe_book": r["ppe_book"], "cash": r["cash_balance"], "working_capital_asset": r["working_capital"],
                "total_assets": round(r["ppe_book"]+r["cash_balance"]+r["working_capital"],2), "debt": r["debt_balance"]} for r in cashflow_result["years"]]
    return {"income_statement": is_rows, "cash_flow_statement": cf_rows, "balance_sheet": bs_rows,
            "balance_check_usd": cashflow_result["indicators"].get("balance_check_last_year"),
            "source": "derived view (legacy result without finance statements)"}
