# LCOF — Levelized Cost of Fuels (`lcof`, USD/MWh_LHV; also USD/kg, USD/L)
Pathways: e-methanol, e-kerosene/SAF, e-diesel, e-gasoline, synthetic methane, FT diesel, HVO, biodiesel, ethanol, ammonia-as-fuel.
**Formulas:** `[CRF·CAPEX_alloc+OPEX_alloc+H2+CO2+electricity+biomass−certificates]/(production×LHV)`.
**Mandatory:** carbon source (DAC/biogenic/industrial with own cost+EF), allocation method (energy/mass/economic — never silent), H2 cost (chain from LCOH-H2 scenario).
**Worked:** e-methanol 100 kt/yr ≈156 USD/MWh_LHV = 0.863 USD/kg = 0.684 USD/L (H2 ~77% of cost). Allocation sums reconcile (tested ±0.1%).
**Presets:** LHV MeOH 19.9 / Jet 43.1 / diesel 43.0 / gasoline 44.0 / CH4 50.0 / NH3 18.6 MJ/kg; stoich. H2 MeOH 0.189, Sabatier 0.50, NH3 0.1765 kg/kg.
**Standards:** IEA low-carbon fuels, RSC E&ES framework, ISO 8217, EN 590/228, ASTM D240.
