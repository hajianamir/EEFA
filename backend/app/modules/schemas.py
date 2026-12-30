"""Module: schemas (Phase A, D10/D11). Strict Pydantic v2 input contracts.

Every calculation entry point validates through these models:
- ``extra="forbid"`` — a misspelled key (e.g. ``capex_usd_per_kw``) is rejected
  loudly instead of silently falling back to a default.
- Unit-aware field names (``_usd_kw``, ``_usd_mwh``, ``_pct`` ...) so dimensions
  are visible at the schema boundary.
- Per-field range validators with clear English messages; cross-field rules are
  enforced in the owning service (finance.build_cashflow) where they need
  technology defaults.

Project-metadata keys that are not cash-flow inputs (saved levelized items,
carrier item lists, display name) are *not* part of FinanceInput; the finance
service explicitly whitelists them as pass-through (see finance.PASSTHROUGH_KEYS)
so reports over stored project inputs keep working without weakening the
contract for calculation inputs.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FinanceInput(StrictModel):
    """Cash-flow inputs for finance.build_cashflow (all optional; technology
    defaults are applied by the service and recorded in the trace)."""

    technology: Optional[str] = None
    capacity_kw: Optional[float] = Field(default=None, gt=0, description="Installed capacity, kW")
    capacity_factor: Optional[float] = Field(default=None, gt=0, le=1, description="Net capacity factor in (0,1]")
    capex_usd_kw: Optional[float] = Field(default=None, ge=0, description="Overnight CAPEX, USD/kW")
    fixed_om_usd_kw_yr: Optional[float] = Field(default=None, ge=0)
    var_om_usd_mwh: Optional[float] = Field(default=None, ge=0)
    fuel_usd_mwh: Optional[float] = Field(default=None, ge=0)
    electricity_price_usd_mwh: Optional[float] = Field(default=None, ge=0, description="Merchant/baseload energy price, USD/MWh")
    revenue_escalation: Optional[float] = Field(default=None, gt=-1)
    cost_escalation: Optional[float] = Field(default=None, gt=-1)
    fuel_escalation: Optional[float] = Field(default=None, gt=-1)
    degradation: Optional[float] = Field(default=None, ge=0, lt=1, description="Annual generation degradation fraction")
    life_years: Optional[int] = Field(default=None, ge=1)
    discount_rate: Optional[float] = Field(default=None, gt=-1, description="Discount rate (project/equity hurdle), > -1")
    tax_rate: Optional[float] = Field(default=None, ge=0, le=1)
    tax_jurisdiction: Optional[str] = None
    tax_loss_carryforward_years: Optional[int] = Field(
        default=None, ge=0,
        description="Years a tax loss may be carried forward; absent/None exported by service as indefinite (documented). 0 = no carryforward.")
    tax_loss_utilization_limit_pct: Optional[float] = Field(default=None, gt=0, le=100)
    depreciation_method: Optional[str] = None  # linear | declining | macrs_5 | macrs_7 (validated in service)
    depreciation_rate: Optional[float] = Field(default=None, ge=0, le=1)
    bonus_depreciation_pct: Optional[float] = Field(default=None, ge=0, le=100)
    itc_pct: Optional[float] = Field(default=None, ge=0, le=100, description="Investment tax credit, % of CAPEX")
    ptc_usd_mwh: Optional[float] = Field(default=None, ge=0)
    ptc_years: Optional[int] = Field(default=None, ge=0)
    carbon_price_usd_t: Optional[float] = Field(default=None, ge=0)
    carbon_credits_t_per_year: Optional[float] = Field(default=None, ge=0)
    carbon_annual_cost_usd: Optional[float] = Field(default=None, ge=0)
    working_capital_pct_revenue: Optional[float] = Field(default=None, ge=0)
    wc_receivables_pct_revenue: Optional[float] = Field(default=None, ge=0)
    wc_payables_pct_revenue: Optional[float] = Field(default=None, ge=0)
    wc_inventory_pct_revenue: Optional[float] = Field(default=None, ge=0)
    debt_fraction: Optional[float] = Field(default=None, ge=0, le=1)
    debt_rate: Optional[float] = Field(default=None, gt=-1)
    debt_tenor_years: Optional[int] = Field(default=None, ge=1)
    debt_sculpted: Optional[bool] = None
    debt_rate_escalation: Optional[float] = Field(default=None, gt=-1)
    target_dscr: Optional[float] = Field(default=None, ge=0)
    debt_tranches: Optional[list[dict[str, Any]]] = None
    salvage_pct_capex: Optional[float] = Field(default=None, ge=0)
    grant_usd: Optional[float] = Field(default=None, ge=0)
    carrier_savings: Optional[dict[str, Any]] = None
    capex_measure_usd: Optional[float] = Field(default=None, ge=0, description="Explicit saving-measure CAPEX override (USD); otherwise summed from carrier_savings lines")
    saving_measure_year: Optional[int] = Field(default=None, ge=0, description="Operating year (1-based) the measure is implemented; 0 = at close")
    saving_measure_life_years: Optional[int] = Field(default=None, ge=1)
    # construction & financing reserves
    construction_years: Optional[int] = Field(default=None, ge=0)
    capex_spend_profile: Optional[list[float]] = None
    commitment_fee_pct: Optional[float] = Field(default=None, ge=0)
    idc_rate: Optional[float] = Field(default=None, gt=-1)
    dsra_months_of_debt_service: Optional[float] = Field(default=None, ge=0)
    mra_usd: Optional[float] = Field(default=None, ge=0, description="Maintenance reserve account funded at close, USD")
    # site & contracts
    insurance_usd_yr: Optional[float] = Field(default=None, ge=0)
    insurance_escalation: Optional[float] = Field(default=None, gt=-1)
    land_cost_usd: Optional[float] = Field(default=None, ge=0)
    land_lease_usd_yr: Optional[float] = Field(default=None, ge=0)
    land_lease_escalation: Optional[float] = Field(default=None, gt=-1)
    contract_om_usd_yr: Optional[float] = Field(default=None, ge=0)
    contract_om_escalation: Optional[float] = Field(default=None, gt=-1)
    # revenue structure
    ppa_share_pct: Optional[float] = Field(default=None, ge=0, le=100)
    ppa_price_usd_mwh: Optional[float] = Field(default=None, ge=0)
    ppa_years: Optional[int] = Field(default=None, ge=0)
    ppa_price_curve_usd_mwh: Optional[list[float]] = None
    merchant_price_curve_usd_mwh: Optional[list[float]] = None
    capture_price_factor: Optional[float] = Field(default=None, ge=0, description="Capture-price / baseload-price ratio for merchant energy")
    capacity_revenue_usd_kw_yr: Optional[float] = Field(default=None, ge=0)
    capacity_credit: Optional[float] = Field(default=None, ge=0, le=1)
    ancillary_revenue_usd_mwh: Optional[float] = Field(default=None, ge=0)
    curtailment_pct: Optional[float] = Field(default=None, ge=0, le=100)
    availability_pct: Optional[float] = Field(default=None, gt=0, le=100)
    forced_outage_pct: Optional[float] = Field(default=None, ge=0, le=100)
    # timeline / currency / tax extras
    mid_year_convention: Optional[bool] = None
    periods_per_year: Optional[int] = Field(default=None, description="1 annual (default), 4 quarterly, 12 monthly")
    operation_start_date: Optional[str] = Field(default=None, description="ISO date of first operating period (for XIRR)")
    currency: Optional[str] = None
    fx_usd_per_unit: Optional[float] = Field(default=None, gt=0)
    vat_pct_capex: Optional[float] = Field(default=None, ge=0)
    vat_recoverable: Optional[bool] = None
    withholding_tax_on_interest_pct: Optional[float] = Field(default=None, ge=0, le=100)
    covenant_dscr_lockup: Optional[float] = Field(default=None, ge=0)
    covenant_dscr_default: Optional[float] = Field(default=None, ge=0)
    equity_cure_enabled: Optional[bool] = None
    equity_cure_max_usd_yr: Optional[float] = Field(default=None, ge=0)
    asset_sale_year: Optional[int] = Field(default=None, ge=1)
    asset_sale_price_usd: Optional[float] = Field(default=None, ge=0)
    decommissioning_usd: Optional[float] = Field(default=None, ge=0, description="Terminal decommissioning outflow at end of life, USD (nominal at that date)")
    decommissioning_kw: Optional[float] = Field(default=None, ge=0, description="Legacy: decommissioning USD/kW, converted to decommissioning_usd")
    other_revenue_items: Optional[list[dict[str, Any]]] = None
    other_cost_items: Optional[list[dict[str, Any]]] = None
    green_finance_fee_usd_yr: Optional[float] = Field(default=None, ge=0)


# Pass-through project metadata tolerated by build_cashflow when it is called
# with a full stored project-inputs dict (reports). These keys are ignored by
# the calculation and recorded in the trace — never silently treated as inputs.
PASSTHROUGH_KEYS = {"name", "levelized_items", "carrier_savings_items"}
