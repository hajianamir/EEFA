\---

name: eefa-calc-finance

description: Implements finance and investment appraisal — NPV, IRR, MIRR, Payback, B/C, WACC, DSCR/LLCR, debt sculpting, tax/depreciation, inflation, multi-currency, and management KPIs (ROIC, Hurdle Rate).

\---



\# EEFA Finance Module



\## Purpose

Deliver the complete investment appraisal and project-finance engine.



\## Standards applied

\- EN 17463 (VALERI) — NPV, IRR, WACC, sensitivity

\- ISO/TS 14076 — documentation

\- IFRS 9 / IFRS 7 — inputs to reporting (schedule disclosures)



\## Indicators

\- NPV, IRR, MIRR, Payback, Discounted Payback, B/C Ratio

\- WACC per EN 17463

\- Annual DSCR = CFADS / Debt Service; minimum DSCR; safety margin; LLCR

\- Debt sculpting / sizing; repayment schedule; variable interest rates

\- Tax \& depreciation (linear, declining); ITC/PTC; income tax

\- Inflation (separate for costs and revenues); multi-currency

\- Working capital

\- Green finance instruments (green bonds, guarantees, insurance)

\- \*\*KPIs\*\*: ROIC, MIRR, Discounted Payback, IRR vs Hurdle Rate, DSCR profile, LLCR



\## Steps



\### Step 1 — Cash flow engine

`backend/app/modules/finance/cashflow.py` — build annual cash flow from CAPEX, OPEX,

fuel, carbon cost, carbon revenue, savings, incentives, tax, debt.



\### Step 2 — Project-finance engine

`project\_finance.py` — debt sizing, DSCR schedule, sculpted repayments, LLCR,

interest during construction.



\### Step 3 — Tax engine

`tax.py` — depreciation methods, ITC/PTC, jurisdiction-agnostic rules (pluggable).



\### Step 4 — Multi-currency / inflation

`inflation.py` — parameterized per cost/revenue stream; currency converter with

configurable FX curves.



\### Step 5 — Reference tests

\- NPV/IRR/MIRR/Payback against textbook examples

\- DSCR against a published project-finance example

\- WACC against EN 17463 examples

\- Inflation/multi-currency against hand-computed cases



\### Step 6 — Event integration

Subscribe to `lcoe.completed`, `carbon.completed`, `savings.completed` events and

recompute aggregated indicators.



\## Acceptance criteria

\- All indicator functions are pure and unit-tested

\- Reference tests pass

\- KPIs exposed via `GET /api/v1/finance/kpis/{scenario\_id}`

\- Help Center documents every formula



\## Output artifacts

\- `backend/app/modules/finance/`

\- `backend/tests/test\_finance.py`

```



