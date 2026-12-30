# Electricity carrier (`electricity`)
Canonical unit **MWh** (alternatives kWh, GJ; 1 MWh = 3.6 GJ; ISO 80000 / NIST SP 811).

- **Purpose:** grid/self-generation efficiency savings with T&D loss adjustment; the carrier other carriers couple into (pumping/compressor kWh monetise via the electricity tariff; net-demand reduction lifts VALCOE capture price).
- **Key inputs:** baseline/project consumption [MWh/yr]; T&D loss rates (default 0.07→0.05; published range warning 0.02–0.20); grid EF default 0.23 tCO₂e/MWh (warning outside 0–1.2); flat or tiered tariff; CAPEX, lifetime, discount (EN 17463), escalation.
- **Formulas:** Net = Gross + Gross×(loss_b − loss_p); Year-1 = Net×Tariff₁; PV Σ Year-1(1+esc)ᵗ/(1+r)ᵗ⁺¹; CO₂e_t = Net×EF.
- **Worked example:** 10,000→7,000 MWh, losses 7%→5%, tariff 80 USD/MWh ⇒ Net 3,060 MWh, 244,800 USD/yr, 703.8 tCO₂e/yr (EF 0.23).
- **Standards:** EN 17463 VALERI (baseline separation); OECD-NEA/EPRI 2025 (context); ISO 80000-1.
- **Limitations:** use marginal EF for decisions; utility-published loss factors for investment grade.
