\---

name: eefa-calc-risk

description: Implements quantitative risk (sensitivity, Monte Carlo, VaR/CVaR), Real Options Valuation (decision trees, ENPV), pro-forma statements, and scenario comparison.

\---



\# EEFA Risk \& Decision Module



\## Purpose

Quantify uncertainty and managerial flexibility, and produce decision-grade financials.



\## Steps



\### Step 1 — Sensitivity

\- One-way tornado charts

\- Multi-way (tornado, spider)

\- Driver analysis: which input drives the most variance



\### Step 2 — Monte Carlo

\- Configurable input distributions (normal, lognormal, triangular, uniform, empirical)

\- Seedable RNG for reproducibility

\- Output distribution for NPV, IRR, LCOE

\- VaR and CVaR at configurable confidence levels (95%, 99%)

\- Live progress via WebSocket (`montecarlo.progress` events)

\- Save full run metadata for audit trail



\### Step 3 — Real Options Valuation

\- Decision tree data model with decision, chance, terminal nodes

\- Backward induction, EMV calculation

\- Preset templates: deferral, expansion, contraction, abandonment

\- Output expanded NPV (ENPV)



\### Step 4 — Pro-forma statements

\- Projected income statement, cash flow statement, balance sheet per scenario

\- Side-by-side comparison view feeding into reporting



\### Step 5 — Scenario manager

\- Clone base scenario, modify parameters, run, save

\- Support dozens of scenarios with fast comparison



\### Step 6 — Reference tests

\- Monte Carlo against a known distribution test

\- ROV against a textbook decision tree

\- VaR/CVaR against hand-computed examples



\## Acceptance criteria

\- Monte Carlo runs are reproducible with the same seed

\- VaR/CVaR computed at 95% and 99%

\- Decision tree backward induction matches textbook example

\- Pro-forma statements balance (assets = liabilities + equity)

\- Scenario comparison renders side-by-side in UI



\## Output artifacts

\- `backend/app/modules/risk/`

\- `backend/app/modules/rov/`

\- `backend/app/modules/scenarios/`

\- `backend/tests/test\_risk.py`

```



