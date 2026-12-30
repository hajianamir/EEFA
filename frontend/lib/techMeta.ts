/** Technology & energy-carrier metadata: drives DYNAMIC forms, units and sub-menus.
 * Selecting a technology changes the parameter fields, their units, defaults and
 * guidance; selecting a carrier changes every quantity/price unit across modules. */
export interface ParamField {
  key: string; label: string; unit: string; def: number; min?: number; max?: number; step?: number;
  hint: string; mapped?: string; // backend input key when different
}
export interface TechMeta {
  key: string; label: string; group: string; category: "variable-renewable" | "dispatchable" | "storage" | "thermal";
  capex_kw: number; cf: number; life: number; fixed_om_kw: number; capacity_credit: number; flexibility: number;
  primary_carrier: CarrierKey; fields: ParamField[]; notes: string; source: string;
}
export type CarrierKey = "electricity" | "heat" | "cooling" | "gas" | "water";
export interface CarrierMeta {
  key: CarrierKey; label: string; qtyUnit: string; priceUnit: string; defaultPrice: number;
  qtyLabel: string; priceLabel: string; typicalBaseline: number;
}
export const CARRIERS: Record<CarrierKey, CarrierMeta> = {
  electricity: { key: "electricity", label: "Electricity", qtyUnit: "MWh/yr", priceUnit: "USD/MWh", defaultPrice: 80, qtyLabel: "Annual electricity consumption", priceLabel: "Electricity price", typicalBaseline: 10000 },
  heat: { key: "heat", label: "Heat", qtyUnit: "GJ/yr", priceUnit: "USD/GJ", defaultPrice: 18, qtyLabel: "Annual heat demand", priceLabel: "Heat price", typicalBaseline: 20000 },
  cooling: { key: "cooling", label: "Cooling", qtyUnit: "MWh_th/yr", priceUnit: "USD/MWh_th", defaultPrice: 55, qtyLabel: "Annual cooling demand", priceLabel: "Cooling price", typicalBaseline: 5000 },
  gas: { key: "gas", label: "Gas", qtyUnit: "Sm³/yr", priceUnit: "USD/Sm³", defaultPrice: 0.45, qtyLabel: "Annual gas consumption", priceLabel: "Gas price", typicalBaseline: 30000 },
  water: { key: "water", label: "Water", qtyUnit: "m³/yr", priceUnit: "USD/m³", defaultPrice: 1.8, qtyLabel: "Annual water consumption", priceLabel: "Water tariff", typicalBaseline: 50000 },
};
export const CARRIER_LIST = Object.values(CARRIERS);

const commonDegradation: ParamField = { key: "degradation", label: "Annual degradation", unit: "/yr", def: 0.005, min: 0, max: 0.05, step: 0.001, hint: "Output loss per year (module ageing, fouling…).", mapped: "degradation" };

export const TECHNOLOGIES: Record<string, TechMeta> = {
  solar_pv: { key: "solar_pv", label: "Solar PV (utility-scale)", group: "Solar", category: "variable-renewable", capex_kw: 691, cf: 0.174, life: 25, fixed_om_kw: 15, capacity_credit: 0.10, flexibility: 0.2, primary_carrier: "electricity", source: "IRENA RPGC 2024",
    fields: [
      { key: "irradiance", label: "Global horizontal irradiance", unit: "kWh/m²/day", def: 4.8, min: 1, max: 8, step: 0.1, hint: "Site solar resource — obtain from NASA POWER / PVGIS (Data & GIS module)." },
      { key: "tilt_deg", label: "Panel tilt", unit: "°", def: 25, min: 0, max: 90, step: 1, hint: "Near-latitude tilt maximises annual yield." },
      { key: "dc_ac_ratio", label: "DC/AC inverter ratio", unit: "—", def: 1.25, min: 0.8, max: 2, step: 0.05, hint: "Oversizing DC array clips midday peaks but raises capacity factor." },
      { ...commonDegradation, def: 0.005 },
    ], notes: "Variable output follows daylight; capacity credit is low without storage. Pair with batteries in Firm LCOE." },
  csp: { key: "csp", label: "Concentrated Solar Power", group: "Solar", category: "dispatchable", capex_kw: 3677, cf: 0.41, life: 25, fixed_om_kw: 50, capacity_credit: 0.35, flexibility: 0.6, primary_carrier: "electricity", source: "IRENA RPGC 2024",
    fields: [
      { key: "dni", label: "Direct normal irradiance", unit: "kWh/m²/yr", def: 2200, min: 1200, max: 3200, step: 50, hint: "CSP needs high DNI (desert sites)." },
      { key: "thermal_storage_h", label: "Thermal storage", unit: "hours", def: 8, min: 0, max: 24, step: 1, hint: "Molten-salt storage shifts generation to evening peaks." },
      { ...commonDegradation, def: 0.003 },
    ], notes: "Dispatchable solar via thermal storage; high water use for steam cycle (environmental module)." },
  onshore_wind: { key: "onshore_wind", label: "Wind — onshore", group: "Wind", category: "variable-renewable", capex_kw: 1041, cf: 0.34, life: 25, fixed_om_kw: 25, capacity_credit: 0.15, flexibility: 0.25, primary_carrier: "electricity", source: "IRENA RPGC 2024",
    fields: [
      { key: "hub_height_m", label: "Hub height", unit: "m", def: 100, min: 60, max: 180, step: 5, hint: "Taller hubs reach stronger, steadier winds." },
      { key: "mean_wind_ms", label: "Mean wind speed at hub", unit: "m/s", def: 7.5, min: 3, max: 15, step: 0.1, hint: "From MERRA-2 / NASA POWER wind data." },
      { key: "rated_wind_ms", label: "Rated wind speed", unit: "m/s", def: 12, min: 8, max: 18, step: 0.5, hint: "Turbine reaches rated output above this speed." },
      { ...commonDegradation, def: 0.002 },
    ], notes: "Output correlates weakly between turbines — value declines slowly with penetration (VALCOE help)." },
  offshore_wind: { key: "offshore_wind", label: "Wind — offshore", group: "Wind", category: "variable-renewable", capex_kw: 2852, cf: 0.42, life: 25, fixed_om_kw: 80, capacity_credit: 0.30, flexibility: 0.3, primary_carrier: "electricity", source: "IRENA RPGC 2024",
    fields: [
      { key: "water_depth_m", label: "Water depth", unit: "m", def: 35, min: 5, max: 80, step: 5, hint: ">50 m usually needs floating foundations (higher CAPEX)." },
      { key: "mean_wind_ms", label: "Mean wind speed at hub", unit: "m/s", def: 9.5, min: 5, max: 16, step: 0.1, hint: "Offshore winds are stronger and steadier." },
      { key: "distance_shore_km", label: "Distance to shore", unit: "km", def: 20, min: 2, max: 150, step: 1, hint: "Drives export-cable cost and O&M access." },
      { ...commonDegradation, def: 0.002 },
    ], notes: "Higher CAPEX/O&M; high capacity factor and capacity credit." },
  hydro: { key: "hydro", label: "Hydroelectric", group: "Hydro", category: "dispatchable", capex_kw: 2400, cf: 0.44, life: 50, fixed_om_kw: 30, capacity_credit: 0.60, flexibility: 0.8, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "head_m", label: "Gross head", unit: "m", def: 80, min: 5, max: 600, step: 5, hint: "Vertical drop driving the turbines." },
      { key: "design_flow", label: "Design flow", unit: "m³/s", def: 120, min: 1, max: 5000, step: 10, hint: "River/reservoir discharge at design point." },
      { key: "reservoir_gwh", label: "Reservoir storage", unit: "GWh", def: 500, min: 0, max: 10000, step: 50, hint: "Energy storage enables peak dispatch and flexibility value." },
    ], notes: "Long-lived asset (50 yrs); strong capacity/flexibility value. Use water carrier for consumptive-use accounting." },
  geothermal: { key: "geothermal", label: "Geothermal", group: "Geothermal", category: "dispatchable", capex_kw: 4500, cf: 0.85, life: 25, fixed_om_kw: 90, capacity_credit: 0.90, flexibility: 0.7, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "reservoir_temp_c", label: "Reservoir temperature", unit: "°C", def: 180, min: 100, max: 350, step: 5, hint: "Higher enthalpy → flash steam, higher efficiency." },
      { key: "makeup_wells", label: "Make-up wells per year", unit: "wells/yr", def: 0.5, min: 0, max: 5, step: 0.1, hint: "Sustains pressure/temperature over life." },
    ], notes: "Baseload renewable; also supplies direct-use heat — switch carrier to Heat to model heat revenue." },
  biomass: { key: "biomass", label: "Biomass", group: "Bioenergy", category: "dispatchable", capex_kw: 4200, cf: 0.70, life: 25, fixed_om_kw: 120, capacity_credit: 0.80, flexibility: 0.8, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "fuel_price", label: "Biomass fuel price", unit: "USD/GJ", def: 4, min: 0, max: 20, step: 0.1, hint: "Delivered feedstock cost dominates variable cost." },
      { key: "moisture_pct", label: "Fuel moisture", unit: "%", def: 35, min: 5, max: 60, step: 1, hint: "Wetter fuel lowers boiler efficiency." },
      { key: "electrical_efficiency", label: "Electrical efficiency", unit: "/yr", def: 0.28, min: 0.15, max: 0.45, step: 0.01, hint: "Net electric output ÷ fuel energy input.", mapped: "efficiency" },
    ], notes: "Dispatchable; biogenic CO₂ reported separately in the carbon module." },
  marine: { key: "marine", label: "Marine / tidal", group: "Ocean", category: "variable-renewable", capex_kw: 6500, cf: 0.30, life: 25, fixed_om_kw: 180, capacity_credit: 0.40, flexibility: 0.4, primary_carrier: "electricity", source: "IEA TCP Ocean Energy",
    fields: [
      { key: "tidal_range_m", label: "Tidal range", unit: "m", def: 6, min: 1, max: 15, step: 0.5, hint: "Predictable lunar-driven resource." },
      { key: "current_ms", label: "Mean current speed", unit: "m/s", def: 2.2, min: 0.5, max: 4, step: 0.1, hint: "Tidal-stream resource strength." },
    ], notes: "Highly predictable (unlike wind/solar) — valuable in VALCOE flexibility terms." },
  gas_ccgt: { key: "gas_ccgt", label: "Gas CCGT", group: "Thermal", category: "thermal", capex_kw: 1400, cf: 0.55, life: 30, fixed_om_kw: 18, capacity_credit: 0.95, flexibility: 0.9, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "fuel_usd_mwh", label: "Fuel cost", unit: "USD/MWh", def: 38, min: 0, max: 150, step: 1, hint: "Gas-price driven; use Gas carrier to model procurement savings.", mapped: "fuel_usd_mwh" },
      { key: "electrical_efficiency", label: "Net efficiency (LHV)", unit: "/yr", def: 0.58, min: 0.35, max: 0.65, step: 0.01, hint: "Combined-cycle efficiency at full load." },
      { key: "emission_t_mwh", label: "Emission factor", unit: "tCO₂/MWh", def: 0.37, min: 0, max: 1, step: 0.01, hint: "Default 0.37 for gas; carbon price then drives LCOE strongly." },
    ], notes: "Flexible and firm; fuel + carbon costs dominate. Try Finance with a rising carbon price." },
  gas_ocgt: { key: "gas_ocgt", label: "Gas OCGT (peaking)", group: "Thermal", category: "thermal", capex_kw: 800, cf: 0.15, life: 25, fixed_om_kw: 12, capacity_credit: 0.95, flexibility: 1.0, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "fuel_usd_mwh", label: "Fuel cost", unit: "USD/MWh", def: 55, min: 0, max: 200, step: 1, hint: "Runs few hours at peak prices — high capture price needed.", mapped: "fuel_usd_mwh" },
      { key: "running_hours", label: "Running hours", unit: "h/yr", def: 1314, min: 100, max: 8760, step: 50, hint: "CF 0.15 ≈ 1,314 h/yr." },
    ], notes: "Low CAPEX, high variable cost; earns capacity + flexibility value (VALCOE)." },
  coal: { key: "coal", label: "Coal (unabated)", group: "Thermal", category: "thermal", capex_kw: 3200, cf: 0.65, life: 30, fixed_om_kw: 60, capacity_credit: 0.95, flexibility: 0.4, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "fuel_usd_mwh", label: "Fuel cost", unit: "USD/MWh", def: 22, min: 0, max: 80, step: 1, hint: "Cheap fuel, high emissions — carbon price is decisive.", mapped: "fuel_usd_mwh" },
      { key: "emission_t_mwh", label: "Emission factor", unit: "tCO₂/MWh", def: 0.85, min: 0, max: 1.5, step: 0.01, hint: "≈0.85–1.0 for coal steam plant." },
    ], notes: "Highest lifecycle GWP in the library; strong Social LCOE penalty." },
  nuclear: { key: "nuclear", label: "Nuclear (large, NOAK)", group: "Nuclear", category: "dispatchable", capex_kw: 5502, cf: 0.85, life: 60, fixed_om_kw: 120, capacity_credit: 0.95, flexibility: 0.15, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "construction_years", label: "Construction period", unit: "years", def: 7, min: 3, max: 12, step: 1, hint: "Long construction → high financing cost (IDC)." },
      { key: "decommissioning_kw", label: "Decommissioning cost", unit: "USD/kW", def: 800, min: 0, max: 3000, step: 50, hint: "End-of-life dismantling provision.", mapped: "decommissioning_kw" },
      { key: "fuel_usd_mwh", label: "Fuel + waste cost", unit: "USD/MWh", def: 8, min: 0, max: 30, step: 1, hint: "Uranium, enrichment and waste disposal.", mapped: "fuel_usd_mwh" },
    ], notes: "Very CAPEX-heavy, 60-year life: LCOE is extremely sensitive to the discount rate — try ±2pp in Sensitivity." },
  nuclear_sm_r: { key: "nuclear_sm_r", label: "Nuclear SMR (NOAK)", group: "Nuclear", category: "dispatchable", capex_kw: 7092, cf: 0.85, life: 60, fixed_om_kw: 140, capacity_credit: 0.95, flexibility: 0.2, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025",
    fields: [
      { key: "construction_years", label: "Construction period", unit: "years", def: 4, min: 2, max: 8, step: 1, hint: "Factory fabrication shortens on-site works." },
      { key: "decommissioning_kw", label: "Decommissioning cost", unit: "USD/kW", def: 600, min: 0, max: 3000, step: 50, hint: "End-of-life provision.", mapped: "decommissioning_kw" },
    ], notes: "NOAK overnight cost assumed; FOAK costs are roughly 50% higher (NEA/EPRI 2025)." },
  battery_storage: { key: "battery_storage", label: "Battery storage (4h)", group: "Storage", category: "storage", capex_kw: 1169, cf: 0.167, life: 15, fixed_om_kw: 12, capacity_credit: 0.90, flexibility: 1.0, primary_carrier: "electricity", source: "OECD-NEA/EPRI 2025; NREL ATB",
    fields: [
      { key: "duration_h", label: "Duration (energy ÷ power)", unit: "hours", def: 4, min: 0.5, max: 12, step: 0.5, hint: "Energy capacity = power × duration." },
      { key: "cycles_per_year", label: "Full cycles", unit: "cycles/yr", def: 300, min: 10, max: 700, step: 10, hint: "One cycle/day ≈ 365; drives LCOS strongly.", mapped: "cycles_per_year" },
      { key: "depth_of_discharge", label: "Depth of discharge", unit: "/yr", def: 0.9, min: 0.3, max: 1, step: 0.05, hint: "Usable fraction of nameplate energy.", mapped: "depth_of_discharge" },
      { key: "round_trip_efficiency", label: "Round-trip efficiency", unit: "/yr", def: 0.88, min: 0.6, max: 0.97, step: 0.01, hint: "Charge→discharge energy ratio.", mapped: "round_trip_efficiency" },
    ], notes: "Storage consumes energy to shift it: use LCOS (Firm & LCOS module), not LCOE." },
};
export const TECH_LIST = Object.values(TECHNOLOGIES);

/** Default finance inputs for a technology + carrier pair (units follow the carrier). */
export function defaultsFor(techKey: string, carrier: CarrierKey) {
  const t = TECHNOLOGIES[techKey] || TECHNOLOGIES.solar_pv;
  const c = CARRIERS[carrier];
  const params: Record<string, number> = {};
  t.fields.forEach(f => { params[f.key] = f.def; });
  return {
    technology: t.key, capacity_kw: 10000, capacity_factor: t.cf, capex_usd_kw: t.capex_kw,
    fixed_om_usd_kw_yr: t.fixed_om_kw, life_years: t.life,
    electricity_price_usd_mwh: carrier === "electricity" ? c.defaultPrice : 80,
    price_value: c.defaultPrice, discount_rate: 0.07, tax_rate: 0.25,
    debt_fraction: 0.6, debt_rate: 0.05, debt_tenor_years: 15,
    degradation: params["degradation"] ?? 0.005, params,
  };
}
export const fmtMoney = (v: any) => (typeof v === "number" && isFinite(v) ? v.toLocaleString("en-US", { maximumFractionDigits: 0 }) : "—");
export const fmtPct = (v: any) => (typeof v === "number" && isFinite(v) ? `${(v * 100).toFixed(1)}%` : "—");
export const fmtX = (v: any) => (typeof v === "number" && isFinite(v) ? `${v.toFixed(2)}x` : "—");
export const fmt2 = (v: any) => (typeof v === "number" && isFinite(v) ? v.toFixed(2) : "—");
