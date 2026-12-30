\---

name: eefa-testing

description: Runs the mandatory continuous test and self-correction loop — unit, integration, E2E, reference-value comparison, accessibility audit, and compliance verification — and iterates until all pass.

\---



\# EEFA Testing \& Self-Correction Loop



\## Purpose

Guarantee correctness and standards compliance through a repeated test-fix-retest cycle.



\## Test layers



\### 1. Unit tests (pytest)

\- One file per module under `backend/tests/`

\- Reference-value tests using published datasets (OECD-NEA/EPRI, IEA, NREL, textbook

&#x20; examples) with ±2% default tolerance

\- Pure functions in `formulas.py` are isolated and tested



\### 2. Integration tests

\- Outbox event round-trips between modules

\- Alembic migrations on a fresh DB

\- API contract tests (schemathesis or equivalent)



\### 3. End-to-end tests (Playwright + axe-core)

\- Create a project → run LCOE → run Monte Carlo → run ROV → generate DOCX/PDF/XLSX →

&#x20; view help → accessibility audit

\- Zero critical axe-core violations



\## The loop (mandatory)



Repeat until convergence:



1\. Run `pytest -q` (backend) and `npm test` (frontend).

2\. Run `python scripts/check\_compliance.py` (standards verification).

3\. Run Playwright E2E and axe-core audits.

4\. For each failure:

&#x20;  - Diagnose root cause

&#x20;  - Fix the code (or fix the test if it was wrong, with justification)

&#x20;  - \*\*Re-run the entire suite\*\* — never only the failed test

5\. If any reference value is outside tolerance: investigate, fix, re-test.

6\. Log each iteration in `logs/test-loop.log`.



\## Convergence criteria

\- All unit, integration, and E2E tests pass

\- All reference-value comparisons pass

\- Accessibility audit passes

\- `check\_compliance.py` exits 0



\*\*Do not stop until convergence.\*\* If blocked, produce a `docs/BLOCKERS.md` with the

issue, attempted fixes, and needed input.



\## Output artifacts

\- `logs/test-loop.log`

\- `docs/COMPLIANCE\_REPORT.md` (updated)

\- `docs/BLOCKERS.md` (only if blocked)

```



