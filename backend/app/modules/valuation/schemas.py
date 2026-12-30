"""Valuation input contracts (Phase-A enforcement split, N5/D16).

Strict Pydantic models for the two formula entry points whose kwargs are
fully enumerable (lcoe, lcos). They validate types/ranges at the boundary;
the legacy ValueError guards in formulas.py remain as defense-in-depth with
their original English messages. valcoe/firm_lcoe keep manual guards in
formulas.py because their optionality is conditional (system-values vs
heuristic paths) — documented here rather than forced into a rigid model.
"""
from __future__ import annotations

from typing import Optional

from ..finance.schemas import StrictModel


class LcoeInputs(StrictModel):
    capex_kw: float
    fixed_om_kw: float = 0.0
    var_om_mwh: float = 0.0
    fuel_mwh: float = 0.0
    cf: float
    life: float = 25
    discount_rate: float = 0.07
    carbon_price_t: float = 0.0
    emission_t_mwh: float = 0.0
    decommissioning_kw: float = 0.0
    degradation: float = 0.0
    capacity_kw: float = 1000.0


class LcosInputs(StrictModel):
    capex_kwh: float
    fom_kwh_yr: float = 2.0
    cycles_per_year: float = 300
    depth_of_discharge: float = 0.9
    round_trip_efficiency: float = 0.88
    charging_price_mwh: float = 40.0
    life: float = 15
    discount_rate: float = 0.07
    var_om_mwh: float = 1.0
    augmentation_kwh_yr: float = 0.0
    degradation_pct_yr: float = 0.0
    replacement_year: Optional[int] = None
    replacement_cost_usd_kwh: float = 0.0
