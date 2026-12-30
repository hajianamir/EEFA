"""Module: valuation. Core Energy Valuation (Sec 5.1): LCOE, VALCOE, Firm LCOE, LCOS.
Public API is importable from app.modules.valuation; cross-module calls use public functions only.
"""
from __future__ import annotations
import math
from typing import Any
from .assumptions import tech, TECHNOLOGIES

def crf(r: float, n: int) -> float:
    if n <= 0: raise ValueError("life must be positive")
    if abs(r) < 1e-12: return 1.0 / n
    return r * (1 + r) ** n / ((1 + r) ** n - 1)

def annual_generation_mwh(capacity_kw: float, cf: float) -> float:
    return capacity_kw * cf * 8760.0 / 1000.0

def lcoe(*, capex_kw, fixed_om_kw=0.0, var_om_mwh=0.0, fuel_mwh=0.0, cf, life=25, discount_rate=0.07,
         carbon_price_t=0.0, emission_t_mwh=0.0, decommissioning_kw=0.0, degradation=0.0, capacity_kw=1000.0) -> float:
    """OECD-NEA/EPRI discounted-cost / discounted-generation LCOE (USD/MWh)."""
    if not (0 < cf <= 1): raise ValueError("capacity factor must be in (0,1]")
    num = den = 0.0
    for t in range(0, int(life) + 1):
        df = 1.0 / (1 + discount_rate) ** t
        # Capex at t=0; generation and operating costs in years 1..life.
        gen_mwh = 0.0 if t == 0 else capacity_kw * cf * 8760.0 / 1000.0 * (1 - degradation) ** (t - 1)
        cost = 0.0
        if t == 0: cost += capex_kw * capacity_kw
        else: cost += (fixed_om_kw * capacity_kw + (var_om_mwh + fuel_mwh + carbon_price_t * emission_t_mwh) * gen_mwh)
        if t == int(life): cost += decommissioning_kw * capacity_kw
        num += cost * df; den += gen_mwh * df
    return num / den if den else float("nan")

def lcoe_for_technology(key: str, discount_rate=0.07, carbon_price_t=0.0, **over) -> dict[str, Any]:
    d = tech(key); d.update(over)
    v = lcoe(capex_kw=d["capex_kw"], fixed_om_kw=d["fixed_om_kw"], var_om_mwh=d["var_om_mwh"], fuel_mwh=d["fuel_mwh"],
             cf=d["cf"], life=d["life"], discount_rate=discount_rate, carbon_price_t=carbon_price_t,
             emission_t_mwh=d["emission_t_mwh"], degradation=d.get("degradation", 0.0),
             decommissioning_kw=d.get("decommissioning_kw", 0.0))
    return {"technology": key, "name": d["name"], "lcoe_usd_mwh": round(v, 3), "inputs": d, "source": d["source"]}

def capacity_value_mwh(capacity_credit, capacity_price_kw_yr, cf) -> float:
    return capacity_credit * capacity_price_kw_yr / (cf * 8760.0 / 1000.0)

def valcoe(lcoe_value, *, energy_value_x, energy_value_system, capacity_credit_x, capacity_credit_system,
           capacity_price_kw_yr, cf, flexibility_x, flexibility_system, renewable_share=0.3,
           peaking_capex_kw=800.0, peaking_life=25, discount_rate=0.07) -> dict[str, Any]:
    """IEA VALCOE = LCOE + (E_sys-Ex) + (C_sys-Cx) + (F_sys-Fx)."""
    cap_x = capacity_value_mwh(capacity_credit_x, capacity_price_kw_yr, cf)
    cap_sys = capacity_value_mwh(capacity_credit_system, capacity_price_kw_yr, cf)
    # Flexibility value grows with variable-renewable share, capped at the
    # fixed-cost recovery of a peaking plant spread over its expected output.
    flex_base = renewable_share * crf(discount_rate, peaking_life) * peaking_capex_kw / (0.15 * 8.76)
    flex_x, flex_sys = flexibility_x * flex_base, flexibility_system * flex_base
    adj_e, adj_c, adj_f = energy_value_system - energy_value_x, cap_sys - cap_x, flex_sys - flex_x
    return {"lcoe_usd_mwh": lcoe_value, "energy_adjustment": adj_e, "capacity_adjustment": adj_c,
            "flexibility_adjustment": adj_f, "valcoe_usd_mwh": lcoe_value + adj_e + adj_c + adj_f,
            "capacity_value_x_usd_mwh": cap_x, "flexibility_value_x_usd_mwh": flex_x}

def firm_lcoe(base_lcoe_value, *, storage_capex_kw=0.0, storage_life=15, overbuild_factor=1.0,
              complementarity_discount=0.0, discount_rate=0.07, cf=0.2) -> dict[str, Any]:
    """Firm LCOE: base LCOE + storage/overbuild adder, less complementarity benefit."""
    adder = 0.0
    if storage_capex_kw > 0:
        adder = crf(discount_rate, storage_life) * storage_capex_kw / (cf * 8.76)
    over = (overbuild_factor - 1.0) * base_lcoe_value
    benefit = complementarity_discount * base_lcoe_value
    return {"base_lcoe_usd_mwh": base_lcoe_value, "storage_adder_usd_mwh": adder, "overbuild_adder_usd_mwh": over,
            "complementarity_benefit_usd_mwh": benefit, "firm_lcoe_usd_mwh": base_lcoe_value + adder + over - benefit}

def lcos(*, capex_kwh, fom_kwh_yr=2.0, cycles_per_year=300, depth_of_discharge=0.9, round_trip_efficiency=0.88,
         charging_price_mwh=40.0, life=15, discount_rate=0.07, var_om_mwh=1.0, augmentation_kwh_yr=0.0) -> dict[str, Any]:
    """LCOS (USD/MWh discharged) per NREL ATB / OECD-NEA storage conventions."""
    discharged_per_kwh = cycles_per_year * depth_of_discharge / 1000.0  # MWh per kWh per year
    annual_fixed = crf(discount_rate, life) * capex_kwh + fom_kwh_yr + augmentation_kwh_yr
    fixed_mwh = annual_fixed / discharged_per_kwh if discharged_per_kwh else float("inf")
    charging = charging_price_mwh / round_trip_efficiency
    return {"lcos_usd_mwh": fixed_mwh + charging + var_om_mwh, "fixed_usd_mwh": fixed_mwh,
            "charging_usd_mwh": charging, "annual_discharged_mwh_per_kwh": discharged_per_kwh}

