# Milestone report — Phase A: Stabilize the financial core (D1–D15)

Date: 2026-12-30 · Branch: `arena/f3e245a4-eefa` · Status: **complete, awaiting approval** (§9 milestone rule — Phases B–E not started)

## What was built
- **Strict schemas** (`backend/app/modules/schemas.py`): Pydantic v2 `FinanceInput`
  (`extra="forbid"`, unit-aware names, range validators). `build_cashflow` validates
  through it: unknown/misspelled keys, unknown technology, and out-of-range values
  now raise clear English errors (HTTP 422 via a minimal ValueError handler; full
  error envelope is Phase B). Project-metadata pass-through keys are whitelisted
  explicitly and recorded in the trace.
- **Finance rewrite** (`finance.py`): saving-measure CAPEX as a project use (D1);
  single CFADS definition — EBITDA − taxes paid (income tax on EBT after interest
  and withholding-cost, plus withholding tax) − ΔWC − ΔReserves — used for both
  sculpting (fixed-point iteration on the interest path) and DSCR reporting (D2;
  live sculpted min-DSCR = 1.3000 at target 1.30); FIFO tax-loss ledger with
  configurable expiry/utilisation cap (D3); real income/cash-flow/balance
  statements with sources=uses opening identity, retained-earnings roll-forward
  and balance check = 0 every period incl. grants/ITC, construction+VAT+DSRA,
  asset-sale and monthly cases (D4); D5 components: construction + capitalised
  IDC + commitment fees, DSRA/MRA, insurance/land-lease/contract-O&M with own
  escalations, PPA/merchant/capture-price curves, curtailment & availability/
  forced outage, capacity + ancillary revenue, multi-rate inflation, FX
  multi-currency, VAT (recoverable bridge or capitalised), withholding tax,
  mid-year convention, quarterly/monthly periods, multi-tranche & floating-rate
  debt, DSCR covenants (lock-up/default) with equity cure, asset sale with
  recapture taxation, decommissioning as distinct terminal outflow (provision
  accounting so the balance identity holds), WC components, generic other
  revenue/cost items and green-finance fees; robust `irr_all` + XIRR with real
  dates + mid-year discounted payback (D12).
- **Valuation**: screening LCOE explicitly labeled "indicative, pre-tax,
  pre-financing"; new **bankable post-tax levered LCOE** (equity-NPV-zero price,
  tax after interest, loss carryforward, depreciation, annuity debt,
  decommissioning/salvage) reducing exactly to screening at tax=0/debt=0 and
  landing at 85.5 USD/MWh for OECD-NEA/EPRI 2025 NOAK nuclear inputs
  (overnight 5,502 USD/kW; published median 81, range 56–87) (D6). VALCOE keeps
  the IEA adjustment structure, uses supplied absolute flexibility values when
  present, otherwise is returned as `indicative_heuristic` with no standards
  claim and an on-screen disclaimer. Firm LCOE gains a documented simplified
  firming model (annual-energy balance, storage sized by cycles/duration) or
  the same heuristic label. LCOS is now discounted PV-costs/PV-energy with
  degradation and replacement scheduling, reducing to the old annuity formula
  at degradation=0 (D7).
- **Carriers/savings**: every carrier declares `savings_driver` and delegates
  `monetize_year1` / `driver_saved` / `co2e_avoided_t` (D9). Compressed air's
  driver is compressor kWh (tariff USD/kWh; emissions kWh × grid EF). Water
  models kWh/m³ before/after: energy savings are monetized at the electricity
  tariff when supplied and emissions follow kWh saved × grid EF; legacy
  volume-only calls keep prior behaviour. D8's volume-effect bug in
  `energy_saved_kwh` is fixed (golden updated with reason). Finance-ready lines
  carry driver-consistent qty×price, canonical quantities separately, and
  `capex_measure_usd` per line (feeds D1). Water `"label:"` typo fixed at source.
- **Risk**: sensitivity validates parameters (resolving technology defaults,
  never 0), adds spider series, two-way grid and driver analysis (D14);
  Monte Carlo with Gaussian-copula correlation, histogram counts, VaR/CVaR
  95/99 as documented signed loss units (+ magnitude clamps) from the full
  distribution, NPV/IRR/screening-LCOE/min-DSCR distributions, lognormal guard,
  Geweke convergence diagnostics, seeded reproducibility (D13).
- **Carbon**: registry moved to `docs/carbon/methodologies.yaml` (11 entries,
  versioned, source URLs, applicability; approval dates honestly null +
  `seed_unverified` until rechecked against ICVCM — no fabricated dates),
  validated by `methodologies.schema.json` in tests; `direct_measurement=None`
  default with removal blocking; methodology-specific buffer/uncertainty where
  transcribed, documented EEFA defaults + warnings otherwise (D15). CBDC is now
  a state machine (draft→validated→escrowed→settled→reconciled→audited) with
  escrow lock, atomic DvP, reconciliation report, deterministic token ids,
  labeled "settlement simulation" in outputs.
- **Frontend (minimal, Phase-C rebuild later)**: VALCOE/Firm pages render the
  backend heuristic/firming-model disclaimers; Help articles updated (screening
  label, loss carryforward, single CFADS, carbon caps, correlation support).

## Tests run (self-correction loop, `logs/test-loop.log`)
- `pytest backend/tests/` → **113 passed** (71 legacy + 42 new Phase-A regressions
  in `backend/tests/test_phase_a.py`).
- `ruff check --select F,E9` on Phase-A modules → clean (dead code removed).
- `npm run build` → success.
- Live smoke: sculpted cashflow min-DSCR 1.3000 & balance 0.0; screening/heuristic
  labels in API responses; carbon removal guard 422; typo-key 422; levelized
  regression (6 metrics) intact; finance/valcoe/firm/proforma/levelized pages 200.
- Bugs found & fixed during the loop: deferred-grant double-decrement, NPV
  overflow on 300-period series, sculpting interest indexing, asset-sale disposal
  accounting, measure-asset PPE booking, sensitivity validation order.

## Standards satisfied (with links to COMPLIANCE_REPORT.md)
EN 17463 (NPV-primary, single CFADS, sensitivity), OECD-NEA/EPRI 2025 (bankable
band test), IEA VALCOE structure (energy/capacity adjustments; flexibility only
when system values supplied), IEA GHR / IRENA anchors retained for carriers,
ICVCM CCP guardrails + registry, ISO 80000 unit discipline in drivers.

## Open questions / explicitly deferred (later phases)
- Phase B (D16–D22): package restructure into modules with service/repository/
  migrations, real Outbox dispatcher, SQLAlchemy+Alembic/PostgreSQL path, JWT/RBAC,
  router split, structured logging, version single-source-of-truth.
- Phase C (D23–D28): Tailwind/shadcn/Radix/TanStack/Plotly/forms stack, design
  tokens, component library, full WCAG program.
- Phase D (D29–D33): structured assumptions registry YAML (D30), claims matrix,
  coverage gates/CI scans (mypy strict, bandit, audits, Playwright execution),
  `scripts/check_compliance.py`.
- Structured citations remain partly string-based outside carbon/valuation
  (Phase D); carbon registry entries are `seed_unverified` pending ICVCM recheck.

**Paused for approval before Phase B.**
