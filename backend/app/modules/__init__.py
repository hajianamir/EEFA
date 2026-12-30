"""EEFA module registry (Sec 10): adding a technology = registry row; adding a module = new file + entry here."""
from . import assumptions, valuation, finance, savings, carbon, risk, rov, environmental, operations, climate, decision, connectors, reporting

MODULES = {
 "assumptions": {"title": "Assumption Library & Reference Registry", "section": "5.17", "api": ["TECHNOLOGIES", "tech", "ASSUMPTION_VERSION"]},
 "valuation": {"title": "Core Energy Valuation (LCOE/VALCOE/Firm/LCOS)", "section": "5.1", "api": ["lcoe", "lcoe_for_technology", "valcoe", "firm_lcoe", "lcos"]},
 "finance": {"title": "Finance & Investment Appraisal", "section": "5.4/5.5", "api": ["build_cashflow", "npv", "irr", "mirr", "payback", "wacc", "capm", "debt_schedule"]},
 "savings": {"title": "Energy-Carrier Savings", "section": "5.2", "api": ["carrier_savings", "CARRIERS"]},
 "carbon": {"title": "Carbon, ICVCM CCP, MRV & CBDC Settlement", "section": "5.3", "api": ["carbon_credits", "cbdc_settlement", "mrv_next_stage", "CCP_APPROVED_METHODOLOGIES"]},
 "risk": {"title": "Quantitative Risk (Sensitivity/Monte Carlo/VaR)", "section": "5.6", "api": ["sensitivity", "monte_carlo"]},
 "rov": {"title": "Real Options Valuation", "section": "5.7", "api": ["rov_tree"]},
 "environmental": {"title": "Environmental, LCA & Pro-Forma Statements", "section": "5.8/5.9", "api": ["environmental", "proforma"]},
 "operations": {"title": "Dispatch & Forecasting", "section": "5.12/5.13", "api": ["dispatch", "holt_forecast", "predictive_maintenance_cost"]},
 "climate": {"title": "Climate Resilience & Supply Chain", "section": "5.14", "api": ["climate_resilience", "supply_chain_risk", "SSP"]},
 "decision": {"title": "Policy, MCDA & Portfolio", "section": "5.11", "api": ["mcda", "portfolio_optimize"]},
 "connectors": {"title": "Data Connectors & GIS", "section": "5.15/5.16", "api": ["nasa_power_url", "pvgis_url", "gis_geojson"]},
 "reporting": {"title": "Reporting Narrative", "section": "6", "api": ["driver_narrative"]},
}
__all__ = ["MODULES", "assumptions", "valuation", "finance", "savings", "carbon", "risk", "rov", "environmental", "operations", "climate", "decision", "connectors", "reporting"]
