"""LCOH-heat formulas (B2.1).

1) IEA SHC Task 54 discounted form (Info Sheet A01, eq. 1):
   LCOH = [I0 - S0 + sum_t (C_t(1-TR) - DEP_t*TR)/(1+r)^t - RV/(1+r)^T] / [sum_t E_t/(1+r)^t]
   Residential simplification (TR=DEP=0): LCOH = [I0 + sum C_t] / [sum E_t] at r=0.
2) CRF simplified form (VDI 2067-style annuity):
   LCOH = [CRF*CAPEX + OPEX + FuelCost + HeatSourceCost] / Q_annual
"""
from __future__ import annotations
from typing import Any
from .common import crf

def task54_lcoh(initial_investment: float, subsidy: float, annual_om: float, tax_rate: float,
                depreciation_annual: float, residual_value: float, annual_heat_kwh: float,
                heat_degradation: float, discount_rate: float, years: int) -> tuple[float, dict[str, Any]]:
    numerator = float(initial_investment) - float(subsidy)
    denominator = 0.0
    for t in range(1, years + 1):
        numerator += (annual_om * (1 - tax_rate) - depreciation_annual * tax_rate) / (1 + discount_rate) ** t
        denominator += annual_heat_kwh * (1 - heat_degradation) ** (t - 1) / (1 + discount_rate) ** t
    numerator -= residual_value / (1 + discount_rate) ** years
    if denominator <= 0: raise ValueError("discounted heat output must be positive")
    return numerator / denominator, {"numerator_pv": numerator, "denominator_pv_kwh": denominator,
                                     "initial_investment_net_subsidy": float(initial_investment) - float(subsidy)}

def crf_lcoh_heat(capex: float, tes_capex: float, opex_annual: float, fuel_cost_annual: float,
                  heat_source_cost_annual: float, discount_rate: float, lifetime_years: int,
                  annual_heat_kwh_th: float) -> tuple[float, dict[str, Any]]:
    c = crf(discount_rate, lifetime_years)
    annualized = c * (capex + tes_capex) + opex_annual + fuel_cost_annual + heat_source_cost_annual
    if annual_heat_kwh_th <= 0: raise ValueError("annual heat output must be positive")
    return annualized / annual_heat_kwh_th, {"crf": c, "annualized_capex_usd": c * (capex + tes_capex),
                                              "annualized_total_usd": annualized, "annual_heat_kwh_th": annual_heat_kwh_th}
