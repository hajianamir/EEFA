"""Carrier registry (Addendum A1/A2): enumerate dynamically for the Savings tab.

Water is registered ONLY as source-specific carriers (water_seawater,
water_wastewater, water_well, water_river, water_brackish, water_rain) —
requesting generic 'water' raises an explicit error (A11: source mandatory).
"""
from typing import Any

from .base import CarrierBase, tiered_cost, pv_of_savings
from .electricity import ElectricityCarrier
from .water import WATER_SOURCES
from .gas import NaturalGasCarrier
from .compressed_air import CompressedAirCarrier
from .fuels import FUELS
from .hydrogen import HydrogenCarrier, PATHWAY_DEFAULTS
from .heat_cooling import HeatCarrier, CoolingCarrier

CARRIER_REGISTRY: dict[str, CarrierBase] = {}
for _c in [ElectricityCarrier(), NaturalGasCarrier(), CompressedAirCarrier(), HydrogenCarrier(), HeatCarrier(), CoolingCarrier()]:
    CARRIER_REGISTRY[_c.carrier_id] = _c
CARRIER_REGISTRY.update(WATER_SOURCES)
CARRIER_REGISTRY.update(FUELS)

def get_carrier(carrier_id: str) -> CarrierBase:
    if carrier_id == "water":
        raise KeyError("Water source type is mandatory: select one of " + ", ".join(sorted(WATER_SOURCES)) + ".")
    if carrier_id not in CARRIER_REGISTRY:
        raise KeyError(f"Unknown carrier '{carrier_id}'. Available: {sorted(CARRIER_REGISTRY)}")
    return CARRIER_REGISTRY[carrier_id]

def list_carriers() -> list[dict[str, Any]]:
    return [c.describe() for c in CARRIER_REGISTRY.values()]

__all__ = ["CARRIER_REGISTRY", "get_carrier", "list_carriers", "CarrierBase", "tiered_cost", "pv_of_savings", "PATHWAY_DEFAULTS"]
