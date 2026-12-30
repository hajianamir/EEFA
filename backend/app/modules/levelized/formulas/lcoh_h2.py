"""LCOH-hydrogen formulas (B2.2, IEA methodology).

LCOH = [sum_i (I_i+M_i+O_i-R_i)/(1+r)^i] / [sum_i E_i/(1+r)^i]   (discounted form)
CRF form: [CRF*CAPEX + OPEX + Electricity + Feedstock/Water + StackAnnualized - ByproductRevenue] / annual_kg
Stack replacement: recurring CAPEX (fraction of plant CAPEX) every `interval` years,
annualized as CRF * PV(replacements).
"""
from __future__ import annotations
from typing import Any
from .common import crf

def stack_replacement_annual(capex: float, stack_pct_of_capex: float, interval_years: int,
                             lifetime_years: int, discount_rate: float) -> tuple[float, dict[str, Any]]:
    if stack_pct_of_capex <= 0 or interval_years <= 0:
        return 0.0, {"replacement_years": [], "pv_replacements": 0.0}
    years, t = [], int(interval_years)
    while t < lifetime_years:
        years.append(t); t += int(interval_years)
    pv = sum(stack_pct_of_capex * capex / (1 + discount_rate) ** y for y in years)
    annual = crf(discount_rate, lifetime_years) * pv
    return annual, {"replacement_years": years, "replacement_cost_each_usd": stack_pct_of_capex * capex,
                    "pv_replacements_usd": pv, "annualized_usd_yr": annual}

def crf_lcoh_h2(capex: float, stack_annual: float, opex_annual: float, electricity_cost_annual: float,
                feedstock_cost_annual: float, water_cost_annual: float, byproduct_revenue_annual: float,
                compression_storage_annual: float, discount_rate: float, lifetime_years: int,
                annual_kg: float) -> tuple[float, dict[str, Any]]:
    c = crf(discount_rate, lifetime_years)
    annualized = (c * capex + stack_annual + opex_annual + electricity_cost_annual
                  + feedstock_cost_annual + water_cost_annual + compression_storage_annual - byproduct_revenue_annual)
    if annual_kg <= 0: raise ValueError("annual hydrogen output must be positive")
    return annualized / annual_kg, {"crf": c, "annualized_capex_usd": c * capex, "stack_annual_usd": stack_annual,
                                    "annualized_total_usd": annualized, "annual_kg_h2": annual_kg}
