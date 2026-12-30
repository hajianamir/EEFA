# LCOH — Levelized Cost of Heat (`lcoh_heat`, USD/kWh_th)
Technologies: gas/oil/biomass boilers, electric resistance/electrode, heat pumps (air/ground/water/industrial-HT), solar thermal (flat-plate/evacuated/concentrating), geothermal direct/EGS, district heating, CHP heat, waste-heat recovery. Grades: low ≤150 °C, medium 150–400 °C, high >400 °C.

**Mandatory inputs:** technology, temperature grade, heat-source type (priced fuel vs free ambient/ground/waste/solar).
**Methods:** Task 54 discounted form `LCOH=[I0−S0+Σ(Ct(1−TR)−DEPt·TR)/(1+r)^t −RV/(1+r)^T]/[ΣEt/(1+r)^t]`
and CRF form `[CRF·(CAPEX+TES)+OPEX+Fuel+HeatSource]/Q_useful`. Heat pump Q=P_el·COP·FLH; boiler Q=P_th·η·FLH; part-load degradation and district losses explicit.
**Golden:** IEA SHC Task 54 German SFH reference reproduced (solar 13.9, conventional 11.9 EURct/kWh, tests ±2%).
**Exergy link:** f_e=1−T0/T; LCOEx=LCOH/f_e in trace. **Standards:** IEA SHC Task 54/71, VDI 2067, DIN EN 832, ASHRAE.
