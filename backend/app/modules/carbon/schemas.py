"""Carbon input contract (Phase-A enforcement split, N5/D16).

Type/range validation for carbon_credits at the service boundary. Registry
semantics (CCP approval, direct-measurement requirement, buffer/uncertainty
resolution) remain in service.py — those produce structured errors/warnings,
not exceptions, by design.
"""
from __future__ import annotations

from typing import Optional

from pydantic import Field

from ..finance.schemas import StrictModel


class CarbonCreditsInput(StrictModel):
    generation_mwh: float
    baseline_ef_t_mwh: float
    project_ef_t_mwh: float = 0.0
    leakage_t: float = 0.0
    additionality: bool = True
    uncertainty_pct: float = 0.0
    buffer_pct: Optional[float] = Field(default=None, ge=0.0, le=1.0,
                                        description="Buffer as a FRACTION in [0,1] (0.05 = 5%); registry stores percent")
    methodology: str = "VMR0017"
    removal_type: str = "reduction"
    direct_measurement: Optional[bool] = None
    removal_t: float = 0.0
