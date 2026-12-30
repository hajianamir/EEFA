"""Generate docs/USER_MANUAL.pdf (English) with reportlab. Run from repo root."""
import sys
sys.path.insert(0, "backend")
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, PageBreak
from app import engine as eng

S = getSampleStyleSheet()
story = [Paragraph("EEFA — User Manual", S["Title"]),
         Paragraph("Energy Economy &amp; Financial Analysis · Version 1.3.0 (incl. Addenda A+B: multi-carrier savings & levelized costs) · Assumption version " + eng.ASSUMPTION_VERSION, S["Normal"]), Spacer(1, 14),
         Paragraph("1. Getting started", S["Heading1"]),
         Paragraph("Windows: double-click <b>start.bat</b>. It installs Python 3.12+ and Node.js LTS if needed (silent, official sources), creates the venv from the pinned lockfile, builds the frontend, launches backend (port 8000) and frontend (port 3000), and opens your browser. Progress and errors are logged to <b>logs/bootstrap.log</b>. Use <b>stop.bat</b> to shut down. Developers: see README.md.", S["Normal"]),
         Paragraph("2. Your first analysis", S["Heading1"]),
         Paragraph("Choose a technology (defaults from IRENA 2024 / OECD-NEA-EPRI 2025 are pre-filled), set capacity (kW), power price (USD/MWh), CAPEX (USD/kW), capacity factor and discount rate, then <b>Run analysis</b>. KPI cards show NPV, IRR, LCOE, minimum DSCR, LLCR and discounted payback. The driver narrative explains in plain English what moves NPV most. Save the project to enable scenarios and report downloads. Your role (Analyst/Reviewer/Manager) is selected in the form; only Managers can approve.", S["Normal"]),
         Paragraph("3. Modules and formulas", S["Heading1"])]
modules = [
 ("LCOE", "LCOE = discounted lifetime costs / discounted generation (USD/MWh). OECD-NEA/EPRI 2025; IRENA 2024 defaults."),
 ("VALCOE", "VALCOE = LCOE + (E_sys-E_x)+(C_sys-C_x)+(F_sys-F_x). IEA value-adjusted LCOE."),
 ("Firm LCOE / LCOS", "Firm LCOE adds storage + overbuild, less complementarity. LCOS = annualised storage cost per discharged MWh + charging price/efficiency."),
 ("Finance", "NPV = sum CF_t/(1+r)^t (primary EN 17463 criterion, NPV>0 at WACC). WACC = w_d*r_d*(1-tax)+w_e*r_e, r_e via CAPM. DSCR = CFADS/debt service. LLCR = PV(CFADS over loan life)/outstanding debt. Sculpted debt: service = CFADS/target DSCR."),
 ("Carbon & CBDC", "Net credits = [Gen*(EF_base-EF_proj)-leakage]*(1-uncertainty%)*(1-buffer%). Only ICVCM CCP-approved methodologies (Verra VCS, Gold Standard) accepted; direct measurement mandatory for DACCU/nature-based removals. Settlement simulates BIS Project Genesis delivery-vs-payment in a CBDC balance with a hash-chained ledger."),
 ("Risk", "Tornado sensitivity (EN 17463 mandatory), seeded Monte Carlo (normal/triangular/uniform/lognormal), VaR95=-P5(NPV), CVaR95=-E[NPV|NPV<=P5]."),
 ("Real options", "Decision/chance/terminal trees by backward induction; ENPV = optimised tree value; option premium = ENPV - static NPV."),
 ("Environment", "Lifecycle GWP, water footprint, energy payback time; Social LCOE = LCOE + externalities (ISO/TS 14076:2025)."),
 ("System", "Hourly dispatch with storage/curtailment/DSM, Holt forecasting with 80% intervals, IPCC AR6 SSP1-1.9 to SSP5-8.5 climate resilience + adaptation CBA, MCDA ranking, portfolio optimisation under budget."),
 ("Reporting & IFRS", "DOCX/PDF/XLSX/HTML reports with KPI tables, driver narrative and ISO/TS 14076 assumptions appendix. Structure supports IASB Dec-2024 IFRS 9/7 nature-dependent PPA rules (own-use net purchaser, hedging, disclosures), effective 1 Jan 2026."),
 ("Multi-Carrier Savings (Addendum A)", "22 carriers as first-class modules (electricity; water-seawater/wastewater/well/river/brackish/rain; natural gas; compressed air; diesel/gasoline/kerosene/LPG/HFO/coal/petcoke/biodiesel/ethanol/SAF; hydrogen grey/blue/green; heat; cooling). Universal method: Net = Gross + Gross*(loss_base-loss_proj); Year-1 = Net*tariff (tiered supported); PV discounted savings; CO2e = Net*EF. Water source type is mandatory (generic 'water' is rejected). Gas volumes are corrected to standard conditions (ISO 6976): V_std = V_act*(P_act/P_std)*(T_std/T_act)*(Z_std/Z_act). Compressed-air savings monetise compressor kWh (DOE Sourcebook specific-power bands). Fuel EFs per IPCC 2006/EFDB. API: GET/POST /api/v1/carriers*, POST /api/v1/savings/aggregate|save-as-scenario|export; events savings.completed feed Finance NPV/IRR/DSCR, Carbon tCO2e and VALCOE. See docs/help/carriers/."),
 ("Levelized Costs (Addendum B)", "Six product-specific metrics in the Levelized Costs tab: LCOH-Heat USD/kWh_th (IEA SHC Task 54 discounted form and CRF form; 18 technologies, low/medium/high temperature grades, mandatory heat-source type), LCOH-Hydrogen USD/kg_H2 (12 pathways, grid vs dedicated renewable, mandatory electrolyzer stack-replacement annualization ~15% CAPEX every 8 yrs), LCOF USD/MWh_LHV (10 fuel pathways; mandatory carbon source DAC/biogenic/industrial and explicit multi-product allocation by energy/mass/economic basis), LCOW USD/m3 (12 water sources, source type mandatory, denominator = product water, CRF and NPC forms), LCOA USD/t_NH3 (green/blue/grey; on-site vs purchased H2; ASU + Haber-Bosch; CCS for blue), LCOEx USD/kWh_ex (Kocher et al. EES 2026: LCOEx = LCOE/f_e; heat f_e = 1-T0/T with T0=298.15 K; Szargut chemical exergy; chains any upstream metric via /api/v1/levelized/lcoex/from-upstream). All publish levelized.completed events feeding Finance NPV/IRR/DSCR, carbon intensities and the Reports Levelized Costs section. API under /api/v1/levelized. See docs/help/levelized/."),
 ("Accessibility", "WCAG 2.2 AA / EN 301 549: labelled controls with units, visible focus, keyboard operation, data tables with headers, chart alternatives, consistent Help (?) on every screen."),
]
story.append(Table([[Paragraph(f"<b>{a}</b>", S["Normal"]), Paragraph(b, S["Normal"])] for a, b in modules], colWidths=[4.2*cm, 12.5*cm]))
story += [Paragraph("4. Technology defaults (assumption version %s)" % eng.ASSUMPTION_VERSION, S["Heading1"]),
          Table([[k, v["name"], str(v["capex_kw"]), str(v["cf"]), str(v["life"])] for k, v in eng.TECHNOLOGIES.items()],
                colWidths=[3.2*cm, 5.5*cm, 2.5*cm, 2.5*cm, 2.5*cm]),
          Spacer(1, 10),
          Paragraph("Sources per technology are shown in the API (/api/technologies) and in docs/STANDARDS.md. Worked example: solar PV at 691 USD/kW, CF 0.174, 7% discount gives LCOE ≈ 45–50 USD/MWh vs IRENA's published 2024 weighted average of 43 USD/MWh.", S["Normal"]),
          Paragraph("5. Limitations", S["Heading1"]),
          Paragraph("Plant-level LCOE excludes transmission/system integration unless VALCOE/firm adjustments are used. Carbon/CBDC settlement is a simulation (no real registry or blockchain). T/SZFCC 013-2025 could not be verified from a primary public source at build time (see docs/RESEARCH_FOUNDATION.md). Default database is embedded SQLite; PostgreSQL is the production swap path. Forecasts and dispatch use transparent simplified models (Holt, profile-based) — plug in statsmodels/Prophet/PyPSA via the registry for site-specific studies.", S["Normal"]),
          PageBreak(),
          Paragraph("Appendix — Glossary", S["Heading1"]),
          Paragraph("LCOE levelised cost of electricity · VALCOE value-adjusted LCOE · LCOS levelised cost of storage · CFADS cash flow available for debt service · DSCR debt service coverage ratio · LLCR loan-life coverage ratio · WACC weighted average cost of capital · ENPV expanded NPV · CCP ICVCM Core Carbon Principle · MRV monitoring, reporting, verification · EPBT energy payback time · SSP Shared Socio-economic Pathway · CBDC central bank digital currency.", S["Normal"])]
SimpleDocTemplate("docs/USER_MANUAL.pdf", pagesize=A4, topMargin=1.6*cm, bottomMargin=1.6*cm, leftMargin=1.8*cm, rightMargin=1.8*cm,
                  title="EEFA User Manual", author="EEFA").build(story)
print("Wrote docs/USER_MANUAL.pdf")
