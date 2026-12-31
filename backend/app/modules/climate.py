"""Module: climate. Climate Resilience & Supply Chain (Sec 5.14): IPCC SSP/RCP, adaptation CBA.
Public API is importable from app.modules.climate; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any

SSP = {
 "SSP1-1.9": dict(warming_2100=1.4, flood_mult=0.9, storm_mult=0.95, heat_mult=0.9, gen_loss_pct=1.0, opex_uplift_pct=1.0),
 "SSP1-2.6": dict(warming_2100=1.8, flood_mult=1.0, storm_mult=1.0, heat_mult=1.05, gen_loss_pct=2.0, opex_uplift_pct=2.0),
 "SSP2-4.5": dict(warming_2100=2.7, flood_mult=1.2, storm_mult=1.1, heat_mult=1.3, gen_loss_pct=4.0, opex_uplift_pct=5.0),
 "SSP3-7.0": dict(warming_2100=3.6, flood_mult=1.4, storm_mult=1.25, heat_mult=1.6, gen_loss_pct=7.0, opex_uplift_pct=9.0),
 "SSP5-8.5": dict(warming_2100=4.4, flood_mult=1.7, storm_mult=1.4, heat_mult=2.0, gen_loss_pct=10.0, opex_uplift_pct=14.0),
}
def climate_resilience(scenario: Any, annual_generation_mwh: Any, annual_opex: Any, discount_rate: Any=0.07, years: Any=25, adaptation_cost: Any=0.0, adaptation_loss_reduction_pct: Any=50.0) -> dict[str, Any]:
    if scenario not in SSP: raise KeyError(f"Unknown SSP scenario {scenario}")
    s = dict(SSP[scenario]); loss_mwh = annual_generation_mwh * s["gen_loss_pct"]/100.0
    adapted_loss = loss_mwh * (1 - adaptation_loss_reduction_pct/100.0) if adaptation_cost > 0 else loss_mwh
    def pv(flow: Any) -> Any: return sum(flow/(1+discount_rate)**t for t in range(1, years+1))
    annual_loss_value = loss_mwh * 70.0 + annual_opex * s["opex_uplift_pct"]/100.0
    adapted_value = adapted_loss * 70.0 + annual_opex * s["opex_uplift_pct"]/100.0 * 0.5
    return {"scenario": scenario, **s, "annual_generation_loss_mwh": loss_mwh, "adapted_generation_loss_mwh": adapted_loss,
            "pv_climate_loss_usd": pv(annual_loss_value), "pv_adapted_loss_usd": pv(adapted_value),
            "adaptation_cost_usd": adaptation_cost, "adaptation_benefit_pv_usd": pv(annual_loss_value)-pv(adapted_value)-adaptation_cost,
            "local_content_pct": None}


def supply_chain_risk(component_price_escalation_pct: Any, delay_months: Any, monthly_revenue_loss: Any, liquidated_damages_monthly: Any=0.0) -> Any:
    return {"price_escalation_pct": component_price_escalation_pct, "delay_months": delay_months,
            "revenue_at_risk_usd": delay_months * monthly_revenue_loss,
            "ld_protection_usd": delay_months * liquidated_damages_monthly,
            "net_exposure_usd": max(0.0, delay_months * (monthly_revenue_loss - liquidated_damages_monthly))}

