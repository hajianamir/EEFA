"""EEFA engine facade.

Implementation now lives in app.modules.* (one package per Section-5 module).
This facade re-exports the public API for backward compatibility.
"""
__all__ = [
    "TECHNOLOGIES",
    "ASSUMPTION_VERSION",
    "CITATIONS",
    "tech",
    "annual_generation_mwh",
    "crf",
    "lcoe",
    "lcoe_screening",
    "lcoe_for_technology",
    "lcoe_bankable",
    "capacity_value_mwh",
    "valcoe",
    "firm_lcoe",
    "lcos",
    "npv",
    "irr",
    "irr_all",
    "xirr",
    "mirr",
    "payback",
    "wacc",
    "capm",
    "debt_schedule",
    "build_cashflow",
    "CARRIERS",
    "carrier_savings",
    "aggregate_savings",
    "CARRIER_REGISTRY",
    "get_carrier",
    "list_carriers",
    "tiered_cost",
    "pv_of_savings",
    "CCP_APPROVED_METHODOLOGIES",
    "carbon_credits",
    "cbdc_settlement",
    "CBDC_STATES",
    "methodology_registry",
    "MRV_STAGES",
    "mrv_next_stage",
    "sensitivity",
    "two_way_sensitivity",
    "driver_analysis",
    "monte_carlo",
    "rov_tree",
    "environmental",
    "proforma",
    "dispatch",
    "holt_forecast",
    "predictive_maintenance_cost",
    "SSP",
    "climate_resilience",
    "supply_chain_risk",
    "mcda",
    "portfolio_optimize",
    "nasa_power_url",
    "pvgis_url",
    "gis_geojson",
    "driver_narrative",
    "LEVELIZED_METRICS",
    "get_levelized_metric",
    "list_levelized_metrics",
]

from .modules.assumptions import TECHNOLOGIES, ASSUMPTION_VERSION, CITATIONS, tech, annual_generation_mwh
from .modules.valuation import crf, lcoe, lcoe_screening, lcoe_for_technology, lcoe_bankable, capacity_value_mwh, valcoe, firm_lcoe, lcos
from .modules.finance import npv, irr, irr_all, xirr, mirr, payback, wacc, capm, debt_schedule, build_cashflow
from .modules.savings import CARRIERS, carrier_savings, aggregate_savings
from .modules.carriers import CARRIER_REGISTRY, get_carrier, list_carriers
from .modules.carriers.base import tiered_cost, pv_of_savings
from .modules.carbon import CCP_APPROVED_METHODOLOGIES, carbon_credits, cbdc_settlement, CBDC_STATES, methodology_registry, MRV_STAGES, mrv_next_stage
from .modules.risk import sensitivity, two_way_sensitivity, driver_analysis, monte_carlo
from .modules.rov import rov_tree
from .modules.environmental import environmental, proforma
from .modules.operations import dispatch, holt_forecast, predictive_maintenance_cost
from .modules.climate import SSP, climate_resilience, supply_chain_risk
from .modules.decision import mcda, portfolio_optimize
from .modules.connectors import nasa_power_url, pvgis_url, gis_geojson
from .modules.reporting import driver_narrative
from .modules.levelized import METRICS as LEVELIZED_METRICS, get_metric as get_levelized_metric, list_metrics as list_levelized_metrics
