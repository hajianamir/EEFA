"""Canonical carrier interface (Addendum A2) + professional savings methodology (A3.2).

Every carrier implements CarrierBase and registers in carriers/__init__.py.
Generic savings formulas (A3.2):
  GrossSavings      = Baseline_consumption - Project_consumption
  Loss_adjustment   = GrossSavings * (Baseline_loss_rate - Project_loss_rate)
  NetSavings        = GrossSavings + Loss_adjustment
  Year1_Savings     = NetSavings * Tariff_year1   (tiered tariffs: cost(base)-cost(proj))
  Annual_t          = Year1 * (1+escalation)^t ;  PV = sum Annual_t/(1+r)^t
  CO2e_avoided      = NetSavings * EmissionFactor
  Simple_Payback    = CAPEX_measure / Year1_Savings ; NPV_measure = PV_Savings - CAPEX_measure
Units follow ISO 80000 / NIST SP 811 (SI canonical units per carrier).

Phase-A remediation (D8/D9): monetisation and emissions are **delegated to
each carrier**. Every carrier declares a ``savings_driver`` (the physical
quantity that is actually saved: energy_kwh, volume_m3, mass_kg, fuel_unit,
thermal_kwh ...) and implements:

* ``driver_saved(v, ctx)``  -> {driver, quantity, unit}: dimensionally correct saved quantity
* ``monetize_year1(v, ctx)`` -> USD/year1 = driver_saved x driver price (tiered where applicable)
* ``co2e_avoided_t(v, ctx)`` -> tCO2e = driver_saved x driver-specific EF (dimensionally correct EF)

The generic ``emission_factor(v)`` (kg per canonical unit) remains the default
for carriers whose canonical unit *is* the driver unit with a fixed EF
(electricity MWh, gas Nm3, fuels, heat GJ, hydrogen kg). Carriers whose
emissions depend on energy intensity (water) or on a different physical
driver (compressed air: kWh) override the delegated methods. A product whose
dimensions do not match the declared driver is impossible by construction:
the finance_ready mapping produced by savings.aggregate_savings carries the
driver quantity/unit/price explicitly, and build_cashflow multiplies only
driver-consistent pairs.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any

def tiered_cost(consumption: float, tiers: list[dict[str, float]]) -> float:
    """Cost under tiered tariff: tiers=[{up_to (canonical/yr, inf allowed as null), price}]."""
    if consumption < 0: raise ValueError("consumption must be >= 0")
    cost, prev = 0.0, 0.0
    for t in tiers:
        up = t.get("up_to"); price = float(t["price"])
        if up is None: qty = max(0.0, consumption - prev)
        else: qty = max(0.0, min(consumption, float(up)) - prev); prev = float(up)
        cost += qty * price
        if up is not None and consumption <= float(up): break
    return cost

def pv_of_savings(year1: float, escalation: float, discount: float, years: int) -> float:
    return sum(year1 * (1 + escalation) ** t / (1 + discount) ** (t + 1) for t in range(years))

class CarrierBase(ABC):
    carrier_id: str = ""
    display_name: str = ""
    unit_canonical: str = ""
    unit_alternatives: list[dict[str, Any]] = []   # {unit, label, factor_to_canonical}
    standards: list[str] = []
    icon: str = "•"
    group: str = ""
    description: str = ""
    # schema fields: {key,label,unit,section,default,min,max,step,hint,source,type?,options?}
    fields: list[dict[str, Any]] = []
    # published-range checks: {field,min,max,message,value_in_range_fn?} evaluated on values
    range_checks: list[dict[str, Any]] = []
    # Phase-A (D9): the physical driver of savings + how it is monetised.
    savings_driver: str = "canonical_unit"
    monetization_rule: str = "net_savings (canonical unit) x tariff_year1"

    # --- subclass hooks -----------------------------------------------------
    @abstractmethod
    def baseline_consumption(self, v: dict[str, Any]) -> float: ...
    @abstractmethod
    def project_consumption(self, v: dict[str, Any]) -> float: ...
    @abstractmethod
    def technical_losses(self, v: dict[str, Any]) -> tuple[float, float]:
        """(baseline_loss_rate, project_loss_rate) as fractions 0..1."""
    @abstractmethod
    def emission_factor(self, v: dict[str, Any]) -> float:
        """kgCO2e per canonical unit."""

    def unit_cost_curve(self, consumption: float, v: dict[str, Any], side: str) -> float:
        """Annual cost at a consumption level; tiered if regulatory.tiers given else flat tariff."""
        tiers = v.get("tiers") or (v.get(side) or {}).get("tiers") if isinstance(v.get(side), dict) else v.get("tiers")
        if tiers:
            return tiered_cost(consumption, tiers if isinstance(tiers, list) else [])
        price = float(v.get(f"{side}_tariff", v.get("tariff_year1", 0.0)) or 0.0)
        return consumption * price

    def energy_intensity(self, v: dict[str, Any]) -> tuple[float, float]:
        """(baseline, project) kWh per canonical unit; override where meaningful."""
        return float(v.get("baseline_energy_intensity_kwh_per_unit", 0.0) or 0.0), float(v.get("project_energy_intensity_kwh_per_unit", 0.0) or 0.0)

    def pumping_energy_kwh_per_m3(self, head_m: float, pump_efficiency: float) -> float:
        """Hydraulic pumping energy: E = rho*g*H/(3.6e6*eta) kWh/m3 (rho=1000 kg/m3)."""
        if not (0 < pump_efficiency <= 1): raise ValueError("pump efficiency must be in (0,1]")
        return 1000 * 9.81 * float(head_m) / (3.6e6 * float(pump_efficiency))

    def standard_volume(self, v_actual: float, p_actual_kpa: float, t_actual_c: float,
                        p_std_kpa: float = 101.325, t_std_c: float = 15.0, z_actual: float = 1.0, z_std: float = 1.0) -> float:
        """ISO 6976 / AGA-8 style correction: V_std = V_act*(P_act/P_std)*(T_std/T_act)*(Z_std/Z_act), T in kelvin."""
        return float(v_actual) * (p_actual_kpa / p_std_kpa) * ((t_std_c + 273.15) / (t_actual_c + 273.15)) * (z_std / z_actual)

    def convert_units(self, value: float, from_unit: str, to_unit: str) -> float:
        units = {self.unit_canonical: 1.0}
        for a in self.unit_alternatives: units[a["unit"]] = float(a["factor_to_canonical"])
        if from_unit not in units or to_unit not in units:
            raise ValueError(f"Unknown unit conversion {from_unit}->{to_unit} for {self.carrier_id}. Available: {sorted(units)}")
        return float(value) * units[from_unit] / units[to_unit]

    # --- Phase-A delegated monetisation / driver / emissions (D8/D9) ----------
    def driver_saved(self, v: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
        """Dimensionally correct saved-quantity dict {driver, quantity, unit}."""
        return {"driver": self.savings_driver, "quantity": ctx["net_savings"], "unit": self.unit_canonical}

    def monetize_year1(self, v: dict[str, Any], ctx: dict[str, Any]) -> float:
        """Year-1 USD savings. Default: tiered tariff difference if tiers are
        supplied, else net_savings x tariff_year1 (driver = canonical unit)."""
        tiers = v.get("tiers") if isinstance(v.get("tiers"), list) and v.get("tiers") else None
        if tiers:
            return float(tiered_cost(ctx["baseline_consumption"], tiers) - tiered_cost(ctx["project_consumption"], tiers))
        return float(ctx["net_savings"] * float(v.get("tariff_year1", 0.0) or 0.0))

    def co2e_avoided_t(self, v: dict[str, Any], ctx: dict[str, Any]) -> float:
        """Avoided emissions in tonnes. Default: net_savings x EF(kg/canonical unit)/1000
        (correct only when EF is per canonical driver unit; override otherwise)."""
        return float(ctx["net_savings"] * ctx["emission_factor_kg_per_unit"] / 1000.0)

    def extras(self, v: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
        return {}

    def validate(self, v: dict[str, Any]) -> tuple[list[str], list[str]]:
        """Returns (errors, warnings). Errors block; warnings recorded in trace/report appendix (A11)."""
        errors, warnings = [], []
        def num(k: Any) -> Any:
            x = v.get(k); return float(x) if isinstance(x, (int, float)) else None
        for k in ("baseline_consumption_value", "project_consumption_value", "baseline_consumption", "project_consumption"):
            x = num(k)
            if x is not None and x < 0: errors.append(f"{k} must be >= 0 (got {x}).")
        for k in ("baseline_loss_rate", "project_loss_rate", "leakage_rate", "baseline_leakage_rate", "project_leakage_rate"):
            x = num(k)
            if x is not None and not (0 <= x <= 1): errors.append(f"{k} must be a fraction in [0,1] (got {x}).")
        for k in ("efficiency", "baseline_efficiency", "project_efficiency", "pump_efficiency", "baseline_pump_efficiency", "project_pump_efficiency",
                  "round_trip_efficiency", "recovery_rate", "baseline_recovery_rate", "project_recovery_rate", "cop_baseline", "cop_project"):
            x = num(k)
            if x is not None and k != "cop_baseline" and k != "cop_project" and not (0 < x <= 1):
                errors.append(f"{k} must be in (0,1] — efficiency cannot exceed 100% (got {x}).")
        # published-range warnings (A11: warning, not error; recorded in trace)
        for chk in self.range_checks:
            x = num(chk["field"])
            if x is not None and not (chk["min"] <= x <= chk["max"]):
                warnings.append(f"{chk['field']}={x} outside published range [{chk['min']}, {chk['max']}] {chk.get('unit','')}: {chk['message']}")
        return errors, warnings

    def default_assumptions(self) -> dict[str, Any]:
        out = {}
        for f in self.fields:
            out[f["key"]] = {"default": f.get("default"), "unit": f.get("unit"), "source": f.get("source", "")}
        return out

    def describe(self) -> dict[str, Any]:
        return {"carrier_id": self.carrier_id, "display_name": self.display_name, "icon": self.icon, "group": self.group,
                "description": self.description, "unit_canonical": self.unit_canonical,
                "unit_alternatives": self.unit_alternatives, "standards": self.standards,
                "default_assumptions": self.default_assumptions(), "fields": self.fields,
                "range_checks": self.range_checks}

    # --- generic professional calculation (A3.2) ----------------------------
    def calculate(self, v: dict[str, Any]) -> dict[str, Any]:
        errors, warnings = self.validate(v)
        if errors: raise ValueError("; ".join(errors))
        base_cons = self.baseline_consumption(v); proj_cons = self.project_consumption(v)
        lb, lp = self.technical_losses(v)
        gross = base_cons - proj_cons
        loss_adj = gross * (lb - lp)
        net = gross + loss_adj
        tiers = v.get("tiers") if isinstance(v.get("tiers"), list) and v.get("tiers") else None
        years = int(v.get("lifetime_years", 20)); disc = float(v.get("discount_rate", 0.07)); esc = float(v.get("escalation_rate", 0.02))
        capex = float(v.get("capex_measure", 0.0) or 0.0)
        ef = self.emission_factor(v)
        ei_b, ei_p = self.energy_intensity(v)
        # Energy balance (D8): saved energy = baseline energy - project energy
        # (volume effect included; previously only the intensity difference x
        # project volume was counted, missing the volume-driven savings).
        energy_b = ei_b * base_cons; energy_p = ei_p * proj_cons; energy_saved = energy_b - energy_p
        ctx: dict[str, Any] = {"baseline_consumption": base_cons, "project_consumption": proj_cons, "gross_savings": gross,
               "loss_adjustment": loss_adj, "net_savings": net,
               "emission_factor_kg_per_unit": ef,
               "baseline_energy_intensity_kwh_per_unit": ei_b, "project_energy_intensity_kwh_per_unit": ei_p,
               "baseline_energy_kwh": energy_b, "project_energy_kwh": energy_p, "energy_saved_kwh": energy_saved}
        # Delegated monetisation + driver + emissions (D9): each carrier decides
        # the dimensionally correct product; the base class never multiplies a
        # canonical-unit quantity by an incompatible tariff itself.
        year1 = self.monetize_year1(v, ctx)
        driver_info = self.driver_saved(v, ctx)
        co2e_t = self.co2e_avoided_t(v, ctx)
        ctx["year1_savings_usd"] = year1; ctx["driver_saved"] = driver_info
        if year1 == 0 and (driver_info["quantity"] or 0) not in (0, 0.0):
            warnings.append(f"No monetisation price supplied for driver '{driver_info.get('driver')}' ({self.monetization_rule}); year1_savings_usd = 0.")
        series = [year1 * (1 + esc) ** t for t in range(years)]
        pv = pv_of_savings(year1, esc, disc, years)
        extras = {}
        try: extras = self.extras(v, ctx)
        except Exception as ex: warnings.append(f"Carrier-specific extras failed: {ex}")
        return {
            "carrier_id": self.carrier_id, "display_name": self.display_name, "group": self.group,
            "unit_canonical": self.unit_canonical,
            "savings_driver": driver_info.get("driver"), "driver_saved": driver_info,
            "monetization_rule": self.monetization_rule,
            "baseline_consumption": round(base_cons, 6), "project_consumption": round(proj_cons, 6),
            "gross_savings": round(gross, 6), "loss_adjustment": round(loss_adj, 6), "net_savings": round(net, 6),
            "tariff_year1": float(v.get("tariff_year1", 0.0) or 0.0), "tiered_tariff_used": bool(tiers),
            "year1_savings_usd": round(year1, 2),
            "annual_savings_series_usd": [round(x, 2) for x in series],
            "pv_savings_usd": round(pv, 2), "capex_measure_usd": capex,
            "simple_payback_years": (round(capex / year1, 3) if year1 > 0 else None),
            "npv_measure_usd": round(pv - capex, 2),
            "emission_factor_kg_per_unit": ef, "co2e_avoided_t": round(co2e_t, 6),
            "energy_kwh": {"baseline": round(energy_b, 3), "project": round(energy_p, 3), "saved": round(energy_saved, 3)},
            "energy_intensity": {"baseline_kwh_per_unit": ei_b, "project_kwh_per_unit": ei_p,
                                 "improvement_kwh_per_unit": ei_b - ei_p,
                                 "energy_saved_kwh": round(energy_saved, 3)},
            "extras": extras, "warnings": warnings,
            "citations": {f["key"]: f.get("source", "") for f in self.fields if f.get("source")},
            "trace": {"formulas": ["Net = Gross + Gross*(loss_base-loss_proj)", "PV = sum Year1*(1+esc)^t/(1+r)^(t+1)",
                                   "Year1 = monetize_year1(v, ctx) [carrier-delegated, driver-consistent]",
                                   "CO2e_t = co2e_avoided_t(v, ctx) [carrier-delegated, dimensionally correct EF]",
                                   "energy_saved_kwh = EI_base*Cons_base - EI_proj*Cons_proj",
                                   "Payback = CAPEX/Year1", "NPV_measure = PV - CAPEX"],
                      "inputs_financial": {"lifetime_years": years, "discount_rate": disc, "escalation_rate": esc, "capex_measure": capex},
                      "loss_rates": {"baseline": lb, "project": lp}},
        }
