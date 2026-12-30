\---

name: eefa-calc-carbon

description: Implements the carbon module — net removal/reduction (tCO₂e), ICVCM CCP compliance, Verra/Gold Standard MRV, carbon economics, and CBDC settlement simulation per BIS Project Genesis.

\---



\# EEFA Carbon Module



\## Purpose

Quantify carbon removal/reduction and its economic value, enforce quality standards,

and simulate tokenized CBDC settlement of carbon credits.



\## Standards applied

\- ICVCM Core Carbon Principles (CCPs)

\- Verra VCS, Gold Standard — methodologies, additionality, uncertainty deduction,

&#x20; direct-measurement requirements for DACCU/nature-based

\- BIS Project Genesis + national CBDC guidelines (e.g., T/SZFCC 013-2025)



\## Steps



\### Step 1 — Methodology registry

`backend/app/modules/carbon/methodologies.py` — a registry that \*\*only\*\* accepts

CCP-approved methodologies. Reject anything else with a clear error message.



\### Step 2 — Carbon quantity

```



Net\_tCO2e = Baseline − Project − Leakage − UncertaintyDeduction



```

For DACCU / nature-based removal: require \*\*direct measurement\*\* inputs and reject

sample-based estimates (per Gold Standard / Verra 2024–2025 rules).



\### Step 3 — Economics

\- `CarbonRevenue = Net\_tCO2e × CarbonPrice`

\- Model issuance/verification costs

\- Integrate revenue into NPV and VALCOE via the finance module (event-driven)



\### Step 4 — MRV workflow

Structured monitoring/reporting/verification data model with timestamps, verifier ID,

and audit trail entries.



\### Step 5 — CBDC settlement simulation

\- Model tokenization of credits (1 token = 1 credit, unique ID)

\- Smart-contract settlement simulation per BIS Project Genesis

\- Record settlement status, counterparties, timestamps, transparency report

\- Do NOT perform real blockchain writes without explicit user authorization



\### Step 6 — Reference tests

\- Test against published methodology worked examples (Verra/Gold Standard)

\- Test additionality and uncertainty deduction logic

\- Test CBDC settlement state machine (pending → escrowed → settled)



\### Step 7 — Help content

Describe methodology selection rules, formulas, and rejection criteria.



\## Acceptance criteria

\- Non-CCP methodologies are rejected with a clear message

\- DACCU requires direct-measurement fields

\- Carbon revenue flows into NPV/VALCOE calculations (integration test)

\- CBDC settlement state machine tested

\- Help Center covers the module with formulas and standards



\## Output artifacts

\- `backend/app/modules/carbon/`

\- `backend/tests/test\_carbon.py`

```



