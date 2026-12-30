name: eefa-research

description: Runs the mandatory deep-research loop to gather the latest editions of international standards, authoritative default parameters, and verified library versions before any implementation begins.

\---



\# EEFA Deep-Research Loop



\## Purpose

Establish a verified study foundation for EEFA. Implementation MUST NOT begin until

this skill has produced `docs/RESEARCH\_FOUNDATION.md`.



\## Inputs

\- Section 2 (Standards) and Section 3 (Research targets) of `PROMPT.md`



\## Steps (repeat until convergence)



\### Step 1 — Standards sweep

For each standard listed in PROMPT.md §2, search the internet and record:

\- Title, edition/year, publisher

\- URL

\- One-paragraph summary of requirements relevant to EEFA

\- Applicability notes



\### Step 2 — Authoritative parameter sets

Collect default values with sources for:

\- CAPEX, OPEX, capacity factors, lifetimes for every technology

\- Discount rates (social and commercial)

\- Emission factors (lifecycle, for LCOE and carbon modules)

\- Water-use factors for the savings module

Prioritize OECD-NEA/EPRI, IEA, IRENA, NREL.



\### Step 3 — Library verification

For every library in PROMPT.md §2 (libraries list):

\- Confirm PyPI name, latest version, license, Python 3.11 Windows compatibility

\- Confirm alternative if unavailable/outdated

\- Note any known CVEs (use `pip-audit` or equivalent)



\### Step 4 — Accessibility checklist

Extract concrete WCAG 2.2 AA and EN 301 549 criteria applicable to:

\- Data tables, chart accessibility, form validation, focus management, contrast

Record as a reusable checklist in `docs/ACCESSIBILITY\_CHECKLIST.md`.



\### Step 5 — Write artifacts

Produce:

\- `docs/RESEARCH\_FOUNDATION.md` — all findings with citations

\- `docs/ACCESSIBILITY\_CHECKLIST.md` — the WCAG/EN checklist

\- `docs/LIBRARY\_MANIFEST.md` — verified libraries with versions and licenses



\## Convergence criterion

The loop repeats until:

\- Every standard in PROMPT.md §2 has a verifiable citation

\- Every default parameter has a cited source + year

\- Every library has a verified version or an approved replacement

\- The accessibility checklist is complete



\## Fallback

If internet access is unavailable:

\- Mark each item as `pending-verification`

\- Proceed with best-known editions

\- Flag items for later verification in the milestone report

\- Do NOT proceed to implementation until at least 90% of items are verified



\## Output artifacts

\- `docs/RESEARCH\_FOUNDATION.md`

\- `docs/ACCESSIBILITY\_CHECKLIST.md`

\- `docs/LIBRARY\_MANIFEST.md`

```



