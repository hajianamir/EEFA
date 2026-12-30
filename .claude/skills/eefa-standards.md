\---

name: eefa-standards

description: Produces the standards-to-module compliance map (docs/STANDARDS.md) and the machine-verifiable compliance report (docs/COMPLIANCE\_REPORT.md).

\---



\# EEFA Standards Compliance



\## Purpose

Guarantee that every module is traceable to an international standard and that

compliance is machine-verifiable via tests.



\## Prerequisites

\- `docs/RESEARCH\_FOUNDATION.md` from `eefa-research`



\## Steps



\### Step 1 — Build the standards map

Create `docs/STANDARDS.md` with a table:



| Standard | Edition | Publisher | Modules | Requirement summary | Evidence (test ID) |

|---|---|---|---|---|---|



Cover at minimum:

\- ISO/TS 14076 (eTEA) — data documentation, economic analysis, assumptions

\- EN 17463 (VALERI) — NPV, IRR, WACC, sensitivity

\- OECD-NEA/EPRI — LCOE methodology

\- IEA — VALCOE

\- ICVCM CCP + Verra VCS + Gold Standard — carbon module

\- BIS Project Genesis + national CBDC guidelines — CBDC settlement

\- IFRS 9 / IFRS 7 (incl. Dec 2024 amendments, eff. 1 Jan 2026) — reporting

\- IPCC SSP/RCP — climate resilience

\- WCAG 2.2 AA + EN 301 549 — frontend accessibility

\- ISO/IEC 25010 — software quality



\### Step 2 — Build the compliance report skeleton

Create `docs/COMPLIANCE\_REPORT.md` with a row per requirement, each pointing to a

specific test function name in `backend/tests/` or `frontend/tests/`. This makes

compliance \*\*machine-checkable\*\*.



\### Step 3 — Enforce in CI

Add a `scripts/check\_compliance.py` that parses `COMPLIANCE\_REPORT.md` and verifies

every referenced test exists and passes. Wire it into the test loop (`eefa-testing`).



\### Step 4 — Update after each module

Whenever a module is added or changed, update both files and re-run compliance.



\## Acceptance criteria

\- Every PROMPT.md §2 standard appears in `STANDARDS.md`

\- Every `STANDARDS.md` requirement maps to a named test

\- `scripts/check\_compliance.py` exits 0 when all referenced tests pass



\## Output artifacts

\- `docs/STANDARDS.md`

\- `docs/COMPLIANCE\_REPORT.md`

\- `scripts/check\_compliance.py`

```



