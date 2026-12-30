\---

name: eefa-reporting

description: Implements the advanced reporting module — drill-down, customizable templates, automated narrative, audit trail, IFRS 9/7 alignment, multi-format export (DOCX/PDF/XLSX/HTML), and assumptions appendix.

\---



\# EEFA Reporting Module



\## Purpose

Turn calculation outputs into decision-grade reports for management, lenders, and

regulators.



\## Standards applied

\- IFRS 9 / IFRS 7 (incl. Dec 2024 amendments, eff. 1 Jan 2026)

\- ISO/TS 14076 — assumptions documentation

\- GRI (when sustainability disclosures are requested)



\## Capabilities



\### 1. Multi-level drill-down

Every KPI in a report links to its component breakdown down to raw parameters.



\### 2. Templates (Jinja2)

\- Executive summary

\- Investment justification

\- Bankability report

\- Sustainability/ESG report

Each template supports editable sections, rows, formulas, and date/currency params.



\### 3. Automated narrative

\- Driver analysis: identify which inputs explain the most variance and produce plain

&#x20; English sentences (e.g., "40% of NPV reduction is driven by higher CAPEX…")

\- Optionally use a configured LLM for wording (keep numbers deterministic and cited)



\### 4. Audit trail \& version control

\- Every generated report is versioned with metadata (scenario, user, timestamp, engine version)

\- Reproducible: given a report ID, re-run the exact calculation



\### 5. Exports

\- DOCX, PDF (WeasyPrint), XLSX (openpyxl), HTML

\- Interactive dashboard (embedded charts)

\- Scheduling + email/webhook distribution (Prefect)



\### 6. IFRS alignment

\- Report sections mirror IFRS 9/7 disclosure structure, including the 2026 renewable/

&#x20; nature-dependent PPA disclosures.



\### 7. Assumptions appendix

\- Auto-generated: sources, assumptions, uncertainty ranges, sensitivity tables per

&#x20; ISO/TS 14076.



\### 8. Collaboration

\- Roles, review/approval workflow, commentary history.



\## Acceptance criteria

\- One scenario generates all four formats (DOCX/PDF/XLSX/HTML) successfully

\- Drill-down links resolve from any KPI to raw parameters

\- Automated narrative matches a provided test case

\- Assumptions appendix cites every input source

\- Audit trail reproduces a report from its ID

\- IFRS 9/7 sections present in the disclosure template



\## Output artifacts

\- `backend/app/modules/reporting/`

\- `backend/tests/test\_reporting.py`

\- Report templates under `backend/app/modules/reporting/templates/`

```



