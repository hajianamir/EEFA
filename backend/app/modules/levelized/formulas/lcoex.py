"""LCOEx formulas (B2.6; Kocher et al., Energy Environ. Sci. 2026, 19, 460-477).

Source term:  LCOEx_source = LCOE_source / f_e       (f_e: exergy/energy factor)
System term:  LCOEx_out = LCOEx_in / eta_ex + CRF * NPC_system / Ex_out_annual
              with NPC_system = CAPEX + sum_t OPEX_t/(1+r)^t  (OPEX discounted;
              for level OPEX this reduces to (CRF*CAPEX + OPEX)/Ex_out exactly).
Heat:         f_e = 1 - T0/T_out (Carnot factor);  Ex_heat = Q * f_e
Work:         f_e = 1
Fuel/chemical: Ex = m * ex_specific (Szargut, Morris & Steward 1988, Model II,
              standard chemical exergy at T0=298.15 K, p0=1.01325 bar).
Water:        liquid-water chemical exergy ~ 900 kJ/kmol = 0.0139 kWh/m3 (negligible).
"""
from __future__ import annotations
from typing import Any
from .common import crf

# Szargut et al. (1988) Model II standard molar chemical exergy [kJ/kmol] and molar mass [kg/kmol]
_SZARGUT = {  # substance: (kJ/kmol, kg/kmol)
    "hydrogen": (236100.0, 2.01594), "natural_gas_ch4": (831650.0, 16.043), "methane": (831650.0, 16.043),
    "ammonia": (337900.0, 17.031), "methanol": (722300.0, 32.042), "ethanol": (1357700.0, 46.069),
    "carbon_monoxide": (275100.0, 28.010), "nitrogen": (720.0, 28.014), "oxygen": (3970.0, 31.999),
    "water_liquid": (900.0, 18.015), "carbon_dioxide": (19870.0, 44.010),
}
CHEMICAL_EXERGY_KWH_PER_KG = {k: (kj / m) / 3600.0 for k, (kj, m) in _SZARGUT.items()}

def carnot_factor(t_out_k: float, t0_k: float) -> float:
    if t_out_k <= 0: raise ValueError("output temperature must be positive (K)")
    f = 1.0 - t0_k / t_out_k
    if f < 0: raise ValueError(f"Carnot factor negative: T_out {t_out_k} K below reference T0 {t0_k} K (heat below ambient carries no useful exergy in this convention).")
    return f

def exergy_factor(output_type: str, t_out_k: float | None = None, t0_k: float = 298.15,
                  substance: str | None = None, lhv_kwh_per_kg: float | None = None) -> float:
    """Dimensionless f_e = Ex/E for the output."""
    if output_type == "electricity_work": return 1.0
    if output_type == "heat":
        if t_out_k is None: raise ValueError("supply temperature T_out is required for heat exergy factor")
        return carnot_factor(t_out_k, t0_k)
    if output_type == "fuel_chemical":
        if substance is None or substance not in CHEMICAL_EXERGY_KWH_PER_KG:
            raise ValueError(f"unknown substance for chemical exergy: {substance}. Available: {sorted(CHEMICAL_EXERGY_KWH_PER_KG)}")
        ex = CHEMICAL_EXERGY_KWH_PER_KG[substance]
        if lhv_kwh_per_kg:
            return ex / lhv_kwh_per_kg
        return ex  # per-kg basis handled by caller
    if output_type == "water_separation":
        return CHEMICAL_EXERGY_KWH_PER_KG["water_liquid"]  # ~0.0139 kWh/kg content basis
    raise ValueError(f"unknown output_type '{output_type}'")

def lcoex_from_energy_cost(levelized_energy_cost: float, f_e: float) -> float:
    """LCOEx of an energy source = LCOE / f_e (Kocher et al. eqn for sources)."""
    if f_e <= 0: raise ValueError("exergy factor must be positive")
    return levelized_energy_cost / f_e

def lcoex_chain(lcoex_in: float, eta_ex: float, capex: float, opex_annual: float, discount_rate: float,
                lifetime_years: int, ex_out_annual_kwh: float) -> tuple[float, dict[str, Any]]:
    """LCOEx_out = LCOEx_in/eta_ex + CRF*(CAPEX + PV(OPEX)) / Ex_out_annual."""
    if not (0 < eta_ex <= 1): raise ValueError("exergetic efficiency must be in (0,1]")
    if ex_out_annual_kwh <= 0: raise ValueError("annual exergy output must be positive")
    pv_opex = sum(opex_annual / (1 + discount_rate) ** t for t in range(1, lifetime_years + 1))
    npc = capex + pv_opex
    system_term = crf(discount_rate, lifetime_years) * npc / ex_out_annual_kwh
    source_term = lcoex_in / eta_ex
    return source_term + system_term, {"lcoex_in": lcoex_in, "eta_ex": eta_ex, "source_term": source_term,
                                       "npc_system_usd": npc, "pv_opex_usd": pv_opex, "system_term": system_term,
                                       "ex_out_annual_kwh": ex_out_annual_kwh, "crf": crf(discount_rate, lifetime_years)}
