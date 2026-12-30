"""LCOF formulas (B2.3). Denominator is energy output (MWh_LHV), not mass.

LCOF = [CRF*CAPEX + OPEX + FeedstockCost] / (AnnualProduction * LHV_p)
Multi-product allocation: joint annual cost split by a selectable basis
(energy / mass / economic-value). Allocated shares must sum to the joint total.
"""
from __future__ import annotations
from typing import Any
from .common import crf

def allocate_joint_costs(joint_annual_usd: float, shares: dict[str, float]) -> dict[str, float]:
    """shares: product -> fraction (must sum to 1 within tolerance). Returns allocated USD/yr per product."""
    total = sum(shares.values())
    if total <= 0: raise ValueError("allocation shares must sum to a positive total")
    if abs(total - 1.0) > 0.001:
        raise ValueError(f"allocation shares must sum to 1.0 (got {total:.4f}); got {shares}")
    return {k: joint_annual_usd * float(v) for k, v in shares.items()}

def lcof_value(capex: float, opex_annual: float, feedstock_annual: float, discount_rate: float,
               lifetime_years: int, annual_mass_kg: float, lhv_mj_per_kg: float, product_share: float = 1.0,
               joint_annual_usd: float | None = None) -> tuple[float, dict[str, Any]]:
    """Returns (USD/MWh_LHV, trace). If joint_annual_usd given, CAPEX+OPEX part is joint and allocated by product_share."""
    c = crf(discount_rate, lifetime_years)
    if joint_annual_usd is None:
        joint = c * capex + opex_annual
        allocated_joint = joint * product_share
        feedstock = feedstock_annual * product_share
    else:
        allocated_joint = joint_annual_usd * product_share
        feedstock = feedstock_annual * product_share
        joint = joint_annual_usd
    annual_cost = allocated_joint + feedstock
    annual_mwh_lhv = annual_mass_kg * lhv_mj_per_kg / 3600.0
    if annual_mwh_lhv <= 0: raise ValueError("annual fuel energy output must be positive")
    return annual_cost / annual_mwh_lhv, {"crf": c, "joint_annual_usd": joint, "product_share": product_share,
                                          "allocated_joint_usd": allocated_joint, "feedstock_usd": feedstock,
                                          "annual_cost_usd": annual_cost, "annual_mwh_lhv": annual_mwh_lhv,
                                          "annual_kg": annual_mass_kg, "lhv_mj_per_kg": lhv_mj_per_kg}
