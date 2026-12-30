# Phase A remediation plan — Stabilize the financial core (D1–D15)

Date: 2026-12-30 · Branch: `arena/f3e245a4-eefa` · Scope: Phase A only (per §9
milestone rule: pause after Phase A for approval before Phase B).

## Audit confirmation (2026-12-30, code read directly)

| Defect | Confirmed evidence in current code |
|---|---|
| D1 | `finance.build_cashflow` never reads `capex_measure_usd` from carrier lines; `aggregate_savings` computes it but Finance ignores it |
| D2 | Sculpted sizing taxes `(eb - dep)` (no interest); rows tax EBT after interest → DSCR mismatch |
| D3 | Comment in code: "tax losses carried forward are ignored"; `tax = max(0, ebt*rate)` |
| D4 | `balance_check_last_year` formula omits equity/debt credits at t=0; cash starts at 0 with no sources=uses identity |
| D5 | No construction/IDC/DSRA/MRA/commitment/insurance/land/contract-O&M/multi-rate/multi-currency/VAT/WHT/PPA-merchant curves/curtailment/availability/capacity+ancillary revenue/mid-year/sub-annual/XIRR/multi-tranche/floating/covenants/asset-sale-recapture/decommissioning/WC components/green-finance lines |
| D6 | `valuation.lcoe` is the screening formula only, unlabeled |
| D7 | `valcoe` invents `flex_base` from a peaking plant; `firm_lcoe` is an adder heuristic; `lcos` has no degradation/replacement |
| D8 | `CarrierBase.calculate`: `co2e = net * EF` (fixed EF); water energy savings not monetized; compressed-air EF per Nm³ context-dependent |
| D9 | Base always `year1 = net * tariff_year1`; compressed air hacks an override after the generic calc (`calculate` override with placeholder tariff 0) |
| D10 | `build_cashflow(inp: dict)` with `.get` defaults; unknown technology silently → `{}` defaults |
| D11 | No range validation (capacity 0, CF>1, life≤0, discount≤−1, debt_fraction>1 accepted) |
| D12 | Single bisection IRR on [−0.99, 10]; no multiple-IRR detection, no XIRR, payback not mid-year aware |
| D13 | MC histogram `count: None`; VaR = −p5 (can be negative); CVaR filters downside first; LCOE not distributed; no correlation/convergence; lognormal crashes for mean≤0 |
| D14 | `sensitivity` uses `float(m.get(p, 0))` (missing param = no-op); no two-way/driver analysis |
| D15 | `direct_measurement=True` default; hardcoded methodology dict, no URL/version/dates; fixed 30%/5% deductions; CBDC is a hash chain with no state machine/escrow |

Additional defects found during audit (to fix in Phase A):
- `CarrierBase.energy_intensity` savings use `(ei_b − ei_p) × project_consumption`, missing the volume effect (should be baseline energy − project energy).
- Water `ALT` contains a `"label:"` typo key (patched at import today; fix at source).
- `finance.build_cashflow` releases working capital inconsistently between equity/project series (project CF adds back `rows[-1].working_capital` after it was already zeroed).
- `main.py` FastAPI version `1.0.0` vs README `v1.3.0` (version single-source-of-truth is Phase B/D22; noted here, fixed in Phase B).

## Implementation order (Phase A)

1. `backend/app/modules/schemas.py` — Pydantic v2 strict models (`extra="forbid"`) for
   cash-flow inputs; `build_cashflow` validates ranges + unknown technology + unknown
   keys (documented project-metadata pass-through keys only).
2. `finance.py` rewrite — one CFADS definition (EBITDA − taxes paid incl. interest
   deduction & WHT − ΔWC ± reserves) used for sculpting **and** DSCR; iterative
   sculpting fixed-point so sized DSCR = reported DSCR; D1 measure CAPEX in uses;
   tax-loss ledger with configurable expiry + utilisation cap; construction + IDC;
   DSRA/MRA; PPA/merchant/capacity/ancillary revenue; curtailment/availability;
   insurance/land/contract O&M with own escalations; VAT; multi-currency (fx);
   sub-annual periods; mid-year convention; multi-tranche/floating debt;
   covenants + equity cure; asset sale + recapture; decommissioning as distinct
   terminal outflow; real income/cash-flow/balance statements with balance
   check = 0 (±0.01) every year; robust IRR (all roots) + XIRR with real dates.
3. `valuation.py` — LCOE screening explicitly labeled; new bankable post-tax
   levered LCOE (bisection on price, equity-NPV=0) with textbook + OECD-NEA/EPRI
   2025 nuclear band tests; VALCOE IEA structure with absolute flexibility values
   or explicit *indicative heuristic* label; Firm LCOE firming model or heuristic
   label; LCOS with degradation + replacement/augmentation (discounted).
4. Carriers (`carriers/base.py` + water + compressed air) — explicit
   `savings_driver` + delegated `monetize_year1()` / `co2e_avoided_t()`;
   water energy-intensity monetized at electricity tariff and emissions from
   kWh saved × grid EF; compressed-air driver = kWh. `savings.aggregate_savings`
   finance lines carry driver quantity/unit/price + `capex_measure_usd` per line.
5. `risk.py` — validated sensitivity (missing/non-numeric raises), two-way grid,
   driver analysis; Monte Carlo with Gaussian-copula correlation, histogram
   counts, VaR/CVaR 95/99 as documented loss magnitudes from the full
   distribution, NPV/IRR/LCOE/min-DSCR distributions, lognormal guard,
   convergence diagnostics, seeded reproducibility.
6. `carbon.py` + `docs/carbon/methodologies.yaml` (+ JSON Schema) —
   `direct_measurement=None` default and blocking for removals; registry with
   version/approval/validity/URL/applicability; methodology-specific
   buffer/uncertainty (warn, not error, outside ranges); CBDC settlement state
   machine (draft→validated→escrowed→settled→reconciled→audited) with atomic
   DvP + escrow + reconciliation report, labeled "settlement simulation".
7. Tests `backend/tests/test_phase_a.py` (one regression per defect) + full-suite
   re-run; update goldens only where the remediation intentionally changes the
   (previously wrong) number, with the reason recorded.
8. Docs — Help Center finance/valuation/carbon/risk entries updated; this plan +
   milestone report `phase-a-financial-core.md`; STOP for approval (§9).

## Explicit non-goals this phase (later phases per spec)

- Package restructure / import-linter / PostgreSQL / JWT / routers (Phase B, D16–D22).
- Tailwind/shadcn/Plotly/TanStack frontend rebuild (Phase C, D23–D28).
- Coverage gates/CI scans (Phase D, D31–D32) — local loop only (`logs/test-loop.log`).
