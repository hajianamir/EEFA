"""Finance & Investment Appraisal package (Phase-A enforcement split, N5/D16).

formulas: discounting/IRR/debt/depreciation/loss-ledger pure functions.
service: build_cashflow (3-statement project model). schemas: FinanceInput.
Public names re-exported here preserve the pre-split `app.modules.finance`
import surface used by engine.py, risk, rov and the API.
"""
from .formulas import (MACRS_TABLES, DEPRECIATION_METHODS, capm, debt_schedule, irr, irr_all,
                       mirr, npv, payback, wacc, xirr)
from .schemas import PASSTHROUGH_KEYS, FinanceInput
from .service import build_cashflow

__all__ = ["MACRS_TABLES", "DEPRECIATION_METHODS", "capm", "debt_schedule", "irr", "irr_all",
           "mirr", "npv", "payback", "wacc", "xirr", "PASSTHROUGH_KEYS", "FinanceInput", "build_cashflow"]
