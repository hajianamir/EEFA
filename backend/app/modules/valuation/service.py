"""Valuation service (Phase-A enforcement split, N5/D16)."""
from __future__ import annotations
from typing import Any

from ..assumptions import tech
from .formulas import SCREENING_LABEL, lcoe


def lcoe_for_technology(key: str, discount_rate: Any=0.07, carbon_price_t: Any=0.0, **over: Any) -> dict[str, Any]:
    d = tech(key)
    d.update(over)
    v = lcoe(capex_kw=d["capex_kw"], fixed_om_kw=d["fixed_om_kw"], var_om_mwh=d["var_om_mwh"], fuel_mwh=d["fuel_mwh"],
             cf=d["cf"], life=d["life"], discount_rate=discount_rate, carbon_price_t=carbon_price_t,
             emission_t_mwh=d["emission_t_mwh"], degradation=d.get("degradation", 0.0),
             decommissioning_kw=d.get("decommissioning_kw", 0.0))
    return {"technology": key, "name": d["name"], "lcoe_usd_mwh": round(v, 3), "inputs": d, "source": d["source"],
            "mode": "screening", "label": SCREENING_LABEL,
            "disclaimer": "Indicative screening LCOE: pre-tax, pre-financing, no inflation or degradation tax shield. Use lcoe_bankable for post-tax levered appraisal.",
            "standards_claim": None}
