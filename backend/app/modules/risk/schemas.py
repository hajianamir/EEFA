"""Risk distribution-spec contract (Phase-A enforcement split, N5/D16).

Shape validation for Monte Carlo distribution specs. Semantic validation
(dist-type rules, lognormal mean>0, copula PSD) stays in formulas.py with
its established error messages; this model catches type/shape errors at the
boundary with pydantic messages.
"""
from __future__ import annotations

from typing import Any, Optional

from ..finance.schemas import StrictModel


class DistributionSpec(StrictModel):
    dist: str = "normal"
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    mode: Optional[float] = None
    sigma: Optional[float] = None
    bounds: Optional[list[float]] = None


def validate_distribution_specs(distributions: dict[str, Any]) -> None:
    """Construct DistributionSpec per parameter (shape/type gate)."""
    if not isinstance(distributions, dict):
        raise ValueError("distributions must be an object mapping parameter -> spec.")
    for param, spec in distributions.items():
        if isinstance(spec, dict):
            DistributionSpec(**{k: v for k, v in spec.items() if k in DistributionSpec.model_fields})
        else:
            raise ValueError(f"Distribution spec for '{param}' must be an object like {{dist, mean, std}}.")
