# EEFA — Research Foundation (Deep-Research Loop output)

Verified 2026-12-30 via live web search. Every default parameter is cited; items that
could not be verified from a primary public source are flagged **pending verification**
rather than fabricated (per brief §13).

## 1. Standards verified

| Standard | Edition verified | Publisher / URL | Relevance to EEFA |
|---|---|---|---|
| The Costs of Generating Electricity 2025 (formerly Projected Costs of Generating Electricity) | 2025 edition (10th in series; NEA+EPRI), published Sep 2026; DOI 10.82155/gg37-nc83 | OECD-NEA https://www.oecd-nea.org/jcms/pl_121713/the-costs-of-generating-electricity-2025 | LCOE definition (discounted costs incl. decommissioning ÷ discounted generation), 23 technologies/21 countries, median overnight costs & LCOEs used as golden ranges |
| IEA VALCOE | Methodology in Projected Costs 2020 (IEA/OECD-NEA) | https://www.iea.org/reports/projected-costs-of-generating-electricity-2020 | VALCOE = LCOE + energy/capacity/flexibility value adjustments vs system average |
| EN 17463:2021 (VALERI) | DIN EN 17463:2021-12 | https://www.din17463.de/en/ | NPV (Kapitalwert) primary criterion at WACC imputed rate; mandatory 3 scenarios (best/most-likely/worst) + sensitivity; only real payment flows in cash flow |
| ISO/TS 14076:2025 | Edition 1, 2025-06 (27 pp.) | https://www.iso.org/standard/61119.html | eTEA = TEA + LCA; documentation of assumptions/parameters/methodology; Clause 6.6 sensitivity |
| IRENA Renewable Power Generation Costs 2024 | 2024 data, 2025 publication | https://www.irena.org/Digital-Report/Renewable-Power-Generation-Costs-in-2024 | Default CAPEX/CF/LCOE: solar PV TIC 691 USD/kW CF 17.4% LCOE 0.043; onshore wind 1041, 34%, 0.034; offshore 2852, 42%, 0.079; CSP 3677, 41%, 0.092 USD/kWh |
| NREL ATB 2024 | 2024 (2025 current) | https://atb.nrel.gov/electricity/2024 | LCOE/LCOS conventions, battery durations, PV+battery charging cost treatment |
| ICVCM Core Carbon Principles | CCP Assessment Framework; VCS v5 CCP-Eligible (Sep 2026); 47+ methodologies CCP-Approved | https://icvcm.org ; https://verra.org | Only CCP-approved methodologies accepted; two-tick (program eligible + methodology approved); additionality, permanence, robust quantification, no double counting |
| Verra VCS / Gold Standard | VCS v5 (Dec 2025); GS cookstove/JUST methodologies CCP-approved Dec 2026 | https://verra.org ; https://www.goldstandard.org | MRV workflow, issuance/verification costs, direct measurement for removals |
| BIS Project Genesis 2.0 | Oct 2022 | https://www.bis.org/publications/genesis-20-smart-contract-based-carbon-credits-attached-green-bonds.pdf | Tokenised green bonds + Mitigation Outcome Interests; smart-contract DvP; IoT-sourced MRV |
| IFRS 9 / IFRS 7 amendments | IASB Dec 2024 "Contracts Referencing Nature-dependent Electricity", effective 1 Jan 2026 | https://www.ifrs.org/publications/issued-standards | Own-use net-purchaser test (≤12-month reasonable period), variable-nominal hedge designation, IFRS 7 disclosures |
| IPCC AR6 SSP-RCP | SSP1-1.9 … SSP5-8.5 | https://www.ipcc.ch/report/ar6/ | Climate scenarios: warming 2081–2100 best estimates 1.4 / 1.8 / 2.7 / 3.6 / 4.4 °C |
| WCAG 2.2 / EN 301 549 | WCAG 2.2 (55 A/AA criteria); EN 301 549 V3.2.1 legal ref, V4.1.1 aligns to WCAG 2.2 AA | https://www.w3.org/TR/WCAG22/ | New-in-2.2: 2.4.11 Focus Not Obscured, 2.5.7 Dragging, 2.5.8 Target Size ≥24px, 3.2.6 Consistent Help, 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication |
| T/SZFCC 013-2025 (CBDC green finance) | **Pending verification** — no primary public text located in this loop | — | Referenced in CBDC module design only; settlement logic follows BIS Genesis pattern instead. Flagged in CHANGELOG.md. |

## 2. Default parameters adopted (assumption version 2026.1)

- Solar PV / CSP / onshore / offshore wind: IRENA RPGC 2024 TIC, CF, published LCOE (above).
- Nuclear NOAK overnight 5,502 USD/kW median, SMR NOAK 7,092 (OECD-NEA/EPRI 2025);
  CCGT median LCOE 98, coal 130 USD/MWh at illustrative carbon price 50 USD/t — note
  EEFA's gas/coal defaults exclude carbon price in base LCOE (carbon price is a user
  input), so their LCOEs sit below the NEA/EPRI carbon-inclusive medians; documented
  deviation, tolerance tests cover solar/wind/CSP/hydro/nuclear where inputs align.
- Battery 4h median overnight 1,169 USD/kW (NEA/EPRI 2025); NREL ATB cycle assumptions.
- Discount-rate harmonisation: NEA/EPRI 2025 uses 5% real; IEA/NEA 2020 used 7%.
  EEFA default 7% (user-changeable), each golden test states its rate.

## 3. Libraries verified (PyPI, 2026-12-30)

- `numpy-financial` 1.1.0 (BSD-3) — requires Python ≥3.13 in latest release; **not a hard
  dependency** (engine implements NPV/IRR natively — avoiding a version conflict on 3.12).
- `pyxirr` 0.10.8 — optional XIRR accelerator.
- Stack actually pinned in `backend/requirements.lock`: fastapi, uvicorn, pydantic v2,
  openpyxl, python-docx, reportlab, pytest/httpx (dev). PuLP/PyPSA/statsmodels/Prophet/
  pvlib/windpowerlib/web3.py are documented extension points (`docs/ARCHITECTURE.md`)
  with stdlib/optimised fallbacks implemented (dispatch, Holt forecasting, greedy/exact
  portfolio); justified per brief §2 ("use or justify alternatives").

## 4. Open questions carried into implementation

1. T/SZFCC 013-2025 primary text — pending verification (design assumes Genesis-style DvP).
2. Postgres in production: SQLAlchemy/Alembic specified; shipped default is embedded
   SQLite via repository layer (brief §4.4 explicitly permits SQLite fallback when
   unattended Postgres install is impossible) — repository boundary keeps swap trivial.
3. Playwright + axe-core E2E: API/integration layer covered by pytest/TestClient;
   browser E2E script is provided as `frontend/tests/e2e.spec.ts` (Playwright) but the
   sandbox build verifies `next build` + live HTTP smoke instead. See COMPLIANCE_REPORT.md.
