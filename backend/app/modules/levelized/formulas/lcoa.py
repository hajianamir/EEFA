"""LCOA formula (B2.5).

LCOA = [CRF*CAPEX + Annual_OPEX + H2_cost + N2_cost + Electricity_cost (+ NG/CCS/storage-transport)]
       / Annual_NH3_Production [t/yr]
"""
from __future__ import annotations
from typing import Any
from .common import crf

def lcoa_value(capex: float, opex_annual: float, h2_cost_annual: float, n2_cost_annual: float,
               electricity_cost_annual: float, ng_cost_annual: float, ccs_cost_annual: float,
               storage_transport_annual: float, discount_rate: float, lifetime_years: int,
               annual_t_nh3: float) -> tuple[float, dict[str, Any]]:
    c = crf(discount_rate, lifetime_years)
    total = (c * capex + opex_annual + h2_cost_annual + n2_cost_annual + electricity_cost_annual
             + ng_cost_annual + ccs_cost_annual + storage_transport_annual)
    if annual_t_nh3 <= 0: raise ValueError("annual ammonia production must be positive")
    return total / annual_t_nh3, {"crf": c, "annualized_capex_usd": c * capex, "h2_cost_usd_yr": h2_cost_annual,
                                  "n2_cost_usd_yr": n2_cost_annual, "electricity_cost_usd_yr": electricity_cost_annual,
                                  "ng_cost_usd_yr": ng_cost_annual, "ccs_cost_usd_yr": ccs_cost_annual,
                                  "annualized_total_usd": total, "annual_t_nh3": annual_t_nh3}
