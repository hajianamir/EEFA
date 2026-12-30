\---

name: eefa-help

description: Builds the comprehensive Help Center — per-module documentation with formulas, standards, worked examples, contextual "?" buttons, glossary, search, and a downloadable PDF User Manual.

\---



\# EEFA Help Center



\## Purpose

Ensure every module is fully documented so users and auditors understand methodology.



\## Content structure (per module)

\- Purpose and scope

\- Inputs and required parameters (units, defaults, citations)

\- Calculation methodology — \*\*formulas written mathematically\*\*

\- Standards applied — link to `docs/STANDARDS.md`

\- Worked examples

\- Interpretation guidance

\- Known limitations and assumptions



\## Steps



\### Step 1 — Auto-collection

Every module implements `describe()`. The Help Center queries all modules and builds

structured content automatically. Manual overrides live in `docs/help/\*.md`.



\### Step 2 — Help Center UI

\- Searchable (index via Minisearch or Fuse.js)

\- Category navigation

\- Glossary

\- Contextual "?" button on every screen that opens the relevant topic



\### Step 3 — PDF User Manual

\- Auto-build `docs/USER\_MANUAL.pdf` from Help Center content via WeasyPrint

\- Include TOC, glossary, standards index, quick-start guide



\### Step 4 — Tests

\- Every module has a Help entry

\- Search returns relevant topic

\- Contextual "?" opens the correct section



\## Acceptance criteria

\- Help entries exist for all Section 5 modules

\- Search works across all content

\- Contextual "?" opens the right topic on each screen

\- `USER\_MANUAL.pdf` is generated and includes all modules



\## Output artifacts

\- `backend/app/modules/help/`

\- `frontend/app/help/`

\- `docs/USER\_MANUAL.pdf`

\- `docs/help/`

```



