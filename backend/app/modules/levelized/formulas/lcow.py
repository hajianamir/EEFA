"""LCOW formulas (B2.4). Denominator is PRODUCT water (m3/yr), never feedwater.

CRF form:  LCOW = [CRF*CAPEX + Annual_OPEX] / V_product
NPC form:  LCOW = (C_NPC * CRF) / V_served,  C_NPC = CAPEX + PV(OPEX + Replacements)
(NREL/WaterTAP3 convention: LCOW = ((CAPEX x CRF) + OPEX) / annual yield.)
"""
from __future__ import annotations
from typing import Any
from .common import crf, annuity_pv

def lcow_crf(capex: float, opex_annual: float, discount_rate: float, lifetime_years: int,
             product_m3_yr: float) -> tuple[float, dict[str, Any]]:
    c = crf(discount_rate, lifetime_years)
    if product_m3_yr <= 0: raise ValueError("annual product water must be positive")
    return (c * capex + opex_annual) / product_m3_yr, {"crf": c, "annualized_capex_usd": c * capex,
                                                       "annual_cost_usd": c * capex + opex_annual,
                                                       "product_m3_yr": product_m3_yr}

def lcow_npc(capex: float, opex_annual: float, replacement_annualized_note: float, opex_escalation: float,
             discount_rate: float, lifetime_years: int, product_m3_yr: float) -> tuple[float, dict[str, Any]]:
    """NPC form with level OPEX escalated annually; replacements enter as annualized PV add-on via replacement_annualized_note (USD/yr level)."""
    pv_opex = sum(opex_annual * (1 + opex_escalation) ** (t - 1) / (1 + discount_rate) ** t for t in range(1, lifetime_years + 1))
    pv_repl = replacement_annualized_note * annuity_pv(discount_rate, lifetime_years)
    npc = capex + pv_opex + pv_repl
    c = crf(discount_rate, lifetime_years)
    if product_m3_yr <= 0: raise ValueError("annual product water must be positive")
    return npc * c / product_m3_yr, {"crf": c, "C_NPC_usd": npc, "pv_opex_usd": pv_opex, "pv_replacements_usd": pv_repl,
                                     "annualized_npc_usd": npc * c, "product_m3_yr": product_m3_yr}
