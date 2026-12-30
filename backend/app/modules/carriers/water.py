"""Water carriers (A1.2): seawater, wastewater, well, river (+ brackish, rainwater).

Each source is a distinct carrier_id with its own energy-intensity defaults,
losses, treatment levels and sustainability constraints. Water source type is
therefore mandatory: the generic id 'water' is NOT registered and returns an
explicit error listing the selectable sources.
Research anchors (2026-12-30):
- SWRO SEC modern plants 2.5–4.0 kWh/m3 (whole-plant incl. pretreatment higher);
  IRENA/IEA-ETSAP brief: RO 3.5–5.0 (2012), MSF 2.5–3.5 kWh_el + ~80 kWh_th/m3.
- Wastewater: IBNET core avg 0.89 kWh/m3, secondary>=95% 0.76 vs primary 0.36;
  WEF MOP32 process values (1000 kWh/MG = 0.264 kWh/m3).
- Pumping energy from hydraulics: E = rho*g*H/(3.6e6*eta).
"""
from __future__ import annotations
from typing import Any
from .base import CarrierBase
from .electricity import F

ALT = [
    {"unit": "m3", "label": "m³", "factor_to_canonical": 1.0},
    {"unit": "L", "label": "litres", "factor_to_canonical": 0.001},
    {"unit": "kL", "label": "kilolitres (1000 L)", "factor_to_canonical": 1.0},
    {"unit": "MG", "label": "million gallons (US)", "factor_to_canonical": 3785.41},
    {"unit": "kgal", "label": "thousand gallons", "factor_to_canonical": 3.78541},
]

COMMON = [
    F("baseline_loss_rate", "Baseline technical loss rate (leakage/backwash/reject)", "fraction", "baseline", 0.15, "Non-revenue water / process losses before measure.", "AWWA M36 (indicative)", 0, 0.9, 0.01),
    F("project_loss_rate", "Project technical loss rate", "fraction", "project", 0.08, "After leakage reduction / recovery improvement.", "AWWA M36 (indicative)", 0, 0.9, 0.01),
    F("tariff_year1", "Water tariff / unit cost (year 1)", "USD/m3", "regulatory", 1.8, "Source-specific tariff incl. treatment & supply charges.", "User tariff schedule", 0),
    F("capex_measure", "Measure CAPEX", "USD", "financial", 250000, "", "User cost estimate"),
    F("lifetime_years", "Measure lifetime", "years", "financial", 20, "", "", 1, 60, 1),
    F("discount_rate", "Discount rate", "/yr", "financial", 0.07, "", "EN 17463", 0, 0.5, 0.01),
    F("escalation_rate", "Tariff escalation", "/yr", "financial", 0.02, "", "", -0.1, 0.3, 0.005),
    F("emission_factor_kg_m3", "Supply (volume) emission factor — legacy fallback", "kgCO2e/m3", "technical", 0.3, "Used only when no grid EF / energy intensities are supplied. Prefer the energy-based method below.", "User LCA / utility report", 0),
    F("grid_emission_factor_kg_kwh", "Grid emission factor for energy savings", "kgCO2e/kWh", "technical", 0.23, "Applied to (EI_base x Cons_base - EI_proj x Cons_proj) kWh saved. Supplying this field switches CO2e to the dimensionally correct energy method (D8).", "IEA/EEA grid EF (indicative preset) — override with your marginal grid factor", 0),
    F("electricity_tariff_usd_kwh", "Electricity tariff for pumping/energy savings", "USD/kWh", "regulatory", 0.12, "Monetises energy-intensity savings (kWh saved x tariff) in addition to volume savings x water tariff. Supplying this field enables energy monetisation (D8).", "User utility bill (indicative preset)", 0),
]
CONS = [
    F("baseline_consumption_value", "Baseline water consumption/abstraction", "m3/yr", "baseline", 500000, "Pre-project volume on the agreed boundary.", "Metering (ISO 24511 assessment)"),
    F("project_consumption_value", "Project water consumption/abstraction", "m3/yr", "project", 380000, "Post-project volume (reuse/efficiency/recycling).", "Project design/metering"),
]
STD_WATER = ["ISO 24510/24511/24512/24513 (water services)", "WHO Guidelines for Drinking-water Quality", "ISO 14046 (water footprint)", "AWWA M36 (loss control)"]

class WaterBase(CarrierBase):
    unit_canonical = "m3"; unit_alternatives = ALT; group = "Water"
    savings_driver = "volume_m3"
    monetization_rule = ("net volume saved (m3) x water tariff_year1 (USD/m3)"
                         " + energy saved (kWh) x electricity_tariff_usd_kwh when supplied")
    icon = "💧"; standards = STD_WATER
    def baseline_consumption(self, v: Any) -> Any: return float(v.get("baseline_consumption_value", 0) or 0)
    def project_consumption(self, v: Any) -> Any: return float(v.get("project_consumption_value", 0) or 0)
    def technical_losses(self, v: Any) -> Any: return float(v.get("baseline_loss_rate", 0) or 0), float(v.get("project_loss_rate", 0) or 0)
    def emission_factor(self, v: Any) -> Any: return float(v.get("emission_factor_kg_m3", 0.3) or 0)
    def energy_intensity(self, v: Any) -> Any:
        return float(v.get("baseline_energy_intensity_kwh_per_unit", 0) or 0), float(v.get("project_energy_intensity_kwh_per_unit", 0) or 0)
    def monetize_year1(self, v: Any, ctx: Any) -> Any:
        # D8: volume savings at the water tariff PLUS energy-intensity savings
        # monetised at the electricity tariff (pumping/compression energy is a
        # real cash saving, not just a reporting metric). The energy term is
        # only added when the electricity tariff field is supplied, so legacy
        # calls that pass only a water tariff keep the volume-only result.
        tiers = v.get("tiers") if isinstance(v.get("tiers"), list) and v.get("tiers") else None
        if tiers:
            from .base import tiered_cost
            vol = tiered_cost(ctx["baseline_consumption"], tiers) - tiered_cost(ctx["project_consumption"], tiers)
        else:
            vol = ctx["net_savings"] * float(v.get("tariff_year1", 0.0) or 0.0)
        if "electricity_tariff_usd_kwh" in v and ctx.get("energy_saved_kwh"):
            vol += ctx["energy_saved_kwh"] * float(v.get("electricity_tariff_usd_kwh") or 0.0)
        return vol
    def co2e_avoided_t(self, v: Any, ctx: Any) -> Any:
        # D8: dimensionally correct method - emissions follow the ENERGY saved
        # (kWh x grid EF), because water supply emissions are energy-driven and
        # the project changes energy intensity. Falls back to the volume EF
        # only when the grid EF field is not supplied.
        if "grid_emission_factor_kg_kwh" in v:
            return ctx.get("energy_saved_kwh", 0.0) * float(v.get("grid_emission_factor_kg_kwh") or 0.0) / 1000.0
        return ctx["net_savings"] * self.emission_factor(v) / 1000.0

class SeawaterCarrier(WaterBase):
    carrier_id = "water_seawater"; display_name = "Water — Seawater (desalination)"; icon = "🌊"
    description = "Seawater desalination: SWRO vs thermal MSF/MED, recovery, brine management, intake/outfall energy. Source type is mandatory — this carrier IS the seawater selection."
    fields = CONS + COMMON + [
        F("feed_tds_mg_l", "Feed seawater TDS (salinity)", "mg/L", "technical", 35000, "Typical open-ocean seawater 30,000–40,000 mg/L; SEC rises with salinity/recovery.", "IEA/IRENA desalination literature", 0, 70000, 500),
        F("baseline_recovery_rate", "Baseline recovery ratio (permeate/feed)", "fraction", "baseline", 0.42, "SWRO typically 40–50%.", "Plant design", 0.05, 0.95, 0.01),
        F("project_recovery_rate", "Project recovery ratio", "fraction", "project", 0.50, "Higher recovery → less intake/brine per m3 but higher SEC.", "Plant design", 0.05, 0.95, 0.01),
        F("baseline_energy_intensity_kwh_per_unit", "Baseline specific energy (SEC)", "kWh/m3", "baseline", 4.2, "Older SWRO whole-plant SEC.", "IRENA/IEA-ETSAP ranged 3.5–5.0 (2012); modern 2.5–4.0", 0),
        F("project_energy_intensity_kwh_per_unit", "Project specific energy (SEC)", "kWh/m3", "project", 3.0, "Modern SWRO with isobaric ERD.", "Peer-reviewed SWRO reviews 2.5–4.0", 0),
        F("membrane_replacement_usd_yr", "Membrane replacement cost", "USD/yr", "project", 60000, "Annualised membrane replacement (affects unit cost).", "Plant O&M estimate"),
        F("thermal_process", "Thermal process in use (MSF/MED)?", "text", "technical", "SWRO", "Record 'MSF'/'MED' if thermal: thermal SEC ~80 kWh_th/m3 (MSF) dominates — see Help.", "IRENA/IEA-ETSAP Tech Brief I12"),
    ]
    range_checks = [
        {"field": "feed_tds_mg_l", "min": 25000, "max": 45000, "unit": "mg/L", "message": "Open-ocean seawater TDS is typically 30,000–40,000 mg/L."},
        {"field": "project_energy_intensity_kwh_per_unit", "min": 2.0, "max": 5.0, "unit": "kWh/m3", "message": "Modern SWRO whole-plant SEC ≈2.5–4.0 kWh/m3 (reviews); 3.5–5.0 in IRENA 2012 brief."},
        {"field": "project_recovery_rate", "min": 0.35, "max": 0.60, "unit": "", "message": "Single-pass SWRO recovery typically 35–55%."},
    ]
    def extras(self, v: Any, ctx: Any) -> Any:
        rb = float(v.get("baseline_recovery_rate", 0.42) or 0.42); rp = float(v.get("project_recovery_rate", 0.5) or 0.5)
        tds = float(v.get("feed_tds_mg_l", 35000) or 35000)
        brine_b = ctx["baseline_consumption"] * (1 - rb) / rb if rb else 0
        brine_p = ctx["project_consumption"] * (1 - rp) / rp if rp else 0
        memb = float(v.get("membrane_replacement_usd_yr", 0) or 0)
        return {"process": v.get("thermal_process", "SWRO"),
                "brine_volume_m3_yr": {"baseline": round(brine_b, 1), "project": round(brine_p, 1)},
                "brine_salinity_mg_l_project": round(tds / max(rp, 1e-6), 0) if rp else None,
                "brine_note": "Salt-balance estimate (permeate ~0 TDS): brine TDS ≈ feed/(1−recovery)… here feed/recovery bounds intake salinity; discharge per local brine rules.",
                "membrane_cost_per_m3_usd": round(memb / ctx["project_consumption"], 4) if ctx["project_consumption"] else 0,
                "unit_cost_before_usd_m3": float(v.get("tariff_year1", 0) or 0),
                "intake_energy_note": "SEC includes intake/pretreatment/post-treatment in whole-plant figures (~+1 kWh/m3 over RO-train SEC)."}

class WastewaterCarrier(WaterBase):
    carrier_id = "water_wastewater"; display_name = "Water — Municipal Wastewater (reuse)"; icon = "♻️"
    description = "Municipal wastewater collection/treatment and reuse: secondary/tertiary levels, biogas energy recovery, sludge handling, reuse value for irrigation/industry."
    fields = CONS + COMMON + [
        F("treatment_level", "Treatment level", "text", "technical", "secondary", "secondary | tertiary — tertiary raises energy intensity.", "WEF/EPA practice"),
        F("baseline_energy_intensity_kwh_per_unit", "Baseline energy intensity", "kWh/m3", "baseline", 0.89, "IBNET core-sample average (≥secondary).", "IBNET benchmarking (321 utilities)", 0),
        F("project_energy_intensity_kwh_per_unit", "Project energy intensity", "kWh/m3", "project", 0.55, "Optimised aeration/biogas operation.", "WEF MOP32 ranges", 0),
        F("baseline_biogas_recovery_kwh_m3", "Baseline biogas energy recovery", "kWh/m3", "baseline", 0.05, "Electricity recovered from digester biogas per m3 treated.", "Plant records", 0),
        F("project_biogas_recovery_kwh_m3", "Project biogas energy recovery", "kWh/m3", "project", 0.15, "Improved digestion/CHP.", "Plant design", 0),
        F("reuse_value_usd_m3", "Reuse value (avoided freshwater)", "USD/m3", "regulatory", 0.8, "Value of reclaimed water displacing freshwater supply.", "User assessment", 0),
    ]
    range_checks = [{"field": "baseline_energy_intensity_kwh_per_unit", "min": 0.1, "max": 2.0, "unit": "kWh/m3", "message": "IBNET utilities 0.04–3.11, avg 0.89; secondary≥95% ≈0.76 vs primary-only 0.36 kWh/m3."}]
    def extras(self, v: Any, ctx: Any) -> Any:
        bb = float(v.get("baseline_biogas_recovery_kwh_m3", 0) or 0); pb = float(v.get("project_biogas_recovery_kwh_m3", 0) or 0)
        reuse = float(v.get("reuse_value_usd_m3", 0) or 0)
        return {"treatment_level": v.get("treatment_level", "secondary"),
                "energy_recovery_kwh_yr": {"baseline": round(bb * ctx["baseline_consumption"], 1), "project": round(pb * ctx["project_consumption"], 1)},
                "net_energy_intensity_kwh_m3": {"baseline": round(float(v.get("baseline_energy_intensity_kwh_per_unit", 0)) - bb, 4), "project": round(float(v.get("project_energy_intensity_kwh_per_unit", 0)) - pb, 4)},
                "reuse_value_usd_yr": round(reuse * ctx["project_consumption"], 2),
                "sludge_note": "Sludge handling energy/cost sits in the 4–14% process share (literature); enter via tariff/capex or project O&M."}

class WellCarrier(WaterBase):
    carrier_id = "water_well"; display_name = "Water — Well (groundwater)"; icon = "🕳️"
    description = "Groundwater abstraction: pumping head, drawdown, pump efficiency, treatment, and aquifer safe-yield sustainability constraint (mandatory check)."
    fields = CONS + COMMON + [
        F("baseline_head_m", "Baseline pumping lift (head)", "m", "baseline", 80, "Static + drawdown + discharge head.", "Well hydraulics", 0),
        F("project_head_m", "Project pumping lift (head)", "m", "project", 60, "Deeper pump/VSD/optimised drawdown.", "Design", 0),
        F("baseline_pump_efficiency", "Baseline pump+motor efficiency", "fraction", "baseline", 0.65, "Wire-to-water efficiency.", "Manufacturer curve", 0.1, 1, 0.01),
        F("project_pump_efficiency", "Project pump+motor efficiency", "fraction", "project", 0.75, "", "Manufacturer curve", 0.1, 1, 0.01),
        F("safe_yield_m3_yr", "Aquifer safe yield (sustainable abstraction)", "m3/yr", "technical", 450000, "Abstraction above safe yield draws down the aquifer — sustainability penalty warning.", "Hydrogeological assessment"),
        F("well_depth_m", "Well depth", "m", "technical", 150, "Context for head/drawdown plausibility.", "Well log", 0),
    ]
    range_checks = [{"field": "baseline_head_m", "min": 5, "max": 600, "unit": "m", "message": "Typical groundwater lifts 5–300 m; >600 m is exceptional."}]
    def energy_intensity(self, v: Any) -> Any:
        eb = self.pumping_energy_kwh_per_m3(float(v.get("baseline_head_m", 0) or 0), float(v.get("baseline_pump_efficiency", 0.65) or 0.65))
        ep = self.pumping_energy_kwh_per_m3(float(v.get("project_head_m", 0) or 0), float(v.get("project_pump_efficiency", 0.75) or 0.75))
        return eb, ep
    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        sy = float(v.get("safe_yield_m3_yr", 0) or 0); ab = float(v.get("project_consumption_value", 0) or 0)
        if sy > 0 and ab > sy: w.append(f"Project abstraction {ab:,.0f} m3/yr exceeds aquifer safe yield {sy:,.0f} m3/yr — sustainability constraint breached (drawdown/mining). Hydrogeological review required.")
        return e, w
    def extras(self, v: Any, ctx: Any) -> Any:
        eb, ep = self.energy_intensity(v)
        return {"pumping_energy_kwh_m3": {"baseline": round(eb, 4), "project": round(ep, 4)},
                "pumping_energy_kwh_yr": {"baseline": round(eb * ctx["baseline_consumption"], 1), "project": round(ep * ctx["project_consumption"], 1)},
                "formula": "E = rho*g*H/(3.6e6*eta), rho=1000 kg/m3", "safe_yield_m3_yr": float(v.get("safe_yield_m3_yr", 0) or 0)}

class RiverCarrier(WaterBase):
    carrier_id = "water_river"; display_name = "Water — River (surface water)"; icon = "🏞️"
    description = "Surface-water intake/abstraction: seasonal availability, environmental-flow reserve, sedimentation and treatment level (potable/industrial/irrigation)."
    fields = CONS + COMMON + [
        F("seasonal_availability_factor", "Seasonal availability factor", "fraction", "technical", 0.85, "Share of year intake can run at design rate (drought/low-flow).", "Hydrological records", 0.05, 1, 0.01),
        F("environmental_flow_m3_yr", "Environmental flow reserve (must remain in river)", "m3/yr", "technical", 2000000, "Abstraction limited to flow above the e-flow reserve.", "Environmental permit"),
        F("available_flow_m3_yr", "Mean available river flow at intake", "m3/yr", "technical", 8000000, "Long-term mean annual flow.", "Gauge records"),
        F("treatment_level", "Treatment level", "text", "technical", "industrial", "potable | industrial | irrigation — cost/energy rises with level.", "Design"),
        F("baseline_energy_intensity_kwh_per_unit", "Baseline energy intensity (intake+treatment)", "kWh/m3", "baseline", 0.35, "Surface-water conventional treatment 0.2–0.4 kWh/m3 (literature).", "Utility benchmarking", 0),
        F("project_energy_intensity_kwh_per_unit", "Project energy intensity", "kWh/m3", "project", 0.25, "Optimised intake/pumping/treatment.", "Design", 0),
    ]
    range_checks = [{"field": "baseline_energy_intensity_kwh_per_unit", "min": 0.05, "max": 1.0, "unit": "kWh/m3", "message": "Conventional surface-water treatment commonly 0.2–0.4 kWh/m3."}]
    def validate(self, v: Any) -> Any:
        e, w = super().validate(v)
        avail = float(v.get("available_flow_m3_yr", 0) or 0); ef = float(v.get("environmental_flow_m3_yr", 0) or 0)
        usable = avail - ef; ab = float(v.get("project_consumption_value", 0) or 0)
        if avail > 0 and ab > usable: w.append(f"Project abstraction {ab:,.0f} m3/yr exceeds usable flow (available {avail:,.0f} − environmental reserve {ef:,.0f} = {usable:,.0f} m3/yr).")
        saf = float(v.get("seasonal_availability_factor", 1) or 1)
        if saf < 0.7: w.append(f"Seasonal availability factor {saf:.2f} is low (<0.70): design for drought/low-flow periods or add storage/alternative source.")
        return e, w
    def extras(self, v: Any, ctx: Any) -> Any:
        return {"treatment_level": v.get("treatment_level", "industrial"), "seasonal_availability_factor": float(v.get("seasonal_availability_factor", 0) or 0),
                "usable_flow_m3_yr": round(float(v.get("available_flow_m3_yr", 0) or 0) - float(v.get("environmental_flow_m3_yr", 0) or 0), 1),
                "sediment_note": "Sedimentation removes solids in primary treatment; sludge/sediment handling sits in losses/tariff — record per site design."}

class BrackishCarrier(WaterBase):
    carrier_id = "water_brackish"; display_name = "Water — Brackish"; icon = "💧"
    description = "Brackish-water desalination (BWRO): lower salinity than seawater, lower SEC."
    fields = CONS + COMMON + [
        F("feed_tds_mg_l", "Feed TDS", "mg/L", "technical", 3000, "Brackish range ~1,000–10,000 mg/L.", "Site analysis", 0, 20000, 100),
        F("baseline_energy_intensity_kwh_per_unit", "Baseline SEC", "kWh/m3", "baseline", 1.6, "", "BWRO literature 0.5–3.5", 0),
        F("project_energy_intensity_kwh_per_unit", "Project SEC", "kWh/m3", "project", 0.9, "", "BWRO literature 0.5–3.5", 0),
    ]
    range_checks = [{"field": "project_energy_intensity_kwh_per_unit", "min": 0.3, "max": 3.5, "unit": "kWh/m3", "message": "BWRO SEC typically 0.5–3.5 kWh/m3."}]

class RainwaterCarrier(WaterBase):
    carrier_id = "water_rain"; display_name = "Water — Rainwater harvesting"; icon = "🌧️"
    description = "Rainwater/greywater harvesting and reuse (supplementary source)."
    fields = CONS + COMMON + [
        F("baseline_energy_intensity_kwh_per_unit", "Baseline energy intensity (mains supply)", "kWh/m3", "baseline", 0.5, "Energy of displaced mains water.", "Utility data", 0),
        F("project_energy_intensity_kwh_per_unit", "Project energy intensity (harvest+pump+treat)", "kWh/m3", "project", 0.15, "", "Design", 0),
    ]

WATER_SOURCES = {c.carrier_id: c for c in [SeawaterCarrier(), WastewaterCarrier(), WellCarrier(), RiverCarrier(), BrackishCarrier(), RainwaterCarrier()]}
