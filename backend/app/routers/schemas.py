"""HTTP request contracts (Phase-B enforcement split, D20/D21).

ProjectIn/CalcIn are the legacy generic wrappers (kept for secondary
endpoints). Core calculation endpoints use the strict per-endpoint models
below (extra="forbid" via StrictModel; typo keys are rejected at the
boundary instead of silently ignored).
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from ..modules.carbon.schemas import CarbonCreditsInput
from ..modules.finance.schemas import FinanceInput, StrictModel
from ..modules.valuation.schemas import LcosInputs


class ProjectIn(BaseModel):
    name: str = Field(..., min_length=1)
    inputs: dict[str, Any] = {}


class CalcIn(BaseModel):
    payload: dict[str, Any] = {}


class CashflowPayload(FinanceInput):
    """Cash-flow inputs: FinanceInput (strict) + documented passthrough metadata."""
    name: Optional[str] = None
    levelized_items: Optional[list[Any]] = None
    carrier_savings_items: Optional[list[Any]] = None


class CashflowIn(StrictModel):
    payload: CashflowPayload


class LcoePayload(StrictModel):
    """LCOE screening request. technology is REQUIRED (no silent default, F5);
    remaining fields are technology-row overrides mirrored from the frontend
    techMeta parameter fields (unknown keys are rejected, D20)."""
    technology: str = Field(..., min_length=1)
    discount_rate: Optional[float] = None
    carbon_price_t: Optional[float] = None
    capex_kw: Optional[float] = None
    cf: Optional[float] = None
    fixed_om_kw: Optional[float] = None
    var_om_mwh: Optional[float] = None
    fuel_mwh: Optional[float] = None
    fuel_usd_mwh: Optional[float] = None
    life: Optional[float] = None
    emission_t_mwh: Optional[float] = None
    degradation: Optional[float] = None
    decommissioning_kw: Optional[float] = None
    efficiency: Optional[float] = None
    cycles_per_year: Optional[float] = None
    depth_of_discharge: Optional[float] = None
    round_trip_efficiency: Optional[float] = None


class LcoeIn(StrictModel):
    payload: LcoePayload


class ValcoePayload(StrictModel):
    technology: str = Field(..., min_length=1)
    discount_rate: Optional[float] = None
    energy_value_x: Optional[float] = None
    energy_value_system: Optional[float] = None
    capacity_credit_x: Optional[float] = None
    capacity_credit_system: Optional[float] = None
    capacity_price_kw_yr: Optional[float] = None
    capacity_factor: Optional[float] = None
    flexibility_x: Optional[float] = None
    flexibility_system: Optional[float] = None
    flexibility_value_x_usd_mwh: Optional[float] = None
    flexibility_value_system_usd_mwh: Optional[float] = None
    renewable_share: Optional[float] = None
    peaking_capex_kw: Optional[float] = None
    peaking_life: Optional[float] = None


class ValcoeIn(StrictModel):
    payload: ValcoePayload


class FirmPayload(StrictModel):
    technology: str = Field(..., min_length=1)
    storage_capex_kw: Optional[float] = None
    storage_life: Optional[float] = None
    overbuild_factor: Optional[float] = None
    complementarity_discount: Optional[float] = None
    discount_rate: Optional[float] = None
    cf: Optional[float] = None
    capacity_factor: Optional[float] = None
    firm_energy_mwh_yr: Optional[float] = None
    base_generation_mwh_yr: Optional[float] = None
    residual_deficit_mwh_yr: Optional[float] = None
    storage_capex_kwh: Optional[float] = None
    storage_duration_h: Optional[float] = None
    storage_cycles_per_year: Optional[float] = None
    round_trip_efficiency: Optional[float] = None
    charging_price_mwh: Optional[float] = None


class FirmIn(StrictModel):
    payload: FirmPayload


class LcosIn(StrictModel):
    payload: LcosInputs


class CarbonIn(StrictModel):
    payload: CarbonCreditsInput


class CbdcPayload(StrictModel):
    credits_t: float
    price_usd_t: float
    buyer_cbdc_balance: float
    seller: str = "project"
    buyer: str = "buyer"
    fee_pct: float = 0.001
    advance_to: str = "settled"


class CbdcIn(StrictModel):
    payload: CbdcPayload


class MonteCarloPayload(StrictModel):
    inputs: dict[str, Any] = Field(..., description="Base cash-flow inputs (validated by the finance service per draw)")
    distributions: dict[str, Any] = Field(default_factory=dict)
    n: int = 1000
    seed: int = 42
    correlations: Optional[Any] = Field(default=None, description="Copula correlations: {'a|b': rho} | nested dict | matrix (F3: forwarded)")


class MonteCarloIn(StrictModel):
    payload: MonteCarloPayload


class SensitivityPayload(StrictModel):
    inputs: dict[str, Any]
    params: dict[str, Any] = Field(default_factory=dict)
    metric: str = "npv_usd"


class SensitivityIn(StrictModel):
    payload: SensitivityPayload
