/** Shared API request/response types mirroring backend JSON shapes (F9).
    Backend calculation responses carry more fields than any single page
    renders; interfaces therefore pair the consumed fields with an index
    signature, and each page accesses only what it actually displays. */

export interface CashflowYearRow {
  year: number;
  cfads: number;
  dscr: number | null;
  debt_service: number;
  principal: number;
  debt_balance: number;
  [key: string]: unknown;
}

export interface CashflowIndicators {
  npv_usd: number | null;
  irr: number | null;
  equity_irr: number | null;
  mirr: number | null;
  min_dscr: number | null;
  llcr_at_close: number | null;
  discounted_payback_years: number | null;
  roic_avg: number | null;
  [key: string]: unknown;
}

export interface CashflowResult {
  indicators: CashflowIndicators;
  years: CashflowYearRow[];
  [key: string]: unknown;
}

export interface CashflowInput {
  technology: string;
  capacity_kw: number;
  capacity_factor: number;
  capex_usd_kw: number;
  electricity_price_usd_mwh: number;
  discount_rate: number;
  tax_rate: number;
  debt_fraction: number;
  debt_rate: number;
  debt_tenor_years: number;
  depreciation_method: string;
  depreciation_rate: number;
  itc_pct: number;
  ptc_usd_mwh: number;
  debt_sculpted: boolean;
  target_dscr: number;
  revenue_escalation: number;
  cost_escalation: number;
  working_capital_pct_revenue: number;
  carbon_price_usd_t: number;
  carbon_credits_t_per_year: number;
  salvage_pct_capex: number;
  degradation: number;
  life_years: number;
  [key: string]: unknown;
}

export interface GisResult {
  connectors: { nasa_power: string; pvgis: string };
  geojson: unknown;
  [key: string]: unknown;
}

export interface EnvironmentalResult {
  lcoe_usd_mwh: number | null;
  external_cost_usd_mwh: number | null;
  social_lcoe_usd_mwh: number | null;
  lifetime_gwp_tco2e: number | null;
  lifetime_water_m3: number | null;
  epbt_years: number | null;
  gwp_kg_mwh: number | null;
  water_m3_mwh: number | null;
  lifetime_generation_mwh: number | null;
  [key: string]: unknown;
}

export interface ValcoeResult {
  method: string;
  warnings?: string[];
  lcoe_usd_mwh: number | null;
  valcoe_usd_mwh: number | null;
  energy_adjustment: number | null;
  capacity_adjustment: number | null;
  flexibility_adjustment: number | null;
  capacity_value_x_usd_mwh: number | null;
  flexibility_value_x_usd_mwh: number | null;
  [key: string]: unknown;
}

export interface ClimateResult {
  warming_2100: number | null;
  pv_climate_loss_usd: number | null;
  adaptation_benefit_pv_usd: number | null;
  annual_generation_loss_mwh: number | null;
  adapted_generation_loss_mwh: number | null;
  flood_mult: number | null;
  storm_mult: number | null;
  heat_mult: number | null;
  opex_uplift_pct: number | null;
  gen_loss_pct: number | null;
  [key: string]: unknown;
}

export interface FirmLcoeResult {
  method: string;
  warnings?: string[];
  base_lcoe_usd_mwh: number | null;
  firm_lcoe_usd_mwh: number | null;
  storage_adder_usd_mwh: number | null;
  [key: string]: unknown;
}

export interface LcosResult {
  lcos_usd_mwh: number | null;
  charging_usd_mwh: number | null;
  fixed_usd_mwh: number | null;
  annual_discharged_mwh_per_kwh: number;
  [key: string]: unknown;
}

export interface RovResult {
  expanded_npv_usd: number | null;
  optimal_first_choice: string;
  option_premium_usd: number | null;
  note?: string;
  [key: string]: unknown;
}

export interface CarbonResult {
  gross_tco2e: number | null;
  net_credits_tco2e: number | null;
  ccp_approved?: boolean;
  [key: string]: unknown;
}

export interface CbdcLedgerRow {
  hash: string;
  payload: string;
  [key: string]: unknown;
}

export interface CbdcResult {
  status: string;
  total_cbdc_usd: number | null;
  atomic_delivery_vs_payment: boolean;
  ledger: CbdcLedgerRow[];
  [key: string]: unknown;
}

export interface ProformaYearRow {
  year: number;
  revenue: number;
  opex_cash: number;
  depreciation: number;
  ebit: number;
  interest: number;
  tax: number;
  net_income: number;
  add_depreciation: number;
  wc_change: number;
  principal_repaid: number;
  operating_and_financing_cashflow: number;
  ppe_book: number;
  cash_balance: number;
  working_capital: number;
  debt_balance: number;
  [key: string]: unknown;
}

export interface ProformaResult {
  balance_check_usd: number | null;
  income_statement: ProformaYearRow[];
  cash_flow_statement: ProformaYearRow[];
  balance_sheet: ProformaYearRow[];
  [key: string]: unknown;
}

export interface MonteCarloResult {
  npv_median: number | null;
  npv_p5: number | null;
  npv_p95: number | null;
  prob_npv_positive: number | null;
  var_95_npv_loss: number | null;
  cvar_95_npv_loss: number | null;
  npv_samples?: number[];
  [key: string]: unknown;
}

export interface McdaRankingRow {
  rank: number;
  alternative: string;
  score: number;
  [key: string]: unknown;
}

export interface McdaResult {
  ranking: McdaRankingRow[];
  scores: Record<string, number>;
  [key: string]: unknown;
}

export interface PortfolioResult {
  method: string;
  selected: string[];
  total_npv_usd: number | null;
  total_capex_usd: number | null;
  [key: string]: unknown;
}

export interface ScenarioInputs {
  technology: string;
  capacity_kw: number;
  electricity_price_usd_mwh: number;
  capex_usd_kw: number;
  capacity_factor: number;
  discount_rate: number;
  debt_fraction: number;
  debt_rate: number;
  debt_tenor_years: number;
  tax_rate: number;
  carbon_price_usd_t?: number;
  carbon_credits_t_per_year?: number;
  [key: string]: string | number | boolean | undefined;
}

export interface AssumptionTechRow {
  name: string;
  capex_kw: number;
  cf: number;
  life: number;
  source: string;
  [key: string]: unknown;
}

export interface AssumptionsResult {
  version: string;
  technologies: Record<string, AssumptionTechRow>;
  emission_factors_t_mwh: Record<string, number>;
  [key: string]: unknown;
}

export interface ModuleRegistryEntry {
  title: string;
  section: string;
  package: string;
  api: string[];
  [key: string]: unknown;
}

export interface ModulesResult {
  modules: ModuleRegistryEntry[];
  [key: string]: unknown;
}

export interface NarrativeResult {
  narrative?: string[];
  indicators?: CashflowIndicators;
  [key: string]: unknown;
}

export interface LcoeResult {
  lcoe_usd_mwh: number | null;
  [key: string]: unknown;
}

export interface TornadoRow {
  parameter: string;
  value_low: number;
  value_high: number;
  swing: number;
  [key: string]: unknown;
}

export interface SensitivityResult {
  base: number;
  tornado: TornadoRow[];
  [key: string]: unknown;
}

export interface PredictiveMaintenance {
  total_expected_om_usd: number | null;
  annual_hazard_rate: number;
  [key: string]: unknown;
}

export interface ForecastResult {
  forecast: number[];
  lower_80: number[];
  upper_80: number[];
  trend: number | null;
  sigma: number | null;
  predictive_maintenance: PredictiveMaintenance | null;
  [key: string]: unknown;
}

export interface DispatchSampleHour {
  hour: number;
  generation_mw: number;
  demand_mw: number;
  storage_mwh: number;
  [key: string]: unknown;
}

export interface DispatchResult {
  annual_generation_mwh: number;
  average_capacity_factor: number;
  curtailment_pct_generation: number;
  curtailment_mwh: number;
  storage_discharged_mwh: number;
  storage_charged_mwh: number;
  sample_48h: DispatchSampleHour[];
  [key: string]: unknown;
}

export interface LevelizedTrace {
  t0_k?: number | null;
  p0_bar?: number | null;
  exergy_factor?: number | null;
  eta_ex?: number | null;
  exergy_basis?: string;
  [key: string]: unknown;
}

export interface LevelizedCarbonReady {
  emission_intensity_kg_per_kg_h2?: number | null;
  emission_intensity_kg_per_t_nh3?: number | null;
  emission_intensity_kg_per_m3?: number | null;
  emission_intensity_kg_per_kwh_th?: number | null;
  annual_tco2e?: number | null;
  [key: string]: unknown;
}

export interface LevelizedFinanceReady {
  annual_output?: number | null;
  output_unit?: string;
  [key: string]: unknown;
}

export interface LevelizedResult {
  display_name: string;
  value: number | null;
  unit: string;
  selector?: Record<string, unknown>;
  exergy_factor: number | null;
  lcoex_usd_per_kwh_ex: number | null;
  boundary?: string;
  warnings?: string[];
  formulas?: string[];
  citations?: Record<string, unknown>;
  trace?: LevelizedTrace;
  carbon_ready?: LevelizedCarbonReady;
  finance_ready?: LevelizedFinanceReady;
  [key: string]: unknown;
}

export interface LevelizedChainResult extends LevelizedResult {
  chained_from?: string;
}

export interface LevelizedSaveResult {
  scenario_id: string;
  result: LevelizedResult;
  finance_integration?: string;
  [key: string]: unknown;
}

export interface CarrierResult {
  display_name: string;
  unit_canonical: string;
  net_savings: number | null;
  year1_savings_usd: number | null;
  pv_savings_usd: number;
  co2e_avoided_t: number | null;
  emission_factor_kg_per_unit: number | null;
  simple_payback_years: number | null;
  npv_measure_usd: number | null;
  baseline_consumption: number | null;
  project_consumption: number | null;
  tiered_tariff_used?: boolean;
  warnings?: string[];
  extras?: Record<string, unknown>;
  trace?: { formulas?: string[]; [key: string]: unknown };
  citations?: Record<string, unknown>;
  [key: string]: unknown;
}

export interface SavingsTotals {
  year1_savings_usd: number | null;
  pv_savings_usd: number | null;
  capex_measure_usd: number | null;
  npv_measures_usd: number | null;
  co2e_avoided_t_per_year: number | null;
  [key: string]: unknown;
}

export interface SavingsAggregateResult {
  carriers: CarrierResult[];
  totals: SavingsTotals;
  carbon_coupling?: { carbon_revenue_usd_per_year?: number | null; [key: string]: unknown };
  warnings?: string[];
  finance_ready_carrier_savings?: unknown;
  [key: string]: unknown;
}

export interface SavingsScenarioSaveResult {
  scenario_id: string;
  [key: string]: unknown;
}

export interface HealthResult {
  version: string;
  database: string;
  outbox?: { unpublished?: number; dead_letter?: number; [key: string]: unknown };
  [key: string]: unknown;
}
