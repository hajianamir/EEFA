/** Comprehensive Help Center content (Section 7): every module with purpose,
 * inputs (units/defaults), ALL formulas, standards with links, worked examples,
 * interpretation guidance and limitations. Keep in sync with backend/app/modules/*. */
export interface HelpInput {
  name: string;
  unit: string;
  def: string;
  required: boolean;
  desc: string;
}
export interface HelpStandard {
  name: string;
  url: string;
  note: string;
}
export interface HelpArticle {
  slug: string;
  title: string;
  module: string;
  category: string;
  purpose: string;
  inputs: HelpInput[];
  formulas: string[];
  standards: HelpStandard[];
  example: { setup: string; steps: string[]; result: string };
  interpretation: string[];
  limitations: string[];
}
const std = (name: string, url: string, note: string): HelpStandard => ({ name, url, note });

export const HELP_FULL: HelpArticle[] = [
  {
    slug: "lcoe",
    title: "LCOE — Levelised Cost of Electricity",
    module: "5.1 Core Valuation",
    category: "Core valuation",
    purpose:
      "LCOE is the constant real price per MWh at which a plant exactly breaks even over its life: discounted lifetime costs (investment, fixed/variable O&M, fuel, CO₂ cost, decommissioning) divided by discounted lifetime generation. It is a plant-level (busbar) cost-competitiveness metric — deliberately blind to WHEN and WHERE electricity is produced, which is why EEFA pairs it with VALCOE and Firm LCOE.",
    inputs: [
      {
        name: "Technology",
        unit: "registry key",
        def: "solar_pv",
        required: true,
        desc: "Selects the default parameter set (top bar). Changing it replaces CAPEX/CF/life defaults and the technology-specific sub-form (tilt, hub height, head…).",
      },
      {
        name: "CAPEX (capex_usd_kw)",
        unit: "USD/kW",
        def: "691 (solar PV)",
        required: true,
        desc: "Overnight capital cost incl. balance-of-plant and grid connection. Source per technology shown in the Assumption Library.",
      },
      {
        name: "Capacity factor (cf)",
        unit: "0–1",
        def: "0.174 (solar PV)",
        required: true,
        desc: "Actual annual generation ÷ (nameplate × 8,760 h). The single most influential operating assumption for capital-heavy plants.",
      },
      {
        name: "Fixed O&M",
        unit: "USD/kW/yr",
        def: "15 (solar PV)",
        required: false,
        desc: "Time-based operating cost independent of output (staff, insurance, land lease).",
      },
      {
        name: "Variable O&M + fuel",
        unit: "USD/MWh",
        def: "0 / tech-specific",
        required: false,
        desc: "Output-based costs; fuel dominates for thermal plants (gas CCGT ≈ 38 USD/MWh default).",
      },
      {
        name: "Discount rate",
        unit: "/yr",
        def: "0.07",
        required: true,
        desc: "Real discount rate (cost of capital). NEA/EPRI 2025 harmonises at 5% real; IEA 2020 used 7% — state yours in every report.",
      },
      {
        name: "Carbon price",
        unit: "USD/tCO₂",
        def: "50 (illustrative)",
        required: false,
        desc: "Multiplied by the technology emission factor. NEA/EPRI medians include 50 USD/t — set 0 for a carbon-free LCOE.",
      },
      { name: "Degradation", unit: "/yr", def: "0.005 solar", required: false, desc: "Annual output decline (panel ageing, well decline, fouling)." },
      { name: "Decommissioning", unit: "USD/kW", def: "0 (800 nuclear)", required: false, desc: "End-of-life dismantling cost, discounted from final year." },
    ],
    formulas: [
      "LCOE = [ Σ_{t=0..n} (CAPEX_t + FOM_t + VOM_t + Fuel_t + CO₂price·EF·Gen_t + Decom_t) / (1+r)^t ] / [ Σ_{t=1..n} Gen_t / (1+r)^t ]",
      "Gen_t = Capacity_kW · CF · 8,760 / 1000 · (1 − degradation)^(t−1)   [MWh]",
      "CRF(r,n) = r(1+r)^n / ((1+r)^n − 1)   (capital recovery factor; equivalent annuity form)",
    ],
    standards: [
      std(
        "OECD-NEA/EPRI, The Costs of Generating Electricity 2025",
        "https://www.oecd-nea.org/jcms/pl_121713/the-costs-of-generating-electricity-2025",
        "10th edition; 23 technologies, 21 countries; LCOE definition and median overnight costs used as defaults/golden ranges (DOI 10.82155/gg37-nc83).",
      ),
      std(
        "IRENA, Renewable Power Generation Costs 2024",
        "https://www.irena.org/Digital-Report/Renewable-Power-Generation-Costs-in-2024",
        "Global weighted-average defaults: solar PV TIC 691 USD/kW, CF 17.4%, LCOE 0.043 USD/kWh; onshore wind 1,041 / 34% / 0.034; offshore 2,852 / 42% / 0.079; CSP 3,677 / 41% / 0.092.",
      ),
      std("NREL ATB 2024", "https://atb.nrel.gov/electricity/2024", "LCOE convention LCOE = (FCR·CAPEX+FOM)/(CF·8760) + VOM + Fuel − PTC."),
    ],
    example: {
      setup: "Utility solar PV, 10 MW, IRENA 2024 defaults: CAPEX 691 USD/kW, CF 0.174, fixed O&M 15 USD/kW/yr, degradation 0.5%/yr, life 25 yrs, discount 7%.",
      steps: [
        "CAPEX = 691 × 10,000 kW = 6.91M USD at t=0.",
        "Year-1 generation = 10,000 × 0.174 × 8.76 = 15,242 MWh.",
        "Annualised capital = CRF(7%,25)=0.0858 × 691 = 59.3 USD/kW/yr; + fixed O&M 15 → 74.3 USD/kW/yr.",
        "LCOE ≈ 74.3 / 1.524 MWh per kW ≈ 48.7 USD/MWh (engine), before degradation timing refinements.",
      ],
      result:
        "Engine: 48.7 USD/MWh vs IRENA published 2024 weighted average 43 USD/MWh — within 15% (different financing mix). At 5% discount (NEA/EPRI basis) LCOE falls to ≈42 USD/MWh.",
    },
    interpretation: [
      "Compare LCOE only at equal discount rate and carbon price — state both.",
      "LCOE < capture price does not guarantee profit: check VALCOE (value timing) and Finance NPV.",
      "For thermal plants, decompose LCOE into capital / fuel / carbon shares before judging competitiveness.",
    ],
    limitations: [
      "SCREENING metric: the LCOE shown in the registry tables is pre-tax and pre-financing (indicative). For a post-tax levered (bankable) LCOE use the Finance cash-flow engine (equity-NPV-zero price) — OECD-NEA/EPRI 2025 NOAK nuclear band test: screening 84.8, bankable ≈85.5 at 7% vs published median 81 (range 56–87) USD/MWh.",
      "Excludes transmission, distribution, balancing/integration system costs and externalities beyond a CO₂ price — use VALCOE/Firm/Social LCOE for those.",
      "Capacity factor is a single annual average; hourly shape matters for value (Dispatch module).",
      "Defaults are global medians — always localise CAPEX/CF for investment decisions.",
    ],
  },

  {
    slug: "valcoe",
    title: "VALCOE — Value-Adjusted LCOE",
    module: "5.1 Core Valuation",
    category: "Core valuation",
    purpose:
      "VALCOE adjusts LCOE for the system value of a technology: electricity produced at valuable times (energy value), dependable capacity at peak (capacity value), and ability to follow net load / provide flexibility. A technology whose VALCOE exceeds its LCOE is, system-wide, more expensive than its plant cost suggests — and vice versa.",
    inputs: [
      {
        name: "Capture energy value of technology (E_x)",
        unit: "USD/MWh",
        def: "55",
        required: true,
        desc: "Generation-weighted price the technology actually earns (solar earns less than baseload average due to midday cannibalisation).",
      },
      { name: "System average energy value (E_sys)", unit: "USD/MWh", def: "70", required: true, desc: "System-average (time-weighted) wholesale price." },
      {
        name: "Capacity credit of technology",
        unit: "0–1",
        def: "per-technology registry",
        required: false,
        desc: "Share of nameplate counted as firm at peak (ELCC-type): solar ≈0.10, wind 0.15–0.30, hydro 0.60, thermal/nuclear ≈0.95.",
      },
      { name: "Capacity price", unit: "USD/kW-yr", def: "50", required: true, desc: "Annual payment for firm capacity (capacity market / scarcity pricing)." },
      {
        name: "Flexibility index (technology & system)",
        unit: "0–1",
        def: "registry / 0.6",
        required: false,
        desc: "Registry flexibility score scaled by a flexibility value that grows with variable-renewable share.",
      },
      {
        name: "Renewable share of system",
        unit: "0–1",
        def: "0.30",
        required: false,
        desc: "Drives the flexibility-value base, capped at peaking-plant fixed-cost recovery.",
      },
    ],
    formulas: [
      "VALCOE_x = LCOE_x + (E_sys − E_x) + (C_sys − C_x) + (F_sys − F_x)",
      "Capacity value (USD/MWh) = capacity_credit × capacity_price / (CF × 8.76)",
      "Flexibility base = renewable_share × CRF(r, peaker life) × peaker CAPEX / (peaker CF × 8.76), capped by construction",
    ],
    standards: [
      std(
        "IEA VALCOE methodology",
        "https://www.iea.org/reports/projected-costs-of-generating-electricity-2020",
        "Introduced in Projected Costs 2020 (IEA/OECD-NEA); adjustments requires hourly market modelling — EEFA exposes them as explicit inputs.",
      ),
    ],
    example: {
      setup:
        "Solar PV (LCOE 48.7): capture price 55 vs system 70; capacity credit 0.10 vs system 0.50 at 50 USD/kW-yr; flexibility 0.2 vs 0.6 at 30% renewable share.",
      steps: [
        "Energy adjustment = 70 − 55 = +15.0 USD/MWh.",
        "Capacity value_x = 0.10×50/1.524 = 3.3; capacity_sys = 0.50×50/1.524 = 16.4 → adjustment +13.1.",
        "Flexibility base ≈ 0.3 × CRF(7%,25)×800/(0.15×8.76) ≈ 15.7; F_x=3.1, F_sys=9.4 → +6.3.",
      ],
      result:
        "VALCOE ≈ 48.7 + 15.0 + 13.1 + 6.3 ≈ 83 USD/MWh — solar's system cost at 30% VRE penetration is far above its plant LCOE. Adding storage (Firm LCOE module) closes much of the gap.",
    },
    interpretation: [
      "VALCOE > LCOE: the technology imposes value/system costs (typical for unstored solar/wind at high penetration).",
      "VALCOE < LCOE: the technology provides above-average system services (hydro, storage, peaking capacity).",
      "Watch double-counting between capacity and flexibility adjustments (IEA literature warning).",
    ],
    limitations: [
      "Value inputs need hourly market data; defaults are indicative teaching values.",
      "Static snapshot: values change with penetration — re-run at your target share.",
      "Not a substitute for full system optimisation (PyPSA-class models).",
    ],
  },

  {
    slug: "firm-lcos",
    title: "Firm LCOE & LCOS (Storage)",
    module: "5.1 Core Valuation",
    category: "Core valuation",
    purpose:
      "Firm LCOE prices a variable plant made dependable: base LCOE + annualised storage + overbuild, minus complementarity benefits (e.g. wind-solar-hydro smoothing). LCOS prices storage itself per MWh discharged, including the cost of charging energy grossed up by losses.",
    inputs: [
      {
        name: "Storage CAPEX",
        unit: "USD/kW (firm) / USD/kWh (LCOS)",
        def: "1,169 / 300",
        required: false,
        desc: "NEA/EPRI 2025 4-h battery median ≈1,169 USD/kW; energy-capacity cost for LCOS ≈300 USD/kWh.",
      },
      { name: "Overbuild factor", unit: "×", def: "1.20", required: false, desc: "Extra nameplate per unit of firm output (1.2 = +20%)." },
      { name: "Complementarity benefit", unit: "fraction", def: "0.10", required: false, desc: "Output smoothing benefit of combining resources/sites." },
      {
        name: "Cycles / depth of discharge / RTE",
        unit: "/yr · 0–1 · 0–1",
        def: "300 · 0.9 · 0.88",
        required: false,
        desc: "Utilisation drives LCOS more than CAPEX once cycling is high.",
      },
      { name: "Charging price", unit: "USD/MWh", def: "40", required: false, desc: "Opportunity cost of charging energy (own solar surplus or grid price)." },
    ],
    formulas: [
      "Firm LCOE = LCOE·overbuild_factor + CRF(r, storage life)·storage CAPEX/(CF·8.76) − complementarity·LCOE",
      "LCOS = [CRF·CAPEX_kWh + FOM_kWh] / (cycles·DoD/1000) + P_charge/η_rt + VOM   [USD/MWh discharged]",
    ],
    standards: [
      std(
        "OECD-NEA/EPRI 2025 storage chapter",
        "https://www.oecd-nea.org/jcms/pl_121713/the-costs-of-generating-electricity-2025",
        "Battery (4 h) median overnight 1,169 USD/kW, LCOS-type reporting.",
      ),
      std(
        "NREL ATB 2024 (storage)",
        "https://atb.nrel.gov/electricity/2024/utility-scale_battery_storage",
        "Durations 2–10 h, ~1 cycle/day assumption, energy+power cost split.",
      ),
    ],
    example: {
      setup: "Battery LCOS: 300 USD/kWh, FOM 2 USD/kWh-yr, 300 cycles/yr, DoD 0.9, η 0.88, charging 40 USD/MWh, 15 yrs, 7%.",
      steps: [
        "Discharged per kWh-yr = 300×0.9/1000 = 0.27 MWh.",
        "Annualised fixed = CRF(7%,15)×300 + 2 = 32.9+2 = 34.9 USD/kWh-yr → 129 USD/MWh.",
        "Charging = 40/0.88 = 45.5 USD/MWh.",
      ],
      result: "LCOS ≈ 129 + 45 + 1 (VOM) ≈ 176 USD/MWh discharged. At 600 cycles/yr the fixed part halves (≈65) → LCOS ≈ 112 USD/MWh — utilisation is king.",
    },
    interpretation: [
      "Compare LCOS with the price spread (peak − off-peak÷η) the battery actually captures.",
      "Firm LCOE vs VALCOE-gap: firming is worthwhile when firming cost < VALCOE penalty.",
      "Storage degradation/augmentation reduces cycles over life — sensitivity-test cycles.",
    ],
    limitations: [
      "Greedy/idealised cycling in LCOS; real revenue stacking (energy+capacity+ancillary) needs dispatch modelling.",
      "Charging price is endogenous at scale (own price impact).",
    ],
  },

  {
    slug: "savings",
    title: "Energy-Carrier Savings",
    module: "5.2 Energy-Carrier Savings",
    category: "Savings & cash flow",
    purpose:
      "Quantifies, per carrier (water, electricity, gas, heat, cooling), how much consumption a project saves versus a defined baseline — in physical units AND money — and feeds the monetised saving into project cash flow (Finance module). Units are carrier-specific and follow the top-bar carrier selection.",
    inputs: [
      {
        name: "Baseline consumption (per carrier)",
        unit: "MWh/yr · GJ/yr · MWh_th/yr · Sm³/yr · m³/yr",
        def: "10k · 20k · 5k · 30k · 50k",
        required: true,
        desc: "Without-project consumption at the agreed boundary (metered year, normalised for weather/production).",
      },
      {
        name: "Project consumption",
        unit: "same as baseline",
        def: "70% of baseline (preset)",
        required: true,
        desc: "With-project consumption on the SAME boundary and normalisation.",
      },
      {
        name: "Unit price",
        unit: "USD/MWh · USD/GJ · USD/MWh_th · USD/Sm³ · USD/m³",
        def: "80 · 18 · 55 · 0.45 · 1.8",
        required: true,
        desc: "Avoided marginal price (energy + variable network charges), not average bill price.",
      },
    ],
    formulas: [
      "Qty saved_c = Baseline_c − Project_c",
      "Money saved_c = Qty saved_c × Price_c",
      "Total = Σ_c Money saved_c  →  added to project revenue in every operating year (with escalation in Finance)",
    ],
    standards: [
      std("EN 17463:2021 VALERI", "https://www.din17463.de/en/", "Baseline vs project-state separation is mandatory; only real payment flows enter NPV."),
      std("ISO/TS 14076:2025", "https://www.iso.org/standard/61119.html", "Functional unit & reference flow documentation for the savings claim."),
    ],
    example: {
      setup: "Audit preset: electricity 10,000 → 7,000 MWh/yr @ 80 USD/MWh; water 50,000 → 42,000 m³/yr @ 1.8 USD/m³; heat 20,000 → 16,000 GJ/yr @ 18 USD/GJ.",
      steps: ["Electricity: 3,000 MWh × 80 = 240,000 USD/yr.", "Water: 8,000 m³ × 1.8 = 14,400 USD/yr.", "Heat: 4,000 GJ × 18 = 72,000 USD/yr."],
      result:
        "Carrier savings total ≈ 326 kUSD/yr before gas/cooling lines — material vs a 6.9M USD solar CAPEX (simple payback contribution ≈ 21 yrs from savings alone; combined with generation revenue in Finance it is strongly positive).",
    },
    interpretation: [
      "Negative saving = project ADDS consumption (e.g. water for evaporative cooling) — report it, don't hide it.",
      "% saved is boundary-sensitive: state the baseline year and normalisation.",
      "Escalate prices in Finance (revenue escalation) — savings are revenue there.",
    ],
    limitations: [
      "Behavioural rebound (usage creep) not modelled.",
      "Prices are marginal avoided costs; fixed charges/tariff restructuring sit outside this module.",
    ],
  },

  {
    slug: "carbon",
    title: "Carbon Module — CCP Credits, MRV & CBDC Settlement",
    module: "5.3 Carbon & Climate",
    category: "Carbon & digital settlement",
    purpose:
      "Computes net, creditable tCO₂e (reductions or removals) with additionality, uncertainty deduction and buffer pool; enforces ICVCM Core Carbon Principles — ONLY CCP-approved methodologies (Verra VCS, Gold Standard, etc.) and, for DACCU/nature-based removals, DIRECT MEASUREMENT. Then models MRV stages and a BIS-Genesis-style tokenised delivery-vs-payment settlement in a (simulated) CBDC balance with a hash-chained ledger.",
    inputs: [
      { name: "Generation", unit: "MWh/yr", def: "100,000", required: true, desc: "Metered/forecast output; for removals, measured tonnes captured instead." },
      {
        name: "Baseline / project emission factors",
        unit: "tCO₂/MWh",
        def: "0.23 grid / 0 (renewable)",
        required: true,
        desc: "Presets: EU grid 0.23, gas CCGT 0.37, coal 0.85, oil 0.65.",
      },
      {
        name: "Methodology",
        unit: "registry key",
        def: "VMR0017",
        required: true,
        desc: "Must be ICVCM CCP-approved (engine allow-list). Non-CCP keys are rejected with 422.",
      },
      {
        name: "Credit type",
        unit: "reduction · daccu · nature-based · removal",
        def: "reduction",
        required: true,
        desc: "DACCU/nature-based/removal types REQUIRE direct measurement (Verra/Gold Standard integrity rules).",
      },
      {
        name: "Additionality",
        unit: "boolean",
        def: "Yes",
        required: true,
        desc: "Investment/barrier/common-practice test: credits only if carbon revenue is decisive.",
      },
      {
        name: "Uncertainty deduction",
        unit: "%",
        def: "10%",
        required: true,
        desc: "Conservative deduction from gross. Deduction is capped at the registry cap (default 30%): inputs above the cap are capped WITH a recorded warning (methodology-specific caps in docs/carbon/methodologies.yaml).",
      },
      {
        name: "Buffer pool",
        unit: "%",
        def: "5%",
        required: true,
        desc: "Reversal-risk withholding as a fraction (0.05 = 5%). Methodology-specific buffers from docs/carbon/methodologies.yaml when transcribed; otherwise the documented EEFA default of 5% applies with a warning.",
      },
      {
        name: "Carbon price & CBDC balance",
        unit: "USD/t · USD",
        def: "25 · 5,000,000",
        required: false,
        desc: "For revenue estimate and simulated DvP settlement sufficiency.",
      },
    ],
    formulas: [
      "Gross = Generation·(EF_base − EF_proj) − Leakage (+ removals − captured/storage losses)",
      "Net credits = Gross·(1 − uncertainty%)·(1 − buffer%)  if additional & CCP-approved & (direct measurement where required), else rejected/zero",
      "Carbon revenue = Net credits × price − issuance/verification costs (Finance: carbon_credits_t_per_year × carbon_price)",
    ],
    standards: [
      std(
        "ICVCM Core Carbon Principles & Assessment Framework",
        "https://icvcm.org",
        "Two-tick labelling: CCP-Eligible programme + CCP-Approved methodology; additional, permanent, robustly quantified, independently verified, no double counting.",
      ),
      std(
        "Verra VCS v5 (CCP-Eligible, 2026)",
        "https://verra.org/verra-announces-ccp-eligible-status-of-vcs-version-5/",
        "Approved methodologies incl. VMR0017 (grid renewables), VM0047 ARR, VM0044 biochar, ACM0008, VM0052.",
      ),
      std("Gold Standard", "https://www.goldstandard.org", "CCP-approved clean-cooking and JUST generator-replacement methodologies (2026)."),
      std(
        "BIS Project Genesis 2.0 (2022)",
        "https://www.bis.org/publications/genesis-20-smart-contract-based-carbon-credits-attached-green-bonds.pdf",
        "Tokenised green bonds + Mitigation Outcome Interests; smart-contract DvP; IoT-sourced MRV transparency.",
      ),
    ],
    example: {
      setup: "100,000 MWh/yr solar displacing EU grid (0.23 t/MWh), project EF 0, VMR0017, additional, uncertainty 10%, buffer 5%, price 25 USD/t.",
      steps: [
        "Gross = 100,000 × 0.23 = 23,000 tCO₂e.",
        "After uncertainty: 23,000 × 0.90 = 20,700.",
        "After buffer: × 0.95 = 19,665 net credits.",
        "Revenue = 19,665 × 25 ≈ 491,600 USD/yr.",
      ],
      result:
        "19,665 tCO₂e/yr creditable (≈492 kUSD/yr at 25 USD/t) — feed into Finance as carbon_credits_t_per_year. Switching methodology to a non-CCP key or removal_type=nature-based without direct measurement → validation error (422) by design.",
    },
    interpretation: [
      "Net < gross is CORRECT behaviour: deductions are the price of integrity.",
      "Revenue is only bankable with a CCP label, registration and verification — MRV stage tracker shows where you are.",
      "CBDC panel settles atomically only if buyer balance ≥ credits×price+fee; ledger hashes chain each step.",
    ],
    limitations: [
      "Settlement/MRV are SIMULATIONS — no real registry issuance, blockchain or CBDC is executed.",
      "T/SZFCC 013-2025 (Chinese CBDC green-finance guideline) could not be verified from a primary public source during research — flagged pending, BIS Genesis pattern used instead.",
      "Methodology allow-list reflects approvals at build date; check ICVCM for current status before issuance.",
    ],
  },

  {
    slug: "finance",
    title: "Finance & Investment Appraisal (NPV · DSCR · LLCR)",
    module: "5.4 Finance / 5.5 KPIs",
    category: "Finance & investment",
    purpose:
      "Full project cash-flow model per EN 17463 VALERI: NPV at the WACC-based calculation rate is the primary criterion (NPV>0), supported by IRR, MIRR, payback/discounted payback, benefit-cost ratio and ROIC; project-finance debt (annuity or DSCR-sculpted) with annual/minimum DSCR and LLCR; tax (linear/declining depreciation), ITC/PTC, separate revenue/cost inflation, working capital, salvage, and carbon/savings revenues.",
    inputs: [
      {
        name: "Capacity / CAPEX / CF / price",
        unit: "kW · USD/kW · 0–1 · USD/MWh",
        def: "10,000 · 691 · 0.174 · 80",
        required: true,
        desc: "From selected technology registry; price unit follows carrier for non-electricity revenue framing (electricity priced separately).",
      },
      {
        name: "Discount rate (WACC)",
        unit: "/yr",
        def: "0.07",
        required: true,
        desc: "VALERI calculation rate. WACC = w_d·r_d·(1−τ)+w_e·r_e; r_e via CAPM: r_f + β·ERP (+ country premium).",
      },
      {
        name: "Debt fraction / rate / tenor",
        unit: "0–1 · /yr · yrs",
        def: "0.6 · 0.05 · 15",
        required: false,
        desc: "Leverage and pricing; variable-rate escalation supported via API (debt_rate_escalation).",
      },
      {
        name: "Debt structure",
        unit: "annuity | sculpted",
        def: "annuity",
        required: false,
        desc: "Sculpted: loan SIZED so service = CFADS/target DSCR amortises exactly over tenor (engine PV-sizes debt on after-tax CFADS).",
      },
      { name: "Target DSCR (sculpted only)", unit: "×", def: "1.30", required: false, desc: "Coverage covenant the sculpting locks in each year." },
      {
        name: "Tax rate / depreciation",
        unit: "/yr · linear|declining",
        def: "0.25 · linear",
        required: true,
        desc: "Declining-balance requires a rate; asset fully depreciated by end of life. Loss-making years create a tax-loss carryforward ledger (configurable expiry years + utilisation cap; default indefinite — set tax_jurisdiction/expiry per country). Optional Phase-A inputs via API: construction period + capitalised IDC, DSRA/MRA, commitment fees, insurance/land/contract O&M, PPA vs merchant curves, curtailment/availability, capacity & ancillary revenue, VAT, withholding tax, multi-currency FX, sub-annual periods, mid-year convention, multi-tranche/floating debt, DSCR covenants + equity cure, asset-sale recapture, distinct decommissioning outflow.",
      },
      {
        name: "ITC / PTC",
        unit: "fraction · USD/MWh",
        def: "0 · 0",
        required: false,
        desc: "Investment credit (% CAPEX, upfront) / production credit (first 10 years).",
      },
      {
        name: "Revenue & cost escalation",
        unit: "/yr",
        def: "0.02 · 0.02",
        required: false,
        desc: "Separate inflation for revenues vs costs/fuel (§5.4 multi-currency/inflation modelling; FX conversion is a registry extension).",
      },
      { name: "Working capital", unit: "fraction of revenue", def: "0.05", required: false, desc: "Receivables float; recovered at end of life." },
      {
        name: "Carbon credits & price",
        unit: "t/yr · USD/t",
        def: "0 · 25",
        required: false,
        desc: "From Carbon module net credits — integrated into CFADS/NPV/VALCOE.",
      },
      { name: "Salvage value", unit: "fraction of CAPEX", def: "0", required: false, desc: "Terminal/residual value at end of life." },
    ],
    formulas: [
      "NPV = Σ_t CF_t/(1+r)^t  (project CF: EBITDA − tax − ΔWC − CAPEX + salvage; equity CF after debt service)",
      "IRR: rate solving NPV=0 (bisection) · MIRR: FV(positive CF @ reinvestment) vs PV(negative CF @ finance rate)",
      "CFADS = EBITDA − taxes paid (income tax on EBT after interest & withholding cost, + withholding tax) − ΔWC − ΔReserves (only CFADS definition — sculpting and DSCR both use it; sculpting iterates to a fixed point) · DSCR_t = CFADS_t / debt service_t",
      "LLCR_t = PV_{debt rate}(CFADS over remaining loan life) / debt outstanding_t",
      "B/C = PV(inflows)/PV(outflows) · ROIC = avg NOPAT / invested capital",
    ],
    standards: [
      std(
        "EN 17463:2021 (VALERI)",
        "https://www.din17463.de/en/",
        "NPV primary criterion at imputed (WACC) rate; baseline/project separation; mandatory scenarios + sensitivity; only real payment flows.",
      ),
      std(
        "OECD-NEA/EPRI 2025",
        "https://www.oecd-nea.org/jcms/pl_121713/the-costs-of-generating-electricity-2025",
        "Discount-rate and carbon-price assumptions documented as report inputs.",
      ),
    ],
    example: {
      setup: "Solar 10 MW @ 80 USD/MWh, CAPEX 6.91M USD, 60% debt @5%/15yr annuity, tax 25%, discount 7%.",
      steps: [
        "Year-1 revenue ≈ 15,242 MWh × 80 ≈ 1.22M USD; EBITDA ≈ revenue − fixed O&M (150k) ≈ 1.07M.",
        "Debt 4.15M USD, annuity service ≈ 400k/yr → DSCR₁ ≈ 2.3x (pre-tax CFADS basis) falling as tax applies.",
        "Engine NPV>0, equity IRR > project IRR (leverage), min DSCR comfortably >1.2x at these inputs.",
      ],
      result:
        "Use the Finance page live table: sculpt debt at target 1.30x to maximise leverage while holding min DSCR = target every year (verified by test). Cut price to 55 USD/MWh (Scenarios preset) to see NPV/DSCR stress.",
    },
    interpretation: [
      "NPV>0 at WACC = creates value (VALERI accept); IRR>WACC corroborates for conventional flows.",
      "Min DSCR <1.20x = bankability warning: sculpt, add equity, or extend tenor.",
      "LLCR ≥1.2–1.3x at close indicates refinancing headroom over loan life.",
      "Disconnected payback ignores post-payback value — never decide on payback alone.",
    ],
    limitations: [
      "Tax-loss carry-forward and interest shields are simplified (tax floored at 0, no loss bank in engine v1).",
      "Construction-period interest/drawdown profile is annualised at t=0 CAPEX.",
      "Multi-currency FX and green-bond/guarantee pricing are API/registry extensions (inputs reserve fields).",
    ],
  },

  {
    slug: "proforma",
    title: "Pro-Forma Statements",
    module: "5.8 Pro-Forma",
    category: "Finance & investment",
    purpose:
      "Year-by-year projected income statement, cash-flow statement and balance sheet generated from the Finance model, with an explicit balance check (assets − (debt+equity+retained earnings) ≈ 0). Scenario effects on capital structure, tax and incentives are compared in Scenarios.",
    inputs: [
      {
        name: "Finance inputs (all)",
        unit: "see Finance",
        def: "shared model",
        required: true,
        desc: "Statements are a presentation of the same cash-flow engine — change assumptions in Finance, read statements here.",
      },
    ],
    formulas: [
      "Net income = (EBITDA − Depreciation − Interest)·(1−τ floored)",
      "ΔCash = Net income + Depreciation − ΔWC − Principal repaid",
      "Balance: PP&E_book + Cash + WC_asset = Debt + Equity₀ + Σ Net income  ⇒ check ≈ 0",
    ],
    standards: [
      std("EN 17463:2021 VALERI", "https://www.din17463.de/en/", "Cash-flow-based appraisal documentation."),
      std(
        "IFRS presentation (IAS 1 principles)",
        "https://www.ifrs.org/issued-standards/list-of-standards",
        "Statement structure follows IFRS presentation logic; PPA disclosures in Reports module.",
      ),
    ],
    example: {
      setup: "Solar 10 MW base case (Finance defaults).",
      steps: [
        "Income: revenue 1.22M, dep 276k (6.91M/25), EBIT ≈ 0.79M, interest Y1 ≈ 207k → NI ≈ 0.44M after 25% tax.",
        "Balance Y25: PP&E 0 + cash + WC(0 after recovery) vs debt 0 + equity₀ + ΣNI.",
      ],
      result: "Engine balance check = 0.00 USD (asserted in tests, tolerance 2 USD) — the three statements articulate exactly.",
    },
    interpretation: [
      "Read NI for profitability, CFADS-based rows for debt capacity, BS for leverage trajectory.",
      "Cash at end of life includes WC recovery — asset line drops to 0 in final year by construction.",
    ],
    limitations: ["Annual granularity; no intra-year seasonality or dividend policy.", "Receivables/payables collapsed into a single WC % of revenue."],
  },

  {
    slug: "environmental",
    title: "Environmental, LCA & Social LCOE",
    module: "5.9 Environmental",
    category: "Savings & environment",
    purpose:
      "Screening-level lifecycle assessment per technology: global-warming potential (GWP), water footprint, energy payback time (EPBT), and Social LCOE = financial LCOE + monetised externalities (carbon at the social cost of carbon + water at its price).",
    inputs: [
      { name: "Capacity", unit: "kW", def: "10,000", required: true, desc: "Scales lifetime totals; per-MWh intensities are capacity-independent." },
      {
        name: "Social cost of carbon",
        unit: "USD/tCO₂e",
        def: "50",
        required: true,
        desc: "Damage cost for externality pricing (distinct from market carbon price in LCOE).",
      },
      { name: "Water price", unit: "USD/m³", def: "0.5", required: false, desc: "Scarcity value of consumptive water use." },
      { name: "Embodied energy", unit: "MWh/kW", def: "1.2", required: false, desc: "Manufacturing+construction energy per kW built (drives EPBT)." },
    ],
    formulas: [
      "Lifetime GWP = Σ Gen · GWP_intensity (kg/MWh)/1000",
      "External (USD/MWh) = GWP_t/MWh·SCC + Water_m3/MWh·price_water",
      "Social LCOE = LCOE + External",
      "EPBT = Embodied_MWh_total / Year-1 generation",
    ],
    standards: [
      std("ISO/TS 14076:2025 (eTEA)", "https://www.iso.org/standard/61119.html", "Combines TEA+LCA; documentation of boundaries/assumptions in reports."),
      std("ISO 14040/14044", "https://www.iso.org/standard/37456.html", "LCA principles: goal/scope, inventory, impact assessment."),
    ],
    example: {
      setup: "Solar 10 MW: GWP 45 kg/MWh, water 0.02 m³/MWh, SCC 50 USD/t, water 0.5 USD/m³, LCOE 48.7.",
      steps: ["External = 0.045×50 + 0.02×0.5 = 2.25 + 0.01 ≈ 2.26 USD/MWh.", "Social LCOE ≈ 51.0 USD/MWh.", "EPBT = 1.2×10,000 / 15,242 ≈ 0.8 yrs."],
      result:
        "Coal by contrast: GWP ≈950 kg/MWh → external ≈47.5+ USD/MWh before water — Social LCOE ranking flips decisively. Mostly-clean technologies pay <15% social adder; fossil >50%.",
    },
    interpretation: [
      "Use Social LCOE for policy ranking; financial LCOE for investor pricing — report both.",
      "EPBT << life = energy-positive over life; compare technologies only with like-for-like embodied data.",
    ],
    limitations: [
      "Screening intensities from literature defaults, not site-specific LCA inventories.",
      "SCC/water price are normative choices — sensitivity-test them (Risk module).",
    ],
  },

  {
    slug: "risk",
    title: "Sensitivity, Monte Carlo & VaR/CVaR",
    module: "5.6 Quantitative Risk",
    category: "Risk & scenarios",
    purpose:
      "EN 17463-mandatory sensitivity (one-way tornado, multi-way via API), seeded Monte Carlo over distributions for CAPEX/CF/price (normal/triangular/uniform/lognormal), and downside metrics (VaR95/CVaR95 on NPV). Identical seed ⇒ identical results (auditability).",
    inputs: [
      {
        name: "Parameters & swing",
        unit: "%",
        def: "±20%",
        required: true,
        desc: "Tornado toggles: CAPEX, price, CF, fixed O&M, discount, fuel. Swing applied symmetrically around base.",
      },
      {
        name: "Simulations & seed",
        unit: "count · int",
        def: "1,000 · 42",
        required: false,
        desc: "More draws tighten percentiles; seed fixes reproducibility.",
      },
      {
        name: "Distribution σ (CF / price / CAPEX)",
        unit: "abs · USD/MWh · %",
        def: "0.03 · 12 · 10%",
        required: false,
        desc: "Means default to registry/base values; bounds clip draws to physical ranges.",
      },
    ],
    formulas: [
      "Tornado swing_p = |NPV(+Δp) − NPV(−Δp)|, sorted descending",
      "VaR95 = −P5(NPV) · CVaR95 = −E[NPV | NPV ≤ P5]",
      "P(NPV>0) = share of draws with positive NPV",
    ],
    standards: [
      std("EN 17463:2021", "https://www.din17463.de/en/", "Mandatory sensitivity on essential parameters + 3 scenarios (best/most-likely/worst)."),
      std("ISO/TS 14076:2025 Clause 6.6", "https://www.iso.org/standard/61119.html", "Sensitivity analysis within eTEA."),
    ],
    example: {
      setup: "Wind 50 MW @ 65 USD/MWh base NPV from Finance; vary CAPEX ±20%, price ±20%.",
      steps: [
        "Tornado sorts by |NPV swing|: power price and CAPEX dominate thermal/renewable cases respectively.",
        "Monte Carlo (σ_CF 0.03, σ_price 12, σ_CAPEX 10%, n=1000, seed 42): median/P5/P95 reported with P(NPV>0).",
      ],
      result:
        "If P5(NPV) < 0 while median > 0, the project is a good bet with a fat left tail — price VaR95/CVaR95 into contingency/equity buffer, or hedge price (PPA) and re-run.",
    },
    interpretation: [
      "Tornado top-3 = where due-diligence effort belongs.",
      "CVaR95 > VaR95 always (expected loss given breach); compare against liquidity reserves.",
      "Never quote a single-point NPV without its P5–P95 band to decision-makers.",
    ],
    limitations: [
      "Correlated sampling is supported via the API (Gaussian copula correlations); the page form uses independent draws. Convergence diagnostics (Geweke z, running-mean drift) are returned by the API.",
      "Normal CAPEX/price tails are modelling choices — try triangular/lognormal via API for skewed risks (lognormal requires a positive mean).",
      "VaR/CVaR are signed in loss units on the full distribution; *_loss_magnitude variants clamp at zero when even the tail is a gain.",
    ],
  },

  {
    slug: "rov",
    title: "Real Options Valuation (ENPV)",
    module: "5.7 Real Options",
    category: "Risk & scenarios",
    purpose:
      "Values managerial flexibility (defer, expand, contract, abandon) with decision/chance/terminal trees evaluated by backward induction. Expanded NPV (ENPV) — the optimised tree value — is the decision-grade output; the option premium (ENPV − static NPV) prices the flexibility.",
    inputs: [
      {
        name: "Preset option",
        unit: "defer · expand · abandon",
        def: "Defer investment",
        required: true,
        desc: "Decision-branch structure; payoffs editable below.",
      },
      {
        name: "Branch payoffs",
        unit: "USD",
        def: "good 4.0M / bad −1.5M",
        required: true,
        desc: "Terminal values (NPV of that branch) — chance nodes weight by probability.",
      },
      { name: "Probability (favourable)", unit: "0–1", def: "0.5", required: false, desc: "Chance-node weight; complements to 1." },
      { name: "Static NPV & discount rate", unit: "USD · /yr", def: "1.2M · 0.07", required: false, desc: "No-flexibility benchmark and tree discounting." },
    ],
    formulas: [
      "Chance node: Σ p_i · V(child_i) · Decision node: max_i V(child_i) · Terminal: payoff or NPV(branch cashflows)",
      "ENPV = tree value at root · Option premium = ENPV − static NPV (≥0 when flexibility has value)",
    ],
    standards: [
      std("EN 17463:2021 (scenario consistency)", "https://www.din17463.de/en/", "Tree branches must reuse VALERI cash flows, not invent new ones."),
      std(
        "Real-options literature (Dixit–Pindyck)",
        "https://press.princeton.edu/books/hardcover/9780691046956",
        "Investment under uncertainty with irreversibility and optionality.",
      ),
    ],
    example: {
      setup: "Defer: Build now → 50% +4.0M / 50% −1.5M (EMV 1.25M); Wait → 0.8M certain. Static NPV 1.2M (build-now EMV, rounded by user).",
      steps: ["Build branch EMV = 0.5(4.0) + 0.5(−1.5) = 1.25M.", "Decision root = max(1.25M, 0.8M) = 1.25M → build now."],
      result:
        "ENPV 1.25M, premium +50k over static 1.2M. Raise the bad payoff downside to −2.5M: EMV(build)=0.75M < wait 0.8M → optimal choice flips to Wait — flexibility value appears exactly when downside threatens.",
    },
    interpretation: [
      "ENPV ≥ static NPV whenever options are real (exercisable) — a negative premium signals a modelling error.",
      "Report ENPV for management decisions; report static NPV for VALERI compliance — show both.",
    ],
    limitations: [
      "Payoffs are branch NPVs you supply; volatility is compressed into discrete branches.",
      "Single-period presets in UI; multi-period trees via API (nested JSON).",
    ],
  },

  {
    slug: "operations",
    title: "Dispatch, Storage Strategy & Forecasting",
    module: "5.12 Time Series / 5.13 Forecasting",
    category: "System & operations",
    purpose:
      "Hourly (8,760 h) dispatch simulation with technology-specific generation profiles, greedy storage arbitrage, curtailment accounting and DSM peak-shifting; Holt forecasting with 80% intervals for demand/price/generation; Weibull-hazard predictive-maintenance costing by asset age.",
    inputs: [
      {
        name: "Capacity / mean demand",
        unit: "MW",
        def: "100 / 80",
        required: true,
        desc: "Profile shape by technology (solar bell, wind synoptic, hydro seasonal, thermal flat).",
      },
      {
        name: "Storage energy & power, RTE",
        unit: "MWh · MW · 0–1",
        def: "200 · 50 · 0.88",
        required: false,
        desc: "Greedy rules: charge surplus, discharge deficit, √η each leg.",
      },
      { name: "DSM shiftable share", unit: "0–1", def: "0.10", required: false, desc: "Flexible load removed from evening peak window." },
      {
        name: "Historical series & horizon",
        unit: "numbers · periods",
        def: "12 obs · 12",
        required: true,
        desc: "Any evenly-spaced series (monthly MWh, prices); Holt α=0.4, β=0.2 defaults.",
      },
      { name: "Asset age (maintenance)", unit: "years", def: "10", required: false, desc: "Weibull shape 2 / scale 30 yrs; corrective ≈ hazard × 250 USD/kW." },
    ],
    formulas: [
      "Surplus: charge = min(net, P_max, headroom/√η); deficit: discharge = min(−net, P_max, SoC·√η); remainder curtailed/unmet",
      "Holt: level & trend recursion; Forecast_h = level + h·trend; 80% band = ±1.28σ_residual",
      "Weibull hazard h(t) = (k/λ)(t/λ)^(k−1); expected O&M = planned + h(t)·corrective_rate",
    ],
    standards: [
      std("PyPSA / open power-system modelling", "https://github.com/PyPSA/PyPSA", "Registry extension for network-constrained optimisation & OPF (§5.10)."),
      std("Holt (1957); Hyndman ETS taxonomy", "https://otexts.com/fpp3/", "Forecasting principles and practice."),
    ],
    example: {
      setup: "Solar 100 MW, demand mean 80 MW, storage 200 MWh/50 MW, RTE 0.88, DSM 10%.",
      steps: [
        "Profile-implied CF and annual generation come from the 8,760-h simulation (not the registry CF).",
        "Midday surplus charges storage; evening deficit discharges; residual surplus = curtailment.",
      ],
      result:
        "Compare curtailment % with/without storage and DSM: storage value = discharged MWh × captured spread − losses. Feed the profile-implied CF back into LCOE/Finance for consistency.",
    },
    interpretation: [
      "Curtailment >10% = oversized plant or undersized storage/export — resize before FID.",
      "Forecast ±80% band width communicates uncertainty better than the point forecast.",
    ],
    limitations: [
      "Synthetic profiles (seeded), not site-measured series — replace with NASA POWER/PVGIS pulls for bankable work.",
      "Greedy storage ≠ optimal arbitrage; PyPSA extension for LP-optimal operation.",
    ],
  },

  {
    slug: "climate",
    title: "Climate Resilience & Supply Chain",
    module: "5.14 Climate",
    category: "System & operations",
    purpose:
      "IPCC AR6 SSP–RCP stress-testing: scenario multipliers (flood/storm/heat) drive generation losses and O&M uplift; adaptation capex is appraised by PV of avoided losses. Supply-chain delay/price-escalation exposure is netted against liquidated damages.",
    inputs: [
      {
        name: "SSP scenario",
        unit: "SSP1-1.9 … SSP5-8.5",
        def: "SSP2-4.5",
        required: true,
        desc: "AR6 warming by 2081–2100: 1.4 / 1.8 / 2.7 / 3.6 / 4.4 °C (best estimates).",
      },
      { name: "Annual generation & O&M", unit: "MWh/yr · USD/yr", def: "from registry", required: true, desc: "Exposure base the multipliers act on." },
      {
        name: "Adaptation cost & loss reduction",
        unit: "USD · %",
        def: "500k · 50%",
        required: false,
        desc: "One-off resilience investment and the share of losses it removes.",
      },
      {
        name: "Delay months / revenue at risk / LDs",
        unit: "mo · USD/mo",
        def: "6 · 120k · 20k",
        required: false,
        desc: "Supply-chain exposure net of liquidated damages protection.",
      },
    ],
    formulas: [
      "Annual loss value = Gen_loss_MWh × 70 USD/MWh + Opex × uplift% (PV over life at discount rate)",
      "Adaptation benefit PV = PV(loss) − PV(adapted loss) − adaptation cost (>0 ⇒ pays)",
    ],
    standards: [
      std("IPCC AR6 SSP–RCP scenarios", "https://www.ipcc.ch/report/ar6/", "SSP1-1.9 … SSP5-8.5; warming ranges and narratives."),
      std("ISO/TS 14076 Clause 6.7", "https://www.iso.org/standard/61119.html", "Interpretation/comparison of eTEA results under uncertainty."),
    ],
    example: {
      setup: "Wind plant, 150 GWh/yr, O&M 250k USD/yr, SSP2-4.5 (gen loss 4%, opex uplift 5%), adaptation 500k USD removing 50% of generation loss.",
      steps: [
        "Loss = 6,000 MWh×70 + 12,500 = 432.5k USD/yr → PV(25y,7%) ≈ 5.04M USD.",
        "Adapted loss halves the generation part → benefit PV ≈ PV(210k/yr) − 500k.",
      ],
      result:
        "Adaptation benefit is strongly positive at these inputs (≈ +1.9M USD) — resilience capex is easily justified under mid scenarios; under SSP1-1.9 it may not be. Report both.",
    },
    interpretation: [
      "Quote losses per scenario, never a single 'climate number'.",
      "Local-content share reduces escalation/delay exposure for imported components — model it as a scenario in Scenarios.",
    ],
    limitations: [
      "High-level multipliers, not site hydrology/engineering fragility curves.",
      "Hazard losses valued at flat 70 USD/MWh; refine with capture prices.",
    ],
  },

  {
    slug: "decision",
    title: "MCDA & Portfolio Optimisation",
    module: "5.11 Policy & Decision-Making",
    category: "System & operations",
    purpose:
      "Multi-criteria decision analysis (weighted-sum over economic/environmental/social/technical scores 0–100) for ranking alternatives, and exact budget-constrained portfolio selection (brute-force ≤20 projects; greedy NPV/CAPEX beyond) maximising total NPV.",
    inputs: [
      {
        name: "Criteria scores per alternative",
        unit: "0–100",
        def: "editable table",
        required: true,
        desc: "Score each alternative on Economic/Environmental/Social/Technical criteria.",
      },
      {
        name: "Criteria weights",
        unit: "any positive",
        def: "0.40/0.25/0.15/0.20",
        required: true,
        desc: "Auto-normalised to sum 1. Weight elicitation is a governance decision — record it.",
      },
      {
        name: "Project NPV & CAPEX; budget",
        unit: "USD",
        def: "editable table",
        required: true,
        desc: "Portfolio candidates with Finance-module NPVs; budget = capital constraint.",
      },
    ],
    formulas: ["Score_alt = Σ w_c · score_{alt,c} / Σ w_c", "Portfolio: max Σ NPV_i·x_i s.t. Σ CAPEX_i·x_i ≤ Budget, x∈{0,1} (exact enumeration ≤2^20)"],
    standards: [
      std("MCDA weighted-sum practice", "https://www.eur-op.eu/en/publications", "Transparent preference modelling; weights documented per ISO/TS 14076."),
    ],
    example: {
      setup: "Selected tech scores (80/85/70/75) vs Alternative A (65/90/80/60) at weights 0.4/0.25/0.15/0.2.",
      steps: [
        "Selected: 32+21.25+10.5+15 = 78.8. A: 26+22.5+12+12 = 72.5.",
        "Portfolio: budget 9M; plant 6.9M NPV 4.2M + storage 1.8M NPV 0.9M = 8.7M ≤ budget.",
      ],
      result: "Selected technology wins MCDA (78.8) and the exact portfolio picks plant+storage (NPV 5.1M) over any other feasible subset.",
    },
    interpretation: [
      "MCDA ranks preferences — it does not create value; always pair with NPV.",
      "If ranking flips when weights move ±10pp, report the instability (run Sensitivity-style checks).",
    ],
    limitations: [
      "Linear weighted-sum assumes criteria independence and full compensability.",
      "Portfolio ignores correlations/diversification benefits in v1.",
    ],
  },

  {
    slug: "data",
    title: "Data Connectors (NASA POWER · PVGIS · MERRA-2) & GIS",
    module: "5.15 / 5.16",
    category: "Data & GIS",
    purpose:
      "Generates ready-to-call public API endpoints for site irradiation/wind/temperature (NASA POWER, PVGIS) and a GeoJSON site + resource-zone feature with an OpenStreetMap preview. Feed fetched series into Forecasting (5.13) with date-stamped versioning for reproducibility.",
    inputs: [
      {
        name: "Latitude / longitude",
        unit: "°",
        def: "52.3702 / 4.8952",
        required: true,
        desc: "Site coordinates (Amsterdam preset). Southern/western hemispheres use negative values.",
      },
      { name: "Site name", unit: "text", def: "EEFA demo site", required: false, desc: "Labels the GeoJSON feature properties." },
    ],
    formulas: [
      "NASA POWER: power.larc.nasa.gov/api/temporal/daily/point?parameters=ALLSKY_SFC_SW_DWN,WS10M,T2M&…&format=JSON",
      "PVGIS: re.jrc.ec.europa.eu/api/v5_2/PVcalc?lat=…&lon=…&peakpower=…&loss=14 (system losses %)",
    ],
    standards: [
      std("NASA POWER API", "https://power.larc.nasa.gov/docs/", "Global meteorology for renewable-energy applications; MERRA-2 based."),
      std("PVGIS v5.2 (JRC)", "https://re.jrc.europa.eu/pvg_tools/en/", "PV yield calculator for Europe/Africa/world coverage areas."),
      std("GeoJSON RFC 7946", "https://www.rfc-editor.org/rfc/rfc7946", "Feature/Polygon encoding for GIS interchange."),
    ],
    example: {
      setup: "Amsterdam (52.37N, 4.90E), solar resource preset.",
      steps: ["NASA POWER URL returns daily GHI/wind/T2M for 2023.", "Map centres on the marker; GeoJSON polygon approximates the resource zone."],
      result:
        "Use fetched GHI to set the solar irradiance parameter (LCOE module) and wind speed for wind hub-height fields — closing the loop from data to appraisal.",
    },
    interpretation: ["Long-term averages (10+ years) beat single-year pulls for CF estimation.", "Record pull date + parameters with every dataset version."],
    limitations: [
      "Browser calls to external APIs may be CORS/shape limited — endpoints are provided for direct/tool use.",
      "MERRA-2 reanalysis access follows NASA POWER documentation.",
    ],
  },

  {
    slug: "assumptions",
    title: "Assumption Library & Module Registry",
    module: "5.17 / 10",
    category: "Data & GIS",
    purpose:
      "The single versioned source of truth for technology defaults (CAPEX, O&M, CF, life, emission factors) with per-parameter citations, and the registry of the 13 backend module packages with their public APIs.",
    inputs: [
      {
        name: "Assumption version",
        unit: "string",
        def: "2026.1",
        required: false,
        desc: "Stamped into every report. Bump when defaults change; old reports keep their version.",
      },
    ],
    formulas: ["Registry row → defaults_for(technology, carrier) in UI; TECH{} in backend assumptions module — mirrored, tested against published values."],
    standards: [
      std(
        "IEEE/ISO documentation practice via ISO/TS 14076 Clause 7",
        "https://www.iso.org/standard/61119.html",
        "Documentation of data sources, assumptions and uncertainty ranges required in reports.",
      ),
    ],
    example: {
      setup: "Check solar row: 691 USD/kW, CF 0.174, life 25, EF 0.0, source 'IRENA RPGC 2024'.",
      steps: ["Compare with LCOE module golden test (±35% of published 43 USD/MWh)."],
      result: "Any default can be traced to publisher+year in one click; deviations (e.g. gas/coal carbon-inclusive NEA medians) are documented in CHANGELOG.",
    },
    interpretation: ["If a stakeholder disputes a default, cite the row — then override transparently in the module (override is shown in reports' appendix)."],
    limitations: ["Global weighted averages; regionalise for investment-grade work."],
  },

  {
    slug: "scenarios",
    title: "Scenarios, Batch & Approval Workflow",
    module: "5.18 / 5.19",
    category: "Collaboration & governance",
    purpose:
      "Named scenarios cloned from a shared base (price −30%, CAPEX +20%, carbon revenue presets), side-by-side comparison (NPV/IRR/DSCR/CAPEX/equity IRR), and role-based approval: Analyst creates/edits, Reviewer comments & reports, Manager approves. Every action lands in Audit + Outbox.",
    inputs: [
      {
        name: "Role (top bar)",
        unit: "analyst · reviewer · manager",
        def: "analyst",
        required: true,
        desc: "Header x-user-role enforced server-side; self-declared for this single-machine build.",
      },
      {
        name: "Project name / scenario preset",
        unit: "text · select",
        def: "Riverside Solar Park",
        required: true,
        desc: "Base scenario auto-created on save; presets mutate one driver at a time (EN 17463 best/most-likely/worst logic).",
      },
    ],
    formulas: ["Scenario = base inputs with one driver stressed; ΔNPV attribution via Sensitivity tornado (Reports narrative)."],
    standards: [
      std("EN 17463:2021", "https://www.din17463.de/en/", "Three-scenario analysis (best/most-likely/worst) mandatory."),
      std("ISO/TS 14076 Clause 6.7", "https://www.iso.org/standard/61119.html", "Baselines of comparison must be documented."),
    ],
    example: {
      setup: "Save solar base (NPV>0 at 80 USD/MWh), add 'Low-price case' (−30% → 56 USD/MWh).",
      steps: ["Compare table populates both rows from /api/projects/{id}/compare.", "Approve as Analyst → 403; switch role to Manager → approved + audit row."],
      result:
        "Comparison makes the price elasticity tangible: −30% price typically cuts NPV by >50% for solar (operating leverage) — quantify before negotiating PPAs.",
    },
    interpretation: [
      "Name scenarios for the DECISION they inform ('Low-price case'), not 'Scenario 2'.",
      "Approval = data freeze: reports generated after approval reference the approved version in audit.",
    ],
    limitations: [
      "Concurrency conflict resolution is last-write-wins with full audit history (multi-editor locking is a registry extension).",
      "Batch/scheduler runner (Prefect) plugs into the same REST endpoints.",
    ],
  },

  {
    slug: "governance",
    title: "Audit Trail, Outbox & Roles",
    module: "4.3 / 5.19",
    category: "Collaboration & governance",
    purpose:
      "Every state-changing action writes (a) an Audit row — who, when, what, before/after — and (b) an Outbox event, in the SAME database transaction, guaranteeing reliable cross-module notification and full reproducibility of any report.",
    inputs: [
      {
        name: "Role header",
        unit: "x-user-role",
        def: "analyst",
        required: true,
        desc: "analyst: create/edit scenarios · reviewer: + reports · manager: + approve. Enforced by require_role() server-side.",
      },
    ],
    formulas: ["emit(event): INSERT outbox; INSERT audit; COMMIT (atomic) — consumers process outbox at-least-once."],
    standards: [
      std("ISO/IEC 25010", "https://www.iso.org/standard/78176.html", "Maintainability, accountability and non-repudiation quality characteristics."),
    ],
    example: {
      setup: "Save project as alice/analyst, approve as boss/manager.",
      steps: [
        "Audit shows create_project (alice) then approve_project (boss) with timestamps.",
        "Outbox shows project.created then project.approved payloads.",
      ],
      result: "An auditor can replay exactly who approved which version — the precondition for bankable reporting.",
    },
    interpretation: [
      "Empty audit = nothing happened: if a report exists, its generation event must be listed.",
      "Check entity IDs link Audit↔Outbox↔Project consistently.",
    ],
    limitations: ["Role is self-declared header (single-machine deployment); production replaces it with Auth.js/Clerk session (see ARCHITECTURE)."],
  },

  {
    slug: "reports",
    title: "Reporting Module & IFRS 9/7 PPA Disclosures",
    module: "6 Reporting",
    category: "Reporting",
    purpose:
      "Templates (CEO summary, investment justification, bankability) exported as DOCX/PDF/XLSX/HTML with KPI tables, automated plain-English driver narrative ('40% of NPV sensitivity is driven by…'), ISO/TS 14076 assumptions appendix (sources, ranges, sensitivity), environmental indicators, and IFRS 9/7 disclosure structure for nature-dependent electricity contracts.",
    inputs: [
      {
        name: "Template",
        unit: "ceo · investment · bankability",
        def: "bankability",
        required: true,
        desc: "Section structure preset; parameters (date/currency/project) come from the saved project.",
      },
      {
        name: "Format",
        unit: "docx · pdf · xlsx · html",
        def: "docx",
        required: true,
        desc: "DOCX (python-docx), PDF (reportlab), XLSX (openpyxl: Indicators/Cashflow/Assumptions sheets), HTML (interactive print view).",
      },
    ],
    formulas: ["Driver share_p = swing_p / Σ swings × 100% → narrative sentences sorted descending (≥5% reported)"],
    standards: [
      std(
        "IASB — Contracts Referencing Nature-dependent Electricity (Dec 2024)",
        "https://www.ifrs.org/publications/issued-standards",
        "IFRS 9/7 amendments effective 1 Jan 2026: own-use via 'net purchaser' test (≤12-month reasonable period), hedge accounting with variable nominal amount, IFRS 7 disclosures (contract features, commitments, purchases/unused/sales, costs).",
      ),
      std("ISO/TS 14076:2025 Clause 7", "https://www.iso.org/standard/61119.html", "Documentation requirements driving the assumptions appendix."),
      std("GRI Standards", "https://www.globalreporting.org/standards/", "Sustainability disclosure indicators (emissions, water) surfaced in exports."),
    ],
    example: {
      setup: "Bankability template, DOCX, solar base case.",
      steps: [
        "Ensure project saved (auto-save on first download).",
        "Export → title, KPI table, driver bullets, assumptions JSON appendix, environmental block, IFRS note; audit row written.",
      ],
      result:
        "Stakeholders receive identical numbers across formats (single engine), with the narrative quantifying CAPEX vs price vs CF drivers — drill down in Finance tables for parameter-level detail.",
    },
    interpretation: [
      "Read the driver narrative BEFORE the KPI table in committee: it says what to negotiate.",
      "IFRS block flags PPA accounting questions for your auditors (own-use vs derivative vs hedge) — EEFA structures, accountants conclude.",
    ],
    limitations: [
      "Scheduled/e-mail/webhook distribution is an integration point (same endpoints), not a built-in mailer in v1.",
      "Charts are tables/figures in exports; interactive drill-down lives in the web UI (HTML export approximates it).",
    ],
  },

  {
    slug: "accessibility",
    title: "Accessibility & General Help",
    module: "7 Help / 8 Design",
    category: "Help & governance",
    purpose:
      "EEFA targets WCAG 2.2 AA and EN 301 549 for dashboards, data tables, charts and forms. This article maps the implemented criteria and how to use EEFA with keyboard/screen-reader technologies.",
    inputs: [
      {
        name: "Keyboard",
        unit: "Tab / Shift+Tab / Enter / Space",
        def: "—",
        required: false,
        desc: "All controls reachable; visible focus ring (3px). Skip-link jumps to main content.",
      },
    ],
    formulas: ["Contrast pairs are token-verified (≥4.5:1 body text, ≥3:1 large) in both light and dark themes."],
    standards: [
      std(
        "WCAG 2.2 (55 A/AA criteria)",
        "https://www.w3.org/TR/WCAG22/",
        "New in 2.2: 2.4.11 Focus Not Obscured, 2.5.8 Target Size (≥24px — EEFA uses 40px controls), 3.2.6 Consistent Help (the ? button on every screen), 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication.",
      ),
      std("EN 301 549 clause 9", "https://www.etsi.org/standards", "European harmonised standard; V4.1.1 aligns web clause to WCAG 2.2 AA."),
    ],
    example: {
      setup:
        "Keyboard-only: Tab to Technology select → change tech → all module fields/units update; Tab through KPIs (headings), tables announce via <th scope> + captions; charts carry text alternatives and adjacent data tables.",
      steps: [
        "Error messages use role=alert and plain English with remediation.",
        "Status updates (saved/approved/SSE progress) use role=status / progressbar semantics.",
      ],
      result: "Run the Playwright+axe spec (frontend/tests/e2e.spec.ts) in CI for the automated gate; manual checklist in docs/COMPLIANCE_REPORT.md.",
    },
    interpretation: [
      "Colour is never the sole carrier: DSCR warnings add '(warning)' text; NPV sign is stated in words.",
      "Works from 1280px desktop to 1024px tablet; sidebar stacks on narrow screens.",
    ],
    limitations: ["PDF/DOCX exports inherit Word/PDF accessibility limits of their generators.", "Full VPAT requires manual AT testing beyond this build."],
  },

  {
    slug: "carrier-electricity",
    title: "Electricity Carrier — Savings Method",
    module: "5.2 + A1.1 Electricity",
    category: "Multi-carrier savings",
    purpose:
      "Electricity savings from efficiency, self-generation and demand reduction, adjusted for transmission & distribution (T&D) losses. This carrier is the one other carriers couple into: pumping and compressed-air savings monetise through the electricity tariff, and electricity savings reduce net demand (capture-price uplift) in VALCOE.",
    inputs: [
      {
        name: "Baseline/project consumption",
        unit: "MWh/yr (kWh, GJ alternatives)",
        def: "10000 / 7000",
        required: true,
        desc: "Metered or normalised volumes on the same boundary (EN 17463). Unit toggle converts display only; storage is canonical MWh.",
      },
      {
        name: "Baseline/project T&D loss rate",
        unit: "fraction",
        def: "0.07 / 0.05",
        required: false,
        desc: "Loss adjustment = Gross × (loss_base − loss_proj). Self-generation avoids part of T&D losses.",
      },
      {
        name: "Grid emission factor",
        unit: "tCO2e/MWh",
        def: "0.23",
        required: false,
        desc: "Use marginal EF for decisions, average EF for inventories. Published range 0–1.2 t/MWh triggers a warning outside it.",
      },
      { name: "Tiered tariff (optional)", unit: "USD/MWh per band", def: "flat tariff", required: false, desc: "Band prices: cost(base) − cost(project)." },
    ],
    formulas: [
      "Gross = Baseline − Project",
      "Net = Gross + Gross×(loss_base − loss_proj)",
      "Year-1 = Net × Tariff_1 (or tiered Δcost)",
      "PV = Σ Year-1×(1+esc)^t/(1+r)^(t+1)",
      "CO2e_t = Net × EF",
    ],
    standards: [
      std("EN 17463:2021 VALERI", "https://www.din17463.de/en/", "Baseline vs project-state separation; only real payment flows enter NPV."),
      std(
        "OECD-NEA/EPRI 2025",
        "https://www.oecd-nea.org/jcms/pl_121713/the-costs-of-generating-electricity-2025",
        "LCOE context and grid decarbonisation trajectory.",
      ),
      std("ISO 80000-1", "https://www.iso.org/standard/61119.html", "SI units; display conversions per NIST SP 811."),
    ],
    example: {
      setup: "Baseline 10,000 MWh/yr, project 7,000 MWh/yr, T&D 7%→5%, tariff 80 USD/MWh, EF 0.23 t/MWh.",
      steps: [
        "Gross = 3,000 MWh",
        "Loss adjustment = 3,000×0.02 = 60 MWh → Net 3,060 MWh",
        "Year-1 = 3,060×80 = 244,800 USD",
        "CO2e avoided = 3,060×0.23 = 703.8 t/yr",
      ],
      result: "Net saving 3,060 MWh/yr; 244,800 USD/yr year-1; 703.8 tCO2e/yr. At 500k USD CAPEX payback ≈ 2.0 yrs.",
    },
    interpretation: [
      "State average vs marginal EF explicitly.",
      "Negative savings (added load) must be reported, not hidden.",
      "Electricity-kWh savings from water/air carriers appear in those carriers' extras and monetise via this tariff.",
    ],
    limitations: [
      "T&D loss % is network-dependent — use your utility's published loss factor for investment grade.",
      "Flat-tariff PV assumes escalation; tiered/block tariffs should use the tiered mode.",
    ],
  },

  {
    slug: "carrier-water",
    title: "Water Carriers — Seawater, Wastewater, Well, River, Brackish, Rain",
    module: "5.2 + A1.2 Water (source-specific)",
    category: "Multi-carrier savings",
    purpose:
      "Water is NOT one carrier in EEFA: every calculation requires selecting the source type, because technology, energy intensity, losses and sustainability constraints differ fundamentally. Generic 'water' is blocked with an explicit error. Each source is its own registered carrier (water_seawater, water_wastewater, water_well, water_river, water_brackish, water_rain) with canonical unit m³.",
    inputs: [
      {
        name: "Source type (mandatory)",
        unit: "carrier_id",
        def: "— (must select)",
        required: true,
        desc: "Seawater desalination (SWRO/thermal), municipal wastewater reuse, well/groundwater, river/surface water, brackish, rainwater/greywater.",
      },
      {
        name: "Seawater: feed TDS, recovery, SEC",
        unit: "mg/L, fraction, kWh/m³",
        def: "35,000; 0.42→0.50; 4.2→3.0",
        required: false,
        desc: "Modern SWRO whole-plant SEC ≈2.5–4.0 kWh/m³ (reviews); IRENA/IEA-ETSAP 2012: RO 3.5–5.0, MSF 2.5–3.5 kWh_el + ~80 kWh_th/m³. Brine volume & salinity computed by salt balance.",
      },
      {
        name: "Wastewater: treatment level, biogas recovery, reuse value",
        unit: "kWh/m³, USD/m³",
        def: "secondary; 0.89→0.55 kWh/m³",
        required: false,
        desc: "IBNET core average 0.89 kWh/m³ (secondary ≥95% ≈0.76 vs primary 0.36). Biogas CHP recovery offsets net intensity; reuse value credits avoided freshwater.",
      },
      {
        name: "Well: pumping head & efficiency, safe yield",
        unit: "m, fraction, m³/yr",
        def: "80→60 m; 0.65→0.75",
        required: false,
        desc: "E = ρgH/(3.6e6·η). Abstraction above aquifer safe yield raises a sustainability warning (not an error).",
      },
      {
        name: "River: seasonal availability, environmental flow",
        unit: "fraction, m³/yr",
        def: "0.85; e-flow reserve",
        required: false,
        desc: "Usable flow = available − environmental reserve; exceeding it warns. Low seasonal availability (<0.70) warns for storage/alternative source.",
      },
    ],
    formulas: [
      "Generic: Net = Gross + Gross×(loss_base − loss_proj); Year-1 = Net × tariff; CO2e = Net × supply EF",
      "Pumping: E[kWh/m³] = 1000×9.81×H[m] / (3.6e6 × η)",
      "Brine: Volume_brine = Permeate×(1−R)/R; TDS_brine ≈ TDS_feed/R (salt balance, permeate ≈0)",
    ],
    standards: [
      std("ISO 24510/24511/24512/24513", "https://www.iso.org/standard/61119.html", "Water services assessment, management and terminology."),
      std("WHO Guidelines for Drinking-water Quality", "https://www.who.int/publications/i/item/9789240045064", "Health-based targets for potable supply."),
      std("AWWA M36", "https://www.awwa.org/", "Loss control / non-revenue water accounting."),
      std("ISO 14046", "https://www.iso.org/standard/61119.html", "Water footprint assessment."),
    ],
    example: {
      setup:
        "SWRO: baseline 1,000,000 m³/yr at SEC 4.2 kWh/m³, project 900,000 m³/yr at 3.0 (ERD retrofit, recovery 42%→50%), tariff 1.8 USD/m³, losses 15%→8%.",
      steps: [
        "Gross = 100,000 m³",
        "Loss adjustment = 100,000×0.07 = 7,000 → Net 107,000 m³",
        "Year-1 = 107,000×1.8 = 192,600 USD",
        "Energy saved = (4.2−3.0)×900,000 = 1,080,000 kWh/yr",
      ],
      result: "Net 107,000 m³/yr; 192,600 USD/yr; 1.08 GWh/yr energy saved; brine falls with higher recovery.",
    },
    interpretation: [
      "Always state the source type and treatment boundary (intake-to-tap vs plant-gate).",
      "SEC figures must declare whether intake/pretreatment/post-treatment are included.",
      "Well abstraction above safe yield and river abstraction above usable flow are sustainability warnings recorded in the report appendix.",
    ],
    limitations: [
      "Defaults are literature ranges — replace with plant metering (ISO 24511 assessment).",
      "Thermal desalination (MSF/MED) thermal SEC (~80 kWh_th/m³ MSF) is outside the SWRO electric SEC default; record process in the thermal-process field.",
    ],
  },

  {
    slug: "carrier-gas",
    title: "Natural Gas Carrier — Standard Conditions, HHV/LHV, Leakage",
    module: "5.2 + A1.3 Natural Gas",
    category: "Multi-carrier savings",
    purpose:
      "Natural-gas savings with metrologically correct conversion of metered (actual P/T) volumes to standard conditions (15 °C, 101.325 kPa, ISO 6976), heating-value accounting (HHV/LHV) and per-segment methane leakage (CO2e).",
    inputs: [
      {
        name: "Metered volumes (actual)",
        unit: "m³/yr at meter P/T",
        def: "1,000,000 → 760,000",
        required: true,
        desc: "Corrected internally: V_std = V_act×(P_act/P_std)×(T_std/T_act)×(Z_std/Z_act), T in kelvin.",
      },
      {
        name: "LHV (volumetric)",
        unit: "MJ/Sm³",
        def: "35.4 (HHV ≈39.3)",
        required: false,
        desc: "Pure methane: HHV 37.7, LHV 34.0 MJ/Sm³ (ratio ≈0.90). Pipeline gas LHV typically 33.7–35.6.",
      },
      {
        name: "Segment leakage",
        unit: "% per segment",
        def: "transmission/distribution/gate/end-use",
        required: false,
        desc: "IPCC 2006 Vol.2 fugitive segments; methane GWP100 (fossil) 29.8 (AR6).",
      },
    ],
    formulas: [
      "V_std = V_act × (P_act/P_std) × (T_std[K]/T_act[K]) × (Z_std/Z_act)",
      "Combustion EF = 56.1 kg/GJ × LHV[GJ/Sm³]",
      "Leak EF = leak_rate × 0.70 kg CH4/Sm³ × 29.8",
    ],
    standards: [
      std("ISO 6976:2016", "https://www.iso.org/standard/61119.html", "Calorific values & density from composition at 15 °C/101.325 kPa."),
      std("ISO 12213 / AGA Report No. 8", "https://www.iso.org/standard/61119.html", "Compressibility factor Z(p,T)."),
      std("IPCC 2006 Vol.2 Ch.4", "https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol2.html", "Fugitive-emission segment defaults."),
      std("IEA Methane Tracker", "https://www.iea.org/energy-system/fossil-fuels/natural-gas", "Leakage benchmarks by system age/regulation."),
    ],
    example: {
      setup: "1,000,000 → 760,000 m³/yr metered at standard conditions, tariff 0.45 USD/Sm³, leakage 2.0%→0.8%, LHV 35.4 MJ/Sm³.",
      steps: [
        "Gross = 240,000 Sm³",
        "Loss adjustment = 240,000×0.012 = 2,880 → Net 242,880 Sm³",
        "Year-1 = 242,880×0.45 = 109,296 USD",
        "EF = 56.1×0.0354 + 0.008×0.70×29.8 ≈ 2.153 kg/Sm³ → ≈523 tCO2e/yr avoided",
      ],
      result: "Net 242,880 Sm³/yr; ≈109.3k USD/yr; ≈523 tCO2e/yr.",
    },
    interpretation: [
      "Never compare actual m³ with standard m³ — EEFA always converts.",
      "State HHV vs LHV whenever quoting GJ or efficiency.",
      "Leakage reduction often dominates CO2e benefit at high GWP — report methane separately (extras).",
    ],
    limitations: [
      "Z-factor defaults to 1.0 unless composition/AGA-8 data supplied (error <0.5% at distribution pressures).",
      "Upstream (supply-basin) leakage outside the fence line must be added via EF override if in scope.",
    ],
  },

  {
    slug: "carrier-air",
    title: "Compressed Air Carrier — Specific Power, Leakage, Heat Recovery",
    module: "5.2 + A1.4 Compressed Air",
    category: "Multi-carrier savings",
    purpose:
      "Compressed-air savings are electricity savings: leak repair, header-pressure reduction, VSD/right-sizing and heat recovery cut compressor kWh. EEFA models produced air = useful ÷ (1−leakage) and energy = produced × specific-power/60, with the electricity tariff monetising the kWh saving.",
    inputs: [
      {
        name: "Specific power (baseline/project)",
        unit: "kW per (m³/min)",
        def: "6.7 → 5.7",
        required: true,
        desc: "DOE Sourcebook full-load bands at ~100 psig: 2-stage screw 15–17 kW/100cfm (≈5.3–6.0 kW/(m³/min)); single-stage screw 16–19; centrifugal 16–20; double-acting recip. 15–16.",
      },
      {
        name: "Leakage rate",
        unit: "fraction of produced air",
        def: "0.25 → 0.08",
        required: false,
        desc: "Poorly maintained systems waste 20–30% (DOE); well-maintained target <10%. DOE leak test: loaded share with production off.",
      },
      {
        name: "Header pressure & dryer/filter drop",
        unit: "bar(g)",
        def: "7.0 → 6.0; drop 0.5",
        required: false,
        desc: "Every 1 bar reduction cuts compressor energy roughly 6–8% and leak flow proportionally.",
      },
      {
        name: "Heat-recovery fraction",
        unit: "fraction",
        def: "0.5",
        required: false,
        desc: "Share of compressor input recoverable as heat (oil-injected screw). Shown as potential, not credited to tariff.",
      },
    ],
    formulas: [
      "Produced = Useful / (1 − leakage)",
      "Energy[kWh/yr] = Produced × SP[kW/(m³/min)] / 60",
      "Year-1 USD = (E_base − E_proj) × electricity price",
      "CO2e_t = kWh_saved × EF[kWh] / 1000",
    ],
    standards: [
      std("ISO 11011", "https://www.iso.org/standard/61119.html", "Compressed-air energy-efficiency assessment."),
      std(
        "DOE Compressed Air Sourcebook / Tip Sheets",
        "https://www.energy.gov/eere/amo/compressed-air",
        "Specific-power bands, leak economics, storage/VSD guidance.",
      ),
      std("ISO 8573", "https://www.iso.org/standard/61119.html", "Compressed-air purity classes (dryer/filter design)."),
      std("CAGI data sheets", "https://www.cagi.org/", "Manufacturer certified performance data."),
    ],
    example: {
      setup: "Useful air 1.50M → 1.45M Nm³/yr, SP 6.7→5.7 kW/(m³/min) (VSD), leakage 25%→8%, electricity 0.12 USD/kWh.",
      steps: ["E_base = 1.5M/0.75×6.7/60 = 223,333 kWh/yr", "E_proj = 1.45M/0.92×5.7/60 = 149,728 kWh/yr", "Saved = 73,605 kWh/yr × 0.12 = 8,833 USD/yr"],
      result: "73.6 MWh/yr saved; 8,833 USD/yr; ≈16.9 tCO2e/yr at 0.23 kg/kWh. Heat-recovery potential ≈74.9 MWh_th/yr.",
    },
    interpretation: [
      "Most 'air' savings are really leak/pressure savings — audit first (ISO 11011).",
      "Quote specific power WITH pressure and loading profile (part-load/VSD curves matter).",
      "Heat recovery displaces boiler fuel — credit it in the heat carrier, not here (no double counting).",
    ],
    limitations: [
      "Specific power is load-dependent; the model uses full-load-equivalent SP (state your load factor).",
      "Dryer/filter pressure drop enters via required discharge pressure — verify by measurement.",
    ],
  },

  {
    slug: "carrier-hydrogen",
    title: "Hydrogen Carrier — Grey/Blue/Green, Round-Trip, Boil-Off",
    module: "5.2 + A1.6 Hydrogen",
    category: "Multi-carrier savings",
    purpose:
      "Hydrogen savings across production pathways (grey SMR, blue SMR+CCUS, green electrolysis): production efficiency (LHV), downstream compression/storage efficiency, liquefied boil-off by storage duration, and pathway lifecycle emission factors.",
    inputs: [
      {
        name: "Pathway (project)",
        unit: "green/blue/grey",
        def: "green",
        required: true,
        desc: "Presets: electrolysis η 66%, SMR 76%, SMR+CCUS 69% (LHV, IEA GHR 2024); EF green ~0.5, blue ~3, grey ~9.5 kgCO2e/kg (grid-dependent).",
      },
      {
        name: "Production & downstream efficiency",
        unit: "fraction (LHV)",
        def: "0.66 / 0.88",
        required: false,
        desc: "Round-trip = production × downstream. Energy intensity = 33.33 kWh/kg ÷ (η_prod×η_down).",
      },
      {
        name: "Boil-off & storage days",
        unit: "%/day, days",
        def: "0.07 %/day; 7 d",
        required: false,
        desc: "IEA: LH2 terminal tanks 0.07%/day, tankers 0.60%/day, loading flash 1%. Loss ≈ 1−(1−r)^days. Liquefaction ≈6 kWh/kg if liquefied.",
      },
    ],
    formulas: [
      "Round-trip η = η_prod × η_down",
      "EI[kWh/kg] = 33.333 / (η_prod·η_down)",
      "Boil-off loss = 1 − (1 − r)^days",
      "H2 LHV = 120 MJ/kg (33.33 kWh/kg); HHV 142 MJ/kg",
    ],
    standards: [
      std(
        "IEA Global Hydrogen Review 2024 (assumptions annex)",
        "https://www.iea.org/reports/global-hydrogen-review-2024",
        "Pathway efficiencies, liquefaction energy, boil-off rates.",
      ),
      std("ISO 19880-1", "https://www.iso.org/standard/61119.html", "Hydrogen fuelling stations."),
      std("ISO/TS 19883", "https://www.iso.org/standard/61119.html", "Hydrogen quality specification."),
    ],
    example: {
      setup: "Switch 50 t/yr grey (lev. EF 9.5) demand to 45 t/yr green via efficiency, price 5 USD/kg, η_prod 0.66, η_down 0.88.",
      steps: ["Round-trip = 0.66×0.88 = 0.581", "EI = 33.333/0.581 = 57.4 kWh/kg", "Boil-off (7 d @0.07%/d) = 0.49%"],
      result:
        "Gross 5 t/yr saved before downstream losses; CO2e benefit dominated by pathway EF switch (9.5→0.5 kg/kg), reported separately from volume savings.",
    },
    interpretation: [
      "Separate volume savings from pathway decarbonisation — both matter, neither conflates.",
      "Green EF is only as clean as the electricity contracted (PPA-matched vs residual mix).",
      "Boil-off is a logistics property: tanker (0.60%/d) vs terminal (0.07%/d) differ 8.6×.",
    ],
    limitations: [
      "Pathway EFs are indicative ranges — use supplier-certified (CertifHy/RFNBO) values for claims.",
      "Compression to 350/700 bar and liquefaction energy vary by duty; state the boundary.",
    ],
  },

  {
    slug: "carrier-heat",
    title: "Heat Carrier — COP by Temperature Level, Network Losses",
    module: "5.2 + A1.7 Heat",
    category: "Multi-carrier savings",
    purpose:
      "District/process heat savings: useful thermal demand, distribution losses, and conversion COP that depends on supply temperature level (boiler ≈0.9 fuel-based; heat pumps 2.5–4.5 falling as lift rises).",
    inputs: [
      {
        name: "Thermal demand (baseline/project)",
        unit: "GJ/yr (MWh_th alt)",
        def: "40,000 → 32,000",
        required: true,
        desc: "Useful heat delivered. 1 MWh_th = 3.6 GJ.",
      },
      {
        name: "System COP (baseline/project)",
        unit: "ratio",
        def: "0.9 → 1.1 (fuel vs HP-assisted)",
        required: false,
        desc: "Always quote WITH supply temperature: COP falls as lift (T_supply − T_source) rises.",
      },
      { name: "Supply temperature", unit: "°C", def: "70", required: false, desc: "Lower district supply temperature raises heat-pump COP and cuts losses." },
    ],
    formulas: ["EI[kWh/GJ] = 277.778 / COP", "EER[Btu/Wh] = COP × 3.412", "Net = Gross + Gross×(loss_base − loss_proj)"],
    standards: [
      std("ISO 52000 (EPB series)", "https://www.iso.org/standard/61119.html", "Building energy performance calculation framework."),
      std("ASHRAE heat-pump standards", "https://www.ashrae.org/", "Rating conditions incl. temperature lift."),
      std("IEA district heating benchmarks", "https://www.iea.org/energy-system/buildings", "Network loss & temperature regimes."),
    ],
    example: {
      setup: "40,000 → 32,000 GJ/yr, losses 12%→7%, tariff 18 USD/GJ, EF 62 kg/GJ.",
      steps: ["Gross = 8,000 GJ", "Loss adj = 8,000×0.05 = 400 → Net 8,400 GJ", "Year-1 = 8,400×18 = 151,200 USD"],
      result: "Net 8,400 GJ/yr; 151,200 USD/yr; 520.8 tCO2e/yr.",
    },
    interpretation: [
      "Demand reduction (envelope/process) usually beats COP chasing — model both.",
      "State whether tariff is per GJ fuel or per GJ delivered heat.",
    ],
    limitations: ["Seasonal COP (SCOP) beats point COP — replace with measured seasonal values when available."],
  },

  {
    slug: "carrier-cooling",
    title: "Cooling Carrier — Chiller COP/EER, Tonnes of Refrigeration",
    module: "5.2 + A1.7 Cooling",
    category: "Multi-carrier savings",
    purpose:
      "Cooling/refrigeration savings: useful cooling demand (GJ removed), chiller COP/EER at the chilled-water temperature level, and tonne-of-refrigeration conversions (1 TR = 3.517 kW).",
    inputs: [
      { name: "Cooling demand", unit: "GJ/yr (TR·h alt)", def: "12,000 → 9,600", required: true, desc: "1 TR·h = 12.66 MJ = 0.01266 GJ." },
      {
        name: "System COP",
        unit: "ratio",
        def: "3.0 → 4.5",
        required: false,
        desc: "Modern chillers 4.5–6.5 at rating; system COP incl. pumps/tower lower. EER = COP×3.412 Btu/Wh.",
      },
      {
        name: "Supply (chilled-water) temperature",
        unit: "°C",
        def: "7",
        required: false,
        desc: "Higher CHW temperature raises COP markedly — free-cooling hours count.",
      },
    ],
    formulas: ["EI[kWh/GJ] = 277.778 / COP", "1 TR = 3.517 kW ≈ 12.66 MJ/h", "EER = COP × 3.412"],
    standards: [
      std("ASHRAE 90.1 / chiller standards", "https://www.ashrae.org/", "Minimum efficiency & rating conditions."),
      std("ISO 52000 (EPB)", "https://www.iso.org/standard/61119.html", "Cooling energy calculation."),
      std("IEA district cooling", "https://www.iea.org/energy-system/buildings", "DHC benchmarks."),
    ],
    example: {
      setup: "12,000 → 9,600 GJ/yr, COP 3.0→4.5, tariff 15 USD/GJ.",
      steps: ["EI_base = 92.6 kWh/GJ; EI_proj = 61.7 kWh/GJ", "Energy-input saved = (92.6−61.7)×9,600 ≈ 296 MWh/yr"],
      result: "Demand + COP measures compound: always report kWh-input avoided (electricity coupling) alongside GJ demand saved.",
    },
    interpretation: ["Report GJ cooling AND kWh input — finance needs kWh × tariff.", "Part-load and free-cooling hours dominate real seasonal performance."],
    limitations: ["Point COP at rating ≠ seasonal; use IPMV/measured seasonal COP for investment grade."],
  },

  {
    slug: "carrier-fuels",
    title: "Fuel Carriers — Diesel, Gasoline, Kerosene, LPG, HFO, Coal, Petcoke, Biofuels",
    module: "5.2 + A1.5 Fuels",
    category: "Multi-carrier savings",
    purpose:
      "Ten fuel carriers with IPCC 2006/EFDB heating values and emission factors, density-based volume conversions, storage/handling losses, delivered-price escalation, and (for biofuels) lifecycle factors with biogenic CO2 as memo item.",
    inputs: [
      {
        name: "NCV (heating value)",
        unit: "GJ/t",
        def: "diesel 43.0; gasoline 44.3; jet 44.1; LPG 47.3; HFO 40.4; coal 25.8",
        required: false,
        desc: "IPCC Tier-1 net CV basis. Override with supplier assay (ASTM D240/D4809) — ±10% range warning applies.",
      },
      {
        name: "Combustion EF",
        unit: "kgCO2/GJ",
        def: "diesel 74.1; gasoline 69.3; LPG 63.1; HFO 77.4; coal 94.6",
        required: false,
        desc: "IPCC 2006 Vol.2 Table 1.4. Derived: diesel ≈3.186 kg/kg ≈2.66 kg/L; gasoline ≈3.07 kg/kg ≈2.29 kg/L.",
      },
      {
        name: "Biofuel lifecycle EF",
        unit: "kgCO2e/GJ",
        def: "biodiesel/ethanol/SAF indicative",
        required: true,
        desc: "EU RED II typical values are indicative — certified supplier values required for claims. Combustion CO2 reported as memo (IPCC convention).",
      },
      {
        name: "Density",
        unit: "kg/L",
        def: "diesel 0.835; gasoline 0.745; LPG 0.54",
        required: false,
        desc: "For litre/barrel display conversions (ISO 8217 for marine HFO grades; EN 590 diesel; EN 228 gasoline).",
      },
    ],
    formulas: ["EF[kg/kg] = EF[kg/GJ] × NCV[GJ/t] / 1000", "Energy[GJ] = mass[t] × NCV", "Net = Gross + Gross×(loss_base − loss_proj)"],
    standards: [
      std("IPCC 2006 Guidelines Vol.2 / EFDB", "https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol2.html", "Tier-1 NCV and CO2 factors (net CV basis)."),
      std("IEA fuel prices & heating values", "https://www.iea.org/", "International price references."),
      std("EN 590 / EN 228 / ISO 8217", "https://www.iso.org/standard/61119.html", "Diesel, gasoline, marine-fuel specifications."),
      std("EU RED II typical values", "https://energy.ec.europa.eu/", "Biofuel lifecycle GHG defaults (indicative)."),
    ],
    example: {
      setup: "Diesel 500 t/yr → 425 t/yr, price 1.1 USD/kg, losses 1.0%→0.5%.",
      steps: ["Gross = 75,000 kg; loss adj = 75,000×0.005 = 375 → Net 75,375 kg", "EF = 74.1×43.0/1000 = 3.186 kgCO2/kg", "CO2e avoided ≈ 240 t/yr"],
      result: "Net 75,375 kg/yr; year-1 = 75,375×1.1 = 82,913 USD; ≈240 tCO2e/yr.",
    },
    interpretation: [
      "Quote NCV basis (net vs gross) with every GJ figure.",
      "Coal/petcoke NCV varies strongly by seam/assay — supplier certificate prevails.",
      "Biofuel claims need certified lifecycle values; combustion biogenic CO2 is memo-only.",
    ],
    limitations: [
      "Tier-1 defaults ±10% NCV warning — localise with assays for investment grade.",
      "Tank evaporation/handling losses are site-specific (enter measured rates).",
    ],
  },

  {
    slug: "levelized-guide",
    title: "Levelized Costs — Quick-Start Guide",
    module: "Addendum B · Levelized Costs tab",
    category: "Levelized costs",
    purpose:
      "The Levelized Costs tab computes six product-specific levelized metrics — LCOH-Heat (USD/kWh_th), LCOH-Hydrogen (USD/kg_H2), LCOF (USD/MWh_LHV), LCOW (USD/m3), LCOA (USD/t_NH3) and LCOEx (USD/kWh_ex). Each metric is a first-class backend module with its own technology/pathway selector, cited defaults, formulas, trace and warnings. LCOEx is the unifying layer: it chains any upstream metric and makes all outputs thermodynamically comparable per unit of exergy.",
    inputs: [
      {
        name: "Metric selector (6 cards)",
        unit: "—",
        def: "LCOH-Heat",
        required: true,
        desc: "Select one metric; the input panel, units and defaults are rebuilt from that metric's schema (GET /api/v1/levelized/{id}/schema).",
      },
      {
        name: "Technology / pathway / source selector",
        unit: "select",
        def: "per metric",
        required: true,
        desc: "Mandatory (B10): heat technology + temperature grade + heat-source type; H2 pathway + electricity source; fuel carbon source + allocation method; water source type; ammonia pathway + H2 source; LCOEx output form. Missing selection blocks calculation with a clear English error.",
      },
      {
        name: "Unit toggles",
        unit: "per field",
        def: "canonical",
        required: false,
        desc: "Display-only conversions (kg↔tonne, kWh↔MWh↔GJ, m3/day↔m3/yr) — storage stays canonical (ISO 80000).",
      },
      {
        name: "Live preview",
        unit: "USD/unit",
        def: "auto",
        required: false,
        desc: "Debounced preview (600 ms) shows value, exergy factor, carbon intensity, annual output, warnings with citations, and the full trace (CAPEX/OPEX/CRF/denominator).",
      },
      {
        name: "Run Professional Calculation",
        unit: "—",
        def: "—",
        required: false,
        desc: "Full backend calculation publishing levelized.completed (plus lcow.completed / lcoh_h2.completed) to the Outbox — consumed by Finance, Carbon and Reports.",
      },
      {
        name: "Save as Scenario (+ optional product price)",
        unit: "scenario id",
        def: "—",
        required: false,
        desc: "Persists inputs+result; with a product price it injects a finance_ready margin line (output × (price − levelized cost)) into project cash flow (NPV/IRR/DSCR).",
      },
      {
        name: "Chain into LCOEx",
        unit: "scenario id",
        def: "—",
        required: false,
        desc: "Paste any saved levelized scenario id: LCOEx_in = upstream value ÷ upstream exergy factor (electricity f_e=1).",
      },
      {
        name: "Export XLSX / PDF",
        unit: "file",
        def: "—",
        required: false,
        desc: "Result + trace + Assumptions & Citations sheet (every default's source) for audit.",
      },
    ],
    formulas: [
      "Shared CRF form: Levelized = [CRF·CAPEX + OPEX + energy/feedstock costs − byproduct credits] / annual output",
      "CRF(r,n) = r(1+r)^n / ((1+r)^n − 1)",
      "LCOEx: sources LCOEx = LCOE/f_e; systems LCOEx_out = LCOEx_in/η_ex + CRF·NPC/Ex_out",
    ],
    standards: [
      std("ISO/TS 14076:2025 (eTEA)", "https://www.iso.org/standard/61119.html", "Assumptions documentation for every published value."),
      std("EN 17463 VALERI", "https://www.din17463.de/en/", "NPV-primary appraisal; levelized metrics feed the cash-flow engine."),
      std("Kocher et al., EES 2026", "https://doi.org/10.1039/D5EE05267J", "LCOEx framework and cross-carrier comparability rules."),
    ],
    example: {
      setup: "Compare a gas boiler and ground-source heat pump for 1 MW_th at 2,000 FLH, then chain the heat result into LCOEx.",
      steps: [
        "LCOH-Heat: gas boiler (η 0.98, gas 0.055 USD/kWh) ≈ 0.073 USD/kWh_th; heat pump (COP 4.2, electricity 0.15 USD/kWh) ≈ 0.061 USD/kWh_th (CAPEX-dependent).",
        "Save the boiler as a scenario; chain it into LCOEx with η_ex = 0.9: LCOEx_in = 0.073/(1−298.15/343.15) = 0.556 USD/kWh_ex; LCOEx_out = 0.556/0.9 ≈ 0.618 USD/kWh_ex.",
        "Cross-metric panel now shows both metrics with their LCOEx column — the only legitimate cross-form comparison.",
      ],
      result: "Unit discipline: never compare USD/kWh_th with USD/kg_H2 directly — use the LCOEx column. Every value is published with its unit and boundary.",
    },
    interpretation: [
      "A levelized cost is only meaningful with its unit AND boundary (what is included/excluded) — both are printed with every result.",
      "Out-of-published-range inputs produce warnings (with citations) recorded in the report appendix — proceed consciously.",
      "High LCOEx for low-grade heat is physics (small Carnot factor), not necessarily bad engineering.",
    ],
    limitations: [
      "Defaults are literature ranges — localise CAPEX/FLH/prices for investment decisions.",
      "Currency is USD throughout EEFA (spec € examples map 1:1 in structure).",
    ],
  },

  {
    slug: "levelized-lcoh_heat",
    title: "LCOH — Levelized Cost of Heat",
    module: "Addendum B · lcoh_heat",
    category: "Levelized costs",
    purpose:
      "Levelized cost of useful heat for boilers (gas condensing/non-condensing, oil, biomass), electric boilers, heat pumps (air/ground/water/industrial high-temperature), solar thermal (flat plate, evacuated tube, concentrating), geothermal (direct/EGS), district heating, CHP heat allocation and waste-heat recovery — at low (≤150 °C), medium (150–400 °C) and high (>400 °C) temperature grades. Two methods: IEA SHC Task 54 discounted form and the CRF annuity form.",
    inputs: [
      {
        name: "Technology (mandatory)",
        unit: "select",
        def: "gas_boiler_condensing",
        required: true,
        desc: "18 sub-types; efficiency/COP presets update on selection (boiler η_LHV 0.87–0.99; heat-pump COP 2.8–4.2; solar 0.55–0.65; geo direct 8.0 pumping-based).",
      },
      {
        name: "Temperature grade (mandatory)",
        unit: "select",
        def: "low_le150",
        required: true,
        desc: "Low ≤150 °C / medium 150–400 °C / high >400 °C; mismatch with supply temperature warns.",
      },
      {
        name: "Heat-source type (mandatory)",
        unit: "select",
        def: "priced_fuel",
        required: true,
        desc: "Priced fuel vs free ambient/ground/excess waste heat/solar — changes the cost stack (HeatSourceCost line).",
      },
      {
        name: "Capacity & full-load hours",
        unit: "kW_th, h/yr",
        def: "1000, 2000",
        required: true,
        desc: "Q = P·FLH (boiler: ×η on input side; heat pump: Q = P_el·COP·FLH semantics via efficiency_or_cop).",
      },
      {
        name: "Efficiency / COP + part-load degradation",
        unit: "ratio, %",
        def: "0.98, 5%",
        required: true,
        desc: "COP must be read with supply temperature (ASHRAE rating); degradation models seasonal part-load/cycling.",
      },
      { name: "Distribution loss (district)", unit: "%", def: "0", required: false, desc: "Useful heat = generated × (1−loss)." },
      { name: "TES CAPEX (optional)", unit: "USD", def: "0", required: false, desc: "Thermal storage as cost component." },
      {
        name: "Task54 fields (method=task54)",
        unit: "USD, kWh/yr, /yr",
        def: "see schema",
        required: false,
        desc: "I0, S0 subsidy, annual O&M Ct, TR tax, DEP depreciation, RV residual, E_t heat, r, T.",
      },
    ],
    formulas: [
      "Task 54 (IEA SHC A01 eq.1): LCOH = [I0−S0 + Σ(Ct(1−TR)−DEPt·TR)/(1+r)^t − RV/(1+r)^T] / [Σ Et/(1+r)^t]",
      "CRF: LCOH = [CRF·(CAPEX+TES) + OPEX + FuelCost + HeatSourceCost] / Q_useful",
      "FuelCost = (Q_gross/(η·(1−degradation))) × fuel price; Q_useful = Q_gross×(1−dist. loss)",
      "Exergy link: f_e = 1 − T0/T_supply; LCOEx_heat = LCOH/f_e",
    ],
    standards: [
      std(
        "IEA SHC Task 54 Info Sheet A01",
        "https://task54.iea-shc.org/",
        "LCOH eq. (1) and German SFH reference (solar 13.9, conventional 11.9 EURct/kWh) reproduced in tests (±2%).",
      ),
      std("IEA SHC Task 71", "https://www.iea-shc.org/", "Harmonized LCA/LCoH guidelines for heating & cooling."),
      std("VDI 2067", "https://www.vdi.de/", "Economic efficiency of building installations (annuity method)."),
      std("DIN EN 832", "https://www.din.de/", "Energy balance reference for residential heating."),
    ],
    example: {
      setup: "Task 54 reference SDHW Germany: solar I0=3,850, O&M=117/a, saved energy 2,226 kWh/a, T=20, r=0. Second: 1 MW gas boiler CRF case.",
      steps: [
        "Solar: (3850 + 20×117)/(20×2226) = 6,190/44,520 = 0.1390 → published 13.9 ct/kWh ✓ (test-verified).",
        "Conventional: (6500 + 20×1280)/(20×13,400) = 0.1198 → published 11.9 ct/kWh ✓.",
        "CRF boiler: Q=2.0 GWh, η_eff=0.931, fuel 118,152 USD/a, CRF·CAPEX 7,551 → LCOH ≈ 0.0629 USD/kWh_th (opex 0).",
      ],
      result: "Engine reproduces both Task 54 reference values within ±2% (B8.4). Temperature grade and heat-source type are always printed with the value.",
    },
    interpretation: [
      "Compare heat options at the SAME supply temperature — COP and exergy both depend on it.",
      "Free waste heat looks unbeatable in LCOH but its exergy may be tiny; check the LCOEx column before ranking against work-driven options.",
      "District LCOH must state whether network losses are inside the boundary.",
    ],
    limitations: [
      "Point COP at rating ≠ seasonal SCOP — use measured seasonal values when available.",
      "Solar thermal annual heat E_t should come from a yield model (Task 54), not nameplate×FLH.",
    ],
  },

  {
    slug: "levelized-lcoh_h2",
    title: "LCOH — Levelized Cost of Hydrogen",
    module: "Addendum B · lcoh_h2",
    category: "Levelized costs",
    purpose:
      "Levelized cost of hydrogen for PEM/alkaline/SOEC/AEM electrolysis, SMR & ATR (grey and blue/CCS), coal & biomass gasification, biogas reforming and by-product hydrogen. Electricity supply (grid vs dedicated renewable) is selectable; electrolyzer stack replacement is a mandatory recurring CAPEX annualized over the plant life.",
    inputs: [
      {
        name: "Pathway (mandatory)",
        unit: "select",
        def: "alkaline",
        required: true,
        desc: "Presets (IEA GHR2024): η_LHV PEM 0.66, ALK 0.68, SOEC 0.80; SMR 0.76, SMR+CCS 0.69, coal 0.60. CAPEX/kW PEM 2450, ALK 2000 USD/kW (non-China); China 750–1300.",
      },
      {
        name: "Electricity source (mandatory)",
        unit: "select",
        def: "dedicated_renewable",
        required: true,
        desc: "Grid vs dedicated renewable sets price applicability and carbon intensity (grid EF × kWh/kg vs lifecycle override).",
      },
      {
        name: "Capacity & utilization",
        unit: "kW or kg/h, h/yr",
        def: "10000 kW, 5000 h",
        required: true,
        desc: "Electrolysis output kg/yr = kW × FLH × η/33.333; fossil kg/yr = kg/h × FLH. Utilization is the dominant green-H2 sensitivity.",
      },
      {
        name: "Stack replacement",
        unit: "fraction, years",
        def: "0.15, 8",
        required: true,
        desc: "Mandatory for electrolysis: PV of pct×CAPEX every interval years, annualized by CRF. Stack ≈15–20% of system CAPEX (IEA).",
      },
      {
        name: "Water consumption & price",
        unit: "L/kg, USD/m3",
        def: "15, 2.0",
        required: true,
        desc: "Stoichiometric 9 L/kg + purification losses; couples to LCOW.",
      },
      {
        name: "Oxygen revenue (optional)",
        unit: "USD/kg H2",
        def: "0",
        required: false,
        desc: "Explicitly flagged optional credit (8 kg O2 per kg H2 stoichiometrically).",
      },
      {
        name: "Compression/storage adder (optional)",
        unit: "USD/kg",
        def: "0",
        required: false,
        desc: "Boundary extension only when delivery includes compression/storage.",
      },
    ],
    formulas: [
      "Discounted: LCOH = Σ(I+M+O−R)/(1+r)^i / ΣE/(1+r)^i",
      "CRF: [CRF·CAPEX + StackAnn + OPEX + Electricity + Feedstock + Water − O2 revenue + Compression] / annual kg",
      "StackAnn = CRF × Σ replacements/(1+r)^t ;  Electricity kWh/kg = 33.333/η_LHV",
    ],
    standards: [
      std(
        "IEA Global Hydrogen Review 2024",
        "https://www.iea.org/reports/global-hydrogen-review-2024",
        "Cost ranges (green gap 1.5–8 USD/kg today; 2030 NZE 2–9 USD/kg), electrolyser CAPEX, η annex.",
      ),
      std("DOE H2A Production Analysis", "https://www.hydrogen.energy.gov/", "Cash-flow LCOH methodology."),
      std("ISO 19880-1 / ISO/TS 19883", "https://www.iso.org/standard/61119.html", "Fuelling boundary & hydrogen quality."),
    ],
    example: {
      setup: "Alkaline 10 MW, 2,000 USD/kW, 5,000 FLH, η 68% LHV, electricity 40 USD/MWh. Second: SMR grey 1,000 kg/h, 8,000 h, gas 0.03 USD/kWh_LHV.",
      steps: [
        "ALK: output 1.02M kg/yr; electricity 40 GWh×0.04=1.60M USD/a; CRF·CAPEX 1.89M; stack ann. ≈0.18M; total ≈4.46 USD/kg — inside IEA green range 3.5–6.0.",
        "SMR grey: feedstock 43.9 kWh_LHV/kg×0.03=1.32 USD/kg + annualized plant ≈0.4 → ≈1.7 USD/kg — inside IEA grey 1.5–2.5; carbon ≈9.5 kgCO2e/kg.",
      ],
      result:
        "Both reference cases land inside the source-stated IEA ranges (B8.4 tolerance = published range). Grid-powered electrolysis at 0.23 kg/kWh EF ≈11.6 kgCO2/kg — worse than grey SMR.",
    },
    interpretation: [
      "Quote LCOH with pathway, FLH and electricity source — a bare USD/kg is meaningless.",
      "Stack replacement and utilization dominate green H2 economics; sensitivity-test both.",
      "Oxygen revenue must be flagged (it is optional and market-limited).",
    ],
    limitations: [
      "Pathway emission intensities are indicative — use CertifHy/RFNBO-certified values for claims.",
      "SOEC/AEM CAPEX presets are early-market indicative.",
    ],
  },

  {
    slug: "levelized-lcof",
    title: "LCOF — Levelized Cost of Fuels",
    module: "Addendum B · lcof",
    category: "Levelized costs",
    purpose:
      "Levelized cost of synthetic and biogenic fuels — e-methanol, e-kerosene (SAF), e-diesel, e-gasoline, synthetic methane, FT diesel, HVO, biodiesel, ethanol and ammonia-as-fuel — on an LHV energy basis (USD/MWh_LHV mandatory; USD/kg and USD/L secondary with cited density). Carbon source (DAC/biogenic/industrial), hydrogen feedstock cost (chainable from LCOH-H2) and multi-product allocation method are all explicit selections.",
    inputs: [
      {
        name: "Pathway",
        unit: "select",
        def: "e_methanol",
        required: true,
        desc: "Presets: LHV (MeOH 19.9, Jet/SAF 43.1, diesel 43.0, gasoline 44.0, CH4 50.0, NH3 18.6 MJ/kg), density, stoichiometric H2 & CO2/kg.",
      },
      {
        name: "Carbon source (mandatory)",
        unit: "select",
        def: "biogenic",
        required: true,
        desc: "DAC (energy-hungry, ~200–600 USD/tCO2 indicative) vs biogenic vs industrial CO2 — each with cost/EF profile coupling to the carbon module.",
      },
      {
        name: "Hydrogen cost & consumption",
        unit: "USD/kg, kg/kg",
        def: "3.5, 0.19",
        required: true,
        desc: "Chain from an LCOH-H2 scenario value; consumption presets are stoichiometric (MeOH 0.189, Sabatier 0.50, NH3 0.1765 kg/kg).",
      },
      {
        name: "Allocation method + product share (mandatory selection)",
        unit: "select, fraction",
        def: "energy, 1.0",
        required: true,
        desc: "Joint CAPEX+OPEX split by energy/mass/economic basis; allocated + co-product = joint total (consistency-tested ±0.1%).",
      },
      { name: "Certificates/blending revenue (optional)", unit: "USD/yr", def: "0", required: false, desc: "Mandate certificate credit stream." },
    ],
    formulas: [
      "LCOF = [CRF·CAPEX_alloc + OPEX_alloc + H2 + CO2 + electricity + biomass − certificates] / (AnnualProduction × LHV)",
      "USD/kg = LCOF × LHV_kWh/kg / 1000;  USD/L = USD/kg × density",
      "Allocation consistency: Σ allocated = joint annual cost (all methods)",
    ],
    standards: [
      std("IEA low-carbon fuel cost methodology", "https://www.iea.org/", "E-fuel/biofuel levelized-cost framing."),
      std(
        "Kocher et al., E&amp;ES 2026 (RSC LCOF context)",
        "https://doi.org/10.1039/D5EE05267J",
        "Capital-recovery + LHV-basis framework; multi-product allocation discipline.",
      ),
      std("ISO 8217 / EN 590 / EN 228 / ASTM D240", "https://www.iso.org/standard/61119.html", "Product specifications & heating-value testing."),
    ],
    example: {
      setup: "E-methanol 100 kt/yr, CAPEX 80M USD, H2 at 3.5 USD/kg (0.19 kg/kg), biogenic CO2 60 USD/t (1.375 t/t), electricity 0.8 kWh/kg at 0.05 USD/kWh.",
      steps: [
        "Feedstock = 0.665 (H2) + 0.0825 (CO2) + 0.04 (elec) = 0.7875 USD/kg → 78.75M USD/a.",
        "Joint ann. = CRF(7%,20)×80M = 7.55M; total ≈ 86.3M USD/a.",
        "Energy out = 552,778 MWh_LHV → LCOF ≈ 156 USD/MWh_LHV = 0.863 USD/kg = 0.684 USD/L.",
      ],
      result:
        "H2 feedstock is ~77% of e-methanol cost — LCOF tracks LCOH-H2 almost 1:1 (chaining matters). With an 80% main-product energy share, joint costs split 80/20 and the sum reconciles exactly.",
    },
    interpretation: [
      "Always state LHV basis and allocation method with the value.",
      "DAC-sourced fuels carry the CO2 cost + energy penalty in the open — compare against biogenic/industrial sourcing explicitly.",
      "Ammonia-as-fuel LCOF should reconcile with LCOA (USD/t ÷ 5.167 MWh/t).",
    ],
    limitations: [
      "Stoichiometric consumptions exclude recycle losses unless overridden.",
      "Certificate revenues are policy-dependent — keep them visible and optional.",
    ],
  },

  {
    slug: "levelized-lcow",
    title: "LCOW — Levelized Cost of Water",
    module: "Addendum B · lcow",
    category: "Levelized costs",
    purpose:
      "Levelized cost of product water for SWRO/MSF/MED desalination, electrodialysis/forward-osmosis class RO, wastewater (secondary/tertiary/potable reuse), well groundwater, river/surface water (potable/industrial/irrigation), produced water and brackish RO. Water SOURCE TYPE is mandatory and blocks calculation when missing (B10); the denominator is always product water, never feedwater.",
    inputs: [
      {
        name: "Source type (mandatory)",
        unit: "select",
        def: "seawater_swro",
        required: true,
        desc: "12 source pathways with presets (SEC, recovery, membrane/chemical/brine lines, CAPEX intensity).",
      },
      { name: "Product quality", unit: "select", def: "potable", required: true, desc: "Potable/industrial/irrigation treatment-level cost curve." },
      {
        name: "Capacity & capacity factor",
        unit: "m3/day, fraction",
        def: "100000, 0.92",
        required: true,
        desc: "Product = capacity × 365 × CF. Utilisation losses dominate LCOW over life (WaterTAP3).",
      },
      {
        name: "Recovery ratio",
        unit: "fraction",
        def: "0.45",
        required: true,
        desc: "SWRO 0.35–0.55; MSF ~0.2; denominator audited in trace (feed shown separately).",
      },
      {
        name: "Energy intensity + prices",
        unit: "kWh/m3, USD/kWh",
        def: "3.0, 0.07",
        required: true,
        desc: "SWRO whole-plant 2.5–4.0; MSF electric 2.8 + thermal ~60 kWh_th/m3. Well: computed from head/η.",
      },
      {
        name: "Membrane / chemicals / brine / sludge / biogas",
        unit: "USD/m3",
        def: "per preset",
        required: false,
        desc: "Recurring lines incl. biogas credit (wastewater) subtracted transparently.",
      },
      {
        name: "Method",
        unit: "select",
        def: "crf",
        required: false,
        desc: "CRF annuity or NPC form (off-grid/hybrid). CAPEX direct override or intensity × capacity.",
      },
    ],
    formulas: [
      "LCOW = [CRF·CAPEX + Annual_OPEX] / V_product  (NREL/WaterTAP3 convention)",
      "NPC: LCOW = C_NPC·CRF / V_served, C_NPC = CAPEX + PV(OPEX + replacements)",
      "Well pumping: E = rho·g·H/(3.6e6·eta) kWh/m3;  Feed = Product/recovery; Brine = Feed − Product",
    ],
    standards: [
      std("ISO 24510–24513", "https://www.iso.org/standard/61119.html", "Water/wastewater services assessment & benchmarking."),
      std("WHO Guidelines for Drinking-water Quality", "https://www.who.int/publications/i/item/9789240045064", "Product quality targets."),
      std(
        "NREL / NAWI WaterTAP3 pipe-parity",
        "https://www.osti.gov/servlets/purl/1840920",
        "LCOW = ((CAPEX×CRF)+OPEX)/annual yield; plant benchmarks (Ashkelon 0.53, Tampa 0.66, Carlsbad 1.61 USD/m3).",
      ),
      std("AWWA M36 / ISO 14046", "https://www.awwa.org/", "Loss control; water footprint coupling."),
    ],
    example: {
      setup: "SWRO 100,000 m3/day, CF 0.92, CAPEX intensity 1,400 USD/(m3/day), SEC 3.0 kWh/m3 at 0.07 USD/kWh. Second: well at 80 m head, η 0.65.",
      steps: [
        "Product = 33.58M m3/yr; CRF·CAPEX = 0.0858×140M = 12.01M USD/a (0.358/m3).",
        "Variable OPEX = 3×0.07 + 0.06 + 0.05 + 0.02 = 0.34 USD/m3 → 11.42M USD/a. LCOW = 23.43M/33.58M ≈ 0.70 USD/m3 — inside the published 0.4–1.0 utility range.",
        "Well: E = 1000×9.81×80/(3.6e6×0.65) = 0.335 kWh/m3 (formula replaces the SEC field).",
      ],
      result: "Denominator discipline: using feedwater (74.6M m3 at 45% recovery) would understate LCOW by 2.2× — the trace shows both volumes.",
    },
    interpretation: [
      "State source, product quality, recovery and whether intake/brine are inside the boundary.",
      "Thermal MSF/MED LCOW is dominated by the heat price — sensitivity-test steam cost.",
      "Wastewater LCOW nets the biogas credit; report gross and credit separately (trace does).",
    ],
    limitations: [
      "SEC/TDS relation is site-specific (temperature, fouling) — replace presets with plant data.",
      "Produced-water presets are indicative (highly variable chemistry).",
    ],
  },

  {
    slug: "levelized-lcoa",
    title: "LCOA — Levelized Cost of Ammonia",
    module: "Addendum B · lcoa",
    category: "Levelized costs",
    purpose:
      "Levelized cost of ammonia (USD/t_NH3) for green (PEM/ALK/SOEC electrolysis + Haber-Bosch), blue (SMR/ATR/coal + CCS) and grey pathways, centralized or decentralized. Hydrogen source (on-site chained from LCOH-H2 vs purchased) is a mandatory selection; ASU nitrogen and Haber-Bosch loop costs are explicit lines; blue pathways add CO2 capture + transport/storage.",
    inputs: [
      {
        name: "Pathway",
        unit: "select",
        def: "green_alkaline",
        required: true,
        desc: "Electrolyzer η/capex presets (green), NG consumption + captured CO2 (blue), emission-intensity presets (grey ~2,100, blue 350–700, green ~60 kg/t).",
      },
      {
        name: "H2 source (mandatory)",
        unit: "select",
        def: "on_site",
        required: true,
        desc: "On-site: electrolyzer CRF + stack annualization + electricity (LCOH-H2 chaining). Purchased: price field (or chained scenario value).",
      },
      {
        name: "Capacity & operating hours (mandatory)",
        unit: "t/day, h/yr",
        def: "2200, 8000",
        required: true,
        desc: "Annual output = capacity × hours/24 (≈733 kt/yr world-scale).",
      },
      {
        name: "H2 consumption",
        unit: "kg/t NH3",
        def: "176.5",
        required: true,
        desc: "Stoichiometric minimum 176.47 kg/t (3/17); purge losses via override (warning >195).",
      },
      {
        name: "ASU & Haber-Bosch",
        unit: "USD, kWh/t",
        def: "40M/120M; 300/750",
        required: true,
        desc: "Nitrogen via air separation (~823 kg N2/t NH3); HB loop compression/refrigeration + catalyst.",
      },
      {
        name: "NG, CCS, storage/transport",
        unit: "GJ/t, USD/tCO2, USD/t",
        def: "28, 60, 0",
        required: false,
        desc: "Blue: captured CO2 × (capture+transport+storage) cost (IRENA mitigation 60–90 USD/tCO2).",
      },
    ],
    formulas: [
      "LCOA = [CRF·CAPEX + OPEX + H2 + N2(ASU) + HB energy + NG + CCS + storage] / t_NH3/yr",
      "On-site green H2 unit cost = [CRF·EL-CAPEX + stack ann. + kWh×price] / (33.333/η kWh per kg basis)",
      "Co-product allocation (joint CAPEX) by selected basis — never silent",
    ],
    standards: [
      std(
        "IRENA/AEA Innovation Outlook: Renewable Ammonia (2022)",
        "https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2022/May/IRENA_Innovation_Outlook_Ammonia_2022.pdf",
        "Grey 110–340, blue 170–465, green ~720 USD/t best sites; H2 ≈90% of green cost.",
      ),
      std("IEA ammonia cost methodology", "https://www.iea.org/", "Pathway cost framing."),
      std("DOE H2A", "https://www.hydrogen.energy.gov/", "Cash-flow LCOA methodology."),
      std("ISO 5789 / ISO 710", "https://www.iso.org/standard/61119.html", "Anhydrous ammonia specification."),
    ],
    example: {
      setup: "Grey SMR 2,200 t/day @8,000 h, NG 28 GJ/t at 5 USD/GJ. Second: green with purchased H2 at 3.5 USD/kg.",
      steps: [
        "Grey: NG 140 USD/t + ASU/HB annualized ≈ 31 + energy ≈ 42 + catalyst/fixed ≈ 8 → ≈209 USD/t (IRENA grey band 110–340 ✓).",
        "Green purchased: H2 176.5×3.5 = 618 USD/t of the ≈687 USD/t total — near IRENA's ~720 best-site figure; on-site at 40 USD/MWh power undercuts purchased (test-verified).",
        "Blue SMR adds ≈1.6 tCO2/t × 60 USD/t CCS on top of grey fuel route while cutting intensity 2,100→~500 kg/t.",
      ],
      result: "Hydrogen dominates green LCOA (~90% per IRENA) — chaining a cheaper LCOH-H2 scenario is the fastest decarbonisation lever.",
    },
    interpretation: [
      "State H2 source and price basis with every LCOA value.",
      "Blue ammonia economics hinge on capture rate + CO2 transport/storage access — test both.",
      "Flexible (renewable-coupled) plants trade utilization for power price — hours are mandatory inputs for a reason.",
    ],
    limitations: [
      "NG/coal consumption presets are indicative by route — replace with licensor data.",
      "Electrolysis sizing must match H2 demand at the chosen hours (check trace annual_h2_kg).",
    ],
  },

  {
    slug: "levelized-lcoex",
    title: "LCOEx — Levelized Cost of Exergy",
    module: "Addendum B · lcoex",
    category: "Levelized costs",
    purpose:
      "The unifying thermodynamic metric (Kocher et al., Energy & Environmental Science 2026): cost per unit of useful energy — exergy. Electricity has exergy factor 1 (LCOEx = LCOE); heat at temperature T has f_e = 1 − T0/T; fuels/chemicals carry Szargut chemical exergy. LCOEx chains any upstream metric (LCOE/LCOH/LCOW/LCOF/LCOA) as its input cost and divides by exergetic efficiency, enabling the only legitimate comparison across heat, work, fuels, hydrogen, ammonia and water. The exergy factor and reference environment (T0, p0) are ALWAYS displayed with the value (B10).",
    inputs: [
      {
        name: "Output form (mandatory)",
        unit: "select",
        def: "heat",
        required: true,
        desc: "Electricity/work (f_e=1), heat (Carnot), fuel/chemical (Szargut table), water separation (negligible content exergy).",
      },
      {
        name: "Reference environment T0, p0 (mandatory, defaults cited)",
        unit: "K, bar",
        def: "298.15, 1.01325",
        required: true,
        desc: "Szargut reference environment; sensitivity is automatic — higher T0 lowers f_e for heat and raises LCOEx.",
      },
      {
        name: "Substance (fuels)",
        unit: "select",
        def: "hydrogen",
        required: false,
        desc: "Szargut Model II: H2 32.53, CH4 14.40, NH3 5.511, MeOH 6.26, EtOH 8.19 kWh_ex/kg.",
      },
      {
        name: "Upstream LCOEx_in (chained)",
        unit: "USD/kWh_ex",
        def: "0 (use energy-cost field)",
        required: false,
        desc: "From from-upstream endpoint (saved scenario ÷ its f_e) or direct value; alternative: input cost per energy unit ÷ f_e.",
      },
      {
        name: "Exergetic efficiency η_ex (mandatory)",
        unit: "fraction",
        def: "0.7",
        required: true,
        desc: "Exergy out ÷ exergy in for the conversion process.",
      },
      {
        name: "Annual output + system CAPEX/OPEX",
        unit: "kWh or kg/yr, USD",
        def: "per schema",
        required: true,
        desc: "System term = CRF·(CAPEX + PV(OPEX))/Ex_out_annual.",
      },
    ],
    formulas: [
      "Source: LCOEx = LCOE / f_e   (electricity: f_e = 1 → LCOEx = LCOE exactly)",
      "Heat: f_e = 1 − T0/T_out;  Ex_heat = Q × f_e",
      "System: LCOEx_out = LCOEx_in/η_ex + CRF·(CAPEX + Σ OPEX_t/(1+r)^t)/Ex_out",
      "Fuel: Ex = m × ex_specific (Szargut);  Water content exergy ≈ 0.0139 kWh/m3 (negligible)",
    ],
    standards: [
      std(
        "Kocher et al., Energy Environ. Sci. 2026, 19, 460–477",
        "https://doi.org/10.1039/D5EE05267J",
        "Framework, eqn (1)–(2), Table 1 fuel LCOEx (NG 1.37, grey H2 2.60, grey NH3 8.53 cents/kWh_ex); moderate/high-grade heat LCOEx ≈ electricity (5–10 c), low-grade heat >50 c/kWh_ex.",
      ),
      std(
        "Szargut, Morris & Steward (1988)",
        "https://www.iso.org/standard/61119.html",
        "Chemical exergy Model II values (H2 236,100; CH4 831,650; NH3 337,900 kJ/kmol).",
      ),
      std("ISO 13602-2:2006", "https://www.iso.org/standard/61119.html", "Exergy principles for energywares."),
    ],
    example: {
      setup: "Electricity identity: LCOE 5.5 c/kWh_ex with f_e=1. Heat identity: LCOH 6 c/kWh_th. Chains: NG market price from Kocher Table 1.",
      steps: [
        "Electricity: LCOEx = 0.055/1.0 = 0.055 USD/kWh_ex exactly (test ±0.1%).",
        "Heat at 130 °C (403.15 K): f_e = 1 − 298.15/403.15 = 0.2604 → LCOEx = 0.06/0.2604 ≈ 0.2688 USD/kWh_ex at η_ex=1 (test-verified). At 50 °C f_e=0.0775 → 0.774; at 400 °C f_e=0.557 → 0.108.",
        "Kocher NG: 19.73 c/kg ÷ 13.889 kWh_LHV/kg = 1.421 c/kWh_LHV; ÷ f_e (14.40/13.889=1.037) = 1.37 c/kWh_ex ✓ Table 1 reproduced (±2%).",
      ],
      result:
        "Moderate/high-grade heat has LCOEx comparable to electricity (Kocher finding); low-grade heat is intrinsically expensive exergy — an LCOH ranking flips once exergy-weighted.",
    },
    interpretation: [
      "Never present LCOEx without f_e and the reference environment (T0, p0) — the UI enforces this.",
      "LCOEx ≥ LCOEx_in always (system costs + irreversibility) — a value below the input signals a boundary error.",
      "Use LCOEx to compare a heat pump, boiler, electrolyzer and desalination unit on one axis; use LCOH/LCOW etc. for product pricing.",
    ],
    limitations: [
      "Chemical-exergy conventions differ (Szargut Model I/II; Kocher's H2 value 38.5 vs Szargut 32.5 kWh_ex/kg reflects HHV-basis choice) — EEFA uses Szargut Model II (LHV-consistent) and documents the delta.",
      "Water product exergy content is ~zero; desalination comparisons must chain the INPUT exergy (electricity/heat) through η_ex, not the product content.",
    ],
  },
];

export const HELP_INDEX = HELP_FULL.map((h) => ({ slug: h.slug, title: h.title, module: h.module, category: h.category }));
export const GLOSSARY: Record<string, string> = {
  LCOE: "Levelised cost of electricity — discounted lifetime cost per discounted MWh (USD/MWh).",
  VALCOE: "Value-adjusted LCOE (IEA): LCOE corrected for energy/capacity/flexibility system value.",
  LCOS: "Levelised cost of storage — USD per MWh discharged.",
  CRF: "Capital recovery factor: r(1+r)^n/((1+r)^n − 1).",
  CFADS: "Cash flow available for debt service (EBITDA − cash tax − ΔWC).",
  DSCR: "Debt service coverage ratio = CFADS ÷ debt service (≥1.20x typical covenant).",
  LLCR: "Loan-life coverage ratio = PV(CFADS over remaining loan life) ÷ outstanding debt.",
  WACC: "Weighted average cost of capital — EN 17463 calculation (imputed) rate.",
  CAPM: "Cost of equity = risk-free + β·equity risk premium (+ country premium).",
  ENPV: "Expanded NPV including real-option flexibility.",
  CCP: "ICVCM Core Carbon Principle label (programme + methodology two-tick).",
  MRV: "Monitoring, Reporting, Verification (Verra/Gold Standard project cycle).",
  DACCU: "Direct Air Capture & Utilisation/Storage — requires direct measurement.",
  "MOI/MOU": "Mitigation Outcome Interest/Unit (BIS Genesis tokenised carbon forward/unit).",
  EPBT: "Energy payback time: embodied energy ÷ annual generation.",
  SCC: "Social cost of carbon (externality price used in Social LCOE).",
  "SSP/RCP": "Shared Socio-economic Pathway / Representative Concentration Pathway (IPCC AR6).",
  ELCC: "Effective load-carrying capability (capacity credit concept).",
  "ITC/PTC": "Investment / Production tax credit.",
  CBDC: "Central bank digital currency (settlement asset in the simulation).",
  DvP: "Delivery-versus-payment (atomic exchange of credits for CBDC).",
  eTEA: "Environmental techno-economic assessment (ISO/TS 14076).",
};
