\---

name: eefa-calc-lcoe

description: Implements LCOE, VALCOE, Firm LCOE, LCOS, and energy-carrier savings (water, electricity, gas, heat, cooling) with OECD-NEA/EPRI and IEA methodology and reference-value tests.

\---



\# EEFA Core Energy Valuation Module



\## Purpose

Compute all energy-valuation indicators and energy-carrier savings, with tests against

published reference values.



\## Standards applied

\- OECD-NEA/EPRI — LCOE methodology

\- IEA — VALCOE methodology

\- ISO/TS 14076 — documentation of assumptions



\## Formulas (implement in `backend/app/modules/energy\_valuation/formulas.py`)



\*\*LCOE:\*\*

```



LCOE = \[ Σ\_{t=0..N} (CAPEX\_t + OPEX\_t + Fuel\_t + Carbon\_t) / (1+r)^t ]

/ \[ Σ\_{t=0..N} E\_t / (1+r)^t ]



```



\*\*VALCOE:\*\* = (Energy value × Energy) + (Capacity value × Capacity) + (Flexibility value × Flexibility) − LCOE\_cost\_basis; implement per IEA definitions with explicit energy/capacity/flexibility components.



\*\*Firm LCOE:\*\* LCOE recomputed including storage, overbuild, and complementarity costs.



\*\*LCOS:\*\* `Σ (CAPEX + OPEX + Charging) / Σ Discharged energy`, discounted.



\*\*Savings:\*\* `(Baseline\_carrier − Project\_carrier) × Price\_carrier`, discounted, per carrier (water, electricity, gas, heat, cooling).



\## Steps



\### Step 1 — Schemas (Pydantic v2)

Define `TechnologyInput` (capacity, CAPEX, OPEX, lifetime, discount rate, capacity factor

or hourly profile, fuel curve, carbon cost) and `SavingsInput` for each carrier.



\### Step 2 — Formula implementation

Pure functions in `formulas.py`, no I/O, fully unit-testable.



\### Step 3 — Technology presets

Load default parameters from `docs/RESEARCH\_FOUNDATION.md` into a preset registry so

users start from cited defaults.



\### Step 4 — Reference-value tests

Create `tests/test\_lcoe\_reference.py` with golden datasets from OECD-NEA/EPRI and IEA

published LCOE values. Assert computed LCOE within ±2% (or the source's stated tolerance).



\### Step 5 — Expose API

`POST /api/v1/lcoe/run`, `POST /api/v1/valcoe/run`, `POST /api/v1/lcos/run`,

`POST /api/v1/savings/run` — all returning the calculation trace (intermediate values)

so the reporting module can drill down.



\### Step 6 — Help content

Call `describe()` so the Help Center gets formulas, standards, worked examples.



\## Acceptance criteria

\- Unit tests pass for all technologies

\- Reference-value tests pass within tolerance

\- Every endpoint returns a calculation trace

\- Help Center content generated for this module

\- `STANDARDS.md` updated with the standards mapping



\## Output artifacts

\- `backend/app/modules/energy\_valuation/`

\- `backend/tests/test\_lcoe\_reference.py`

```



