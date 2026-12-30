"""Split engine.py into backend/app/modules/* packages (one-time refactor tool)."""
from pathlib import Path
src = Path("backend/app/engine.py").read_text().splitlines(keepends=True)
def sl(a, b): return "".join(src[a-1:b])  # 1-indexed inclusive
# segment boundaries from grep of section markers / def lines
segs = {
 "assumptions": (sl(15,34), "Assumption library & reference registry (Sec 5.17). Sources: IRENA RPGC 2024; OECD-NEA/EPRI 2025."),
 "valuation_a": (sl(36,47), ""),  # crf, tech helper signature start... tech() is in assumptions seg below
}
# Build manually:
assumptions = sl(17,44)  # TECHNOLOGIES..annual_generation? check: 41 tech() def, 45 annual_gen
# line 44 blank, 45 annual_generation -> assumptions should end at 44; valuation gets crf (36) separately
assumptions = sl(18,34) + "\n" + sl(41,44)
valuation = sl(36,39) + "\n" + sl(45,110)
finance = sl(112,288)
savings = sl(290,299)
carbon = sl(301,348)
risk = sl(350,396)
rov = sl(398,422)
environmental = sl(424,448)
operations = sl(450,504)
climate = sl(505,523) + "\n" + sl(552,557)
decision = sl(524,551)
connectors = sl(559,573)
reporting = sl(574,len(src))

HDR = '"""Module: {name}. {doc}\nPublic API is importable from app.modules.{name}; cross-module calls use public functions only.\n"""\nfrom __future__ import annotations\n'
files = {
 "assumptions.py": (HDR.format(name="assumptions", doc="Assumption Library & Reference Registry (Sec 5.17) — IRENA 2024 / OECD-NEA-EPRI 2025 defaults with citations.") + "import math, random, statistics\nfrom typing import Any\n\n" + assumptions),
 "valuation.py": (HDR.format(name="valuation", doc="Core Energy Valuation (Sec 5.1): LCOE, VALCOE, Firm LCOE, LCOS.") + "import math\nfrom typing import Any\nfrom .assumptions import tech, TECHNOLOGIES\n\n" + valuation),
 "finance.py": (HDR.format(name="finance", doc="Finance & Investment Appraisal + KPIs + Pro-forma inputs (Sec 5.4/5.5).") + "import math, statistics\nfrom typing import Any\nfrom .assumptions import tech\n\n" + finance),
 "savings.py": (HDR.format(name="savings", doc="Energy-Carrier Savings (Sec 5.2): water/electricity/gas/heat/cooling.") + "from typing import Any\n\n" + savings),
 "carbon.py": (HDR.format(name="carbon", doc="Carbon Module + ICVCM CCP + MRV + CBDC Settlement (Sec 5.3).") + "import hashlib\nfrom typing import Any\n\n" + carbon),
 "risk.py": (HDR.format(name="risk", doc="Quantitative Risk (Sec 5.6): sensitivity, Monte Carlo, VaR/CVaR.") + "import math, random, statistics\nfrom typing import Any\nfrom .finance import build_cashflow\n\n" + risk),
 "rov.py": (HDR.format(name="rov", doc="Real Options Valuation (Sec 5.7): decision trees, ENPV.") + "from typing import Any\nfrom .finance import npv\n\n" + rov),
 "environmental.py": (HDR.format(name="environmental", doc="Environmental & Sustainability + Pro-Forma Statements (Sec 5.8/5.9).") + "from typing import Any\nfrom .assumptions import tech, annual_generation_mwh\nfrom .valuation import lcoe\n\n" + environmental),
 "operations.py": (HDR.format(name="operations", doc="Time Series & Operations (Sec 5.12) + Forecasting/ML (Sec 5.13).") + "import math, random, statistics\nfrom typing import Any\n\n" + operations),
 "climate.py": (HDR.format(name="climate", doc="Climate Resilience & Supply Chain (Sec 5.14): IPCC SSP/RCP, adaptation CBA.") + "from typing import Any\n\n" + climate),
 "decision.py": (HDR.format(name="decision", doc="Policy, Market & Decision-Making (Sec 5.11): MCDA, portfolio optimisation.") + "from typing import Any\n\n" + decision),
 "connectors.py": (HDR.format(name="connectors", doc="Real Data Connectors (Sec 5.15) + GIS Mapping (Sec 5.16).") + "from typing import Any\n\n" + connectors),
 "reporting.py": (HDR.format(name="reporting", doc="Reporting narrative/driver analysis (Sec 6).") + "from typing import Any\n\n" + reporting),
}
out = Path("backend/app/modules")
for fn, content in files.items():
    (out / fn).write_text(content); print("wrote", fn, len(content.splitlines()), "lines")
# registry module
(out / "__init__.py").write_text('''"""EEFA module registry (Sec 10): adding a technology = registry row; adding a module = new file + entry here."""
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
''')
# facade engine.py
Path("backend/app/engine.py").write_text('''"""EEFA engine facade.

Implementation now lives in app.modules.* (one package per Section-5 module).
This facade re-exports the public API for backward compatibility.
"""
from .modules.assumptions import *  # noqa: F401,F403
from .modules.assumptions import TECHNOLOGIES, ASSUMPTION_VERSION, tech, annual_generation_mwh
from .modules.valuation import crf, lcoe, lcoe_for_technology, capacity_value_mwh, valcoe, firm_lcoe, lcos
from .modules.finance import npv, irr, mirr, payback, wacc, capm, debt_schedule, build_cashflow
from .modules.savings import CARRIERS, carrier_savings
from .modules.carbon import CCP_APPROVED_METHODOLOGIES, carbon_credits, cbdc_settlement, MRV_STAGES, mrv_next_stage
from .modules.risk import sensitivity, monte_carlo
from .modules.rov import rov_tree
from .modules.environmental import environmental, proforma
from .modules.operations import dispatch, holt_forecast, predictive_maintenance_cost
from .modules.climate import SSP, climate_resilience, supply_chain_risk
from .modules.decision import mcda, portfolio_optimize
from .modules.connectors import nasa_power_url, pvgis_url, gis_geojson
from .modules.reporting import driver_narrative
''')
print("facade written")
