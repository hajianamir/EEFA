"""Specialized levelized-cost metrics registry (Addendum B): six first-class
metrics — lcoh_heat, lcoh_h2, lcof, lcow, lcoa, lcoex."""
from typing import Any
from .base import LevelizedMetricBase, F
from .lcoh_heat import LCOHHeat
from .lcoh_h2 import LCOHHydrogen
from .lcof import LCOF
from .lcow import LCOW
from .lcoa import LCOA
from .lcoex import LCOEx

METRICS = {m.metric_id: m for m in [LCOHHeat(), LCOHHydrogen(), LCOF(), LCOW(), LCOA(), LCOEx()]}

def get_metric(metric_id: str) -> LevelizedMetricBase:
    if metric_id not in METRICS:
        raise KeyError(f"Unknown levelized metric '{metric_id}'. Available: {sorted(METRICS)}")
    return METRICS[metric_id]

def list_metrics() -> list[dict[str, Any]]:
    return [m.describe() for m in METRICS.values()]

__all__ = ["METRICS", "get_metric", "list_metrics", "LevelizedMetricBase"]
