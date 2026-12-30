"""Fossil & bio fuels (A1.5): IPCC 2006 Vol.2 / EFDB heating values & emission factors.

Defaults (Tier-1, net calorific basis):
 fuel        NCV GJ/t   CO2 kg/GJ   density kg/L   canonical unit
 diesel      43.0       74.1        0.835          kg
 gasoline    44.3       69.3        0.745          kg
 kerosene    44.1       71.5        0.80           kg
 LPG         47.3       63.1        0.54           kg
 HFO         40.4       77.4        0.96           tonne
 coal        25.8       94.6        —              tonne (bituminous)
 petcoke     32.5       97.5        —              tonne (indicative EFDB range)
Biofuels use lifecycle factors (EU RED II typical values, user-overridable);
biogenic combustion CO2 is reported as memo item, not counted in net EF.
"""
from __future__ import annotations
from typing import Any
from .base import CarrierBase
from .electricity import F

class FuelCarrier(CarrierBase):
    savings_driver = "fuel_unit"
    monetization_rule = "fuel saved (canonical fuel unit) x tariff (USD/canonical unit)"
    ncv_gj_per_t: float = 43.0; co2_kg_per_gj: float = 74.1; density_kg_l: float | None = 0.835
    lifecycle_kg_per_gj: float | None = None  # biofuels: lifecycle EF instead of combustion
    def baseline_consumption(self, v: Any) -> Any: return float(v.get("baseline_consumption_value", 0) or 0)
    def project_consumption(self, v: Any) -> Any: return float(v.get("project_consumption_value", 0) or 0)
    def technical_losses(self, v: Any) -> Any: return float(v.get("baseline_loss_rate", 0) or 0), float(v.get("project_loss_rate", 0) or 0)
    def emission_factor(self, v: Any) -> Any:
        if self.lifecycle_kg_per_gj is not None:
            per_gj = float(v.get("lifecycle_ef_kg_per_gj", self.lifecycle_kg_per_gj) or self.lifecycle_kg_per_gj)
        else:
            per_gj = float(v.get("emission_factor_kg_per_gj", self.co2_kg_per_gj) or self.co2_kg_per_gj)
        per_tonne = per_gj * self.ncv_gj_per_t
        return per_tonne / 1000.0 if self.unit_canonical == "tonne" else per_tonne / 1000.0  # kg per canonical (tonne->kgCO2; kg->kg via /1000 GJ/kg) handled below
    def energy_intensity(self, v: Any) -> Any: return 0.0, 0.0
    def extras(self, v: Any, ctx: Any) -> Any:
        ncv = float(v.get("heating_value_gj_per_tonne", self.ncv_gj_per_t) or self.ncv_gj_per_t)
        conv = (1/1000.0) if self.unit_canonical == "tonne" else (1/1e6)
        return {"ncv_gj_per_tonne": ncv, "density_kg_per_l": self.density_kg_l,
                "energy_saved_gj": round(ctx["net_savings"] * ncv * conv * 1000 if self.unit_canonical == "tonne" else ctx["net_savings"] * ncv / 1e6, 4),
                "biogenic_memo": "Biofuel combustion CO2 reported as memo item (IPCC convention); net EF uses lifecycle factor." if self.lifecycle_kg_per_gj is not None else None}

def _fuel_fields(cid: Any, canon: Any, cons: Any, price_def: Any, price_unit: Any, ncv: Any, ef: Any, dens: Any, lifecycle: Any=None) -> Any:
    alt = [{"unit": canon, "label": canon, "factor_to_canonical": 1.0}]
    if canon == "kg":
        alt += [{"unit": "tonne", "label": "tonne", "factor_to_canonical": 1000.0}]
        if dens: alt.append({"unit": "L", "label": "litres (density-based)", "factor_to_canonical": dens})
    else:
        alt += [{"unit": "kg", "label": "kg", "factor_to_canonical": 0.001}]
        if dens: alt.append({"unit": "L", "label": "litres (density-based)", "factor_to_canonical": dens / 1000.0})
        alt.append({"unit": "barrel", "label": "barrel (158.987 L)", "factor_to_canonical": (dens * 158.987 / 1000.0) if dens else 0.136})
    fields = [
        F("baseline_consumption_value", f"Baseline {cid} consumption", f"{canon}/yr", "baseline", cons, "Pre-project fuel burn.", "Fuel records"),
        F("project_consumption_value", f"Project {cid} consumption", f"{canon}/yr", "project", cons * 0.85, "Post-project (efficiency/fuel-switch).", "Design/metering"),
        F("baseline_loss_rate", "Baseline storage/handling loss", "fraction", "baseline", 0.01, "Evaporation/spillage/handling losses.", "Site estimate", 0, 0.5, 0.005),
        F("project_loss_rate", "Project storage/handling loss", "fraction", "project", 0.005, "", "Design", 0, 0.5, 0.005),
        F("heating_value_gj_per_tonne", "Net calorific value (NCV)", "GJ/t", "technical", ncv, "IPCC 2006 Tier-1 default; override with supplier analysis.", "IPCC 2006 Vol.2 Table 1.2"),
        F("tariff_year1", "Fuel price (year 1)", price_unit, "regulatory", price_def, "Delivered price incl. excise/carbon tax as applicable; record taxes in source note.", "User procurement"),
        F("capex_measure", "Measure CAPEX", "USD", "financial", 80000, "", "User estimate"),
        F("lifetime_years", "Measure lifetime", "years", "financial", 15, "", "", 1, 60, 1),
        F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "", "EN 17463", 0, 0.5, 0.01),
        F("escalation_rate", "Fuel price escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
    ]
    if lifecycle is None:
        fields.append(F("emission_factor_kg_per_gj", "Combustion CO2 factor", "kg/GJ", "technical", ef, "IPCC 2006 Tier-1 (net CV basis).", "IPCC 2006 Vol.2 Table 1.4"))
    else:
        fields.append(F("lifecycle_ef_kg_per_gj", "Lifecycle EF (well-to-wheel)", "kgCO2e/GJ", "technical", lifecycle, "Typical RED II lifecycle value — replace with certified supplier value.", "EU RED II typical values (indicative)"))
    return alt, fields

def make(cid: Any, name: Any, canon: Any, cons: Any, price: Any, punit: Any, ncv: Any, ef: Any, dens: Any, lifecycle: Any=None, desc: Any="", icon: Any="⛽") -> Any:
    cls = type(f"_{cid}", (FuelCarrier,), {})
    obj = cls()
    obj.carrier_id = cid; obj.display_name = name; obj.icon = icon; obj.group = "Fuels"
    obj.unit_canonical = canon; obj.ncv_gj_per_t = ncv; obj.co2_kg_per_gj = ef; obj.density_kg_l = dens
    obj.lifecycle_kg_per_gj = lifecycle
    obj.description = desc or f"{name} carrier: IPCC heating value/emission factor, density conversions, handling losses, price escalation."
    obj.standards = ["IPCC 2006 Guidelines Vol.2 / EFDB", "IEA fuel prices & heating values", "ISO 80000 (units)"]
    alt, fields = _fuel_fields(cid, canon, cons, price, punit, ncv, ef, dens, lifecycle)
    obj.unit_alternatives = alt; obj.fields = fields
    obj.range_checks = [{"field": "heating_value_gj_per_tonne", "min": ncv * 0.9, "max": ncv * 1.1, "unit": "GJ/t", "message": f"IPCC Tier-1 NCV {ncv} GJ/t ±10% (supplier analysis prevails)."}]
    # fix emission_factor for kg-canonical fuels: kgCO2 per kg = ef(kg/GJ)*ncv(GJ/t)/1000
    return obj

FUELS = {f.carrier_id: f for f in [
    make("fuel_diesel", "Diesel", "kg", 500000, 1.1, "USD/kg", 43.0, 74.1, 0.835, desc="Diesel/gas oil (EN 590). ~2.68 kgCO2/L combustion."),
    make("fuel_gasoline", "Gasoline / Petrol", "kg", 300000, 1.3, "USD/kg", 44.3, 69.3, 0.745, desc="Motor gasoline (EN 228). ~2.31 kgCO2/L."),
    make("fuel_kerosene", "Kerosene / Jet Fuel", "kg", 200000, 1.0, "USD/kg", 44.1, 71.5, 0.80, desc="Jet kerosene (Jet A-1). ~2.53 kgCO2/L."),
    make("fuel_lpg", "LPG", "kg", 150000, 0.9, "USD/kg", 47.3, 63.1, 0.54, desc="Liquefied petroleum gas. ~1.51 kgCO2/L."),
    make("fuel_hfo", "Heavy Fuel Oil (HFO)", "tonne", 5000, 450, "USD/tonne", 40.4, 77.4, 0.96, desc="Residual fuel oil (ISO 8217 marine grades)."),
    make("fuel_coal", "Coal (fuel)", "tonne", 20000, 90, "USD/tonne", 25.8, 94.6, None, desc="Bituminous coal fuel: NCV 25.8 GJ/t, ash/sulfur per supplier analysis (enter via NCV override)."),
    make("fuel_petcoke", "Petroleum Coke", "tonne", 8000, 120, "USD/tonne", 32.5, 97.5, None, desc="Petroleum coke (indicative NCV/EF — verify with supplier assay)."),
    make("fuel_biodiesel", "Biodiesel (biofuel)", "kg", 120000, 1.2, "USD/kg", 37.2, 71.0, 0.88, lifecycle=14.0, desc="FAME biodiesel: biogenic CO2 memo item; lifecycle EF ~14 kgCO2e/GJ (RED II typical, indicative)."),
    make("fuel_ethanol", "Ethanol (biofuel)", "kg", 100000, 0.9, "USD/kg", 27.0, 71.3, 0.789, lifecycle=12.0, desc="Fuel ethanol: lifecycle EF indicative — replace with certified value."),
    make("fuel_saf", "Sustainable Aviation Fuel (SAF)", "kg", 100000, 2.2, "USD/kg", 44.1, 71.5, 0.80, lifecycle=14.0, desc="HEFA-SAF indicative lifecycle EF; combustion biogenic memo."),
]}
# corrective emission_factor (kg canonical): tonne -> kgCO2/tonne; kg -> kgCO2/kg
def _ef(self: FuelCarrier, v: Any) -> Any:
    per_gj = float(v.get("lifecycle_ef_kg_per_gj", self.lifecycle_kg_per_gj) or self.lifecycle_kg_per_gj) if self.lifecycle_kg_per_gj is not None else float(v.get("emission_factor_kg_per_gj", self.co2_kg_per_gj) or self.co2_kg_per_gj)
    ncv = float(v.get("heating_value_gj_per_tonne", self.ncv_gj_per_t) or self.ncv_gj_per_t)
    kg_per_tonne = per_gj * ncv
    return kg_per_tonne if self.unit_canonical == "tonne" else kg_per_tonne / 1000.0
# FuelCarrier refines the base EF via this override (factory-built subclasses share it).
FuelCarrier.emission_factor = _ef  # type: ignore[method-assign]
