"""Module: assumptions. Assumption Library & Reference Registry (Sec 5.17) — IRENA 2024 / OECD-NEA-EPRI 2025 defaults with citations.
Public API is importable from app.modules.assumptions; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any

TECHNOLOGIES: dict[str, dict[str, Any]] = {
 "solar_pv": dict(name="Solar PV (utility)", capex_kw=691, fixed_om_kw=15.0, var_om_mwh=0.0, fuel_mwh=0.0, cf=0.174, life=25, capacity_credit=0.10, flexibility=0.2, emission_t_mwh=0.0, water_m3_mwh=0.02, gwp_kg_mwh=45.0, source="IRENA RPGC 2024: TIC 691 USD/kW, CF 17.4%, LCOE 0.043 USD/kWh"),
 "csp": dict(name="Concentrated solar power", capex_kw=3677, fixed_om_kw=50.0, var_om_mwh=3.0, fuel_mwh=0.0, cf=0.41, life=25, capacity_credit=0.35, flexibility=0.6, emission_t_mwh=0.0, water_m3_mwh=2.5, gwp_kg_mwh=30.0, source="IRENA RPGC 2024: TIC 3677 USD/kW, CF 41%, LCOE 0.092 USD/kWh"),
 "onshore_wind": dict(name="Wind onshore", capex_kw=1041, fixed_om_kw=25.0, var_om_mwh=0.0, fuel_mwh=0.0, cf=0.34, life=25, capacity_credit=0.15, flexibility=0.25, emission_t_mwh=0.0, water_m3_mwh=0.01, gwp_kg_mwh=11.0, source="IRENA RPGC 2024: TIC 1041 USD/kW, CF 34%, LCOE 0.034 USD/kWh"),
 "offshore_wind": dict(name="Wind offshore", capex_kw=2852, fixed_om_kw=80.0, var_om_mwh=5.0, fuel_mwh=0.0, cf=0.42, life=25, capacity_credit=0.30, flexibility=0.3, emission_t_mwh=0.0, water_m3_mwh=0.01, gwp_kg_mwh=12.0, source="IRENA RPGC 2024: TIC 2852 USD/kW, CF 42%, LCOE 0.079 USD/kWh"),
 "hydro": dict(name="Hydroelectric", capex_kw=2400, fixed_om_kw=30.0, var_om_mwh=1.0, fuel_mwh=0.0, cf=0.44, life=50, capacity_credit=0.60, flexibility=0.8, emission_t_mwh=0.0, water_m3_mwh=1.0, gwp_kg_mwh=24.0, source="OECD-NEA/EPRI 2025 median LCOE hydro 77-84 USD/MWh"),
 "geothermal": dict(name="Geothermal", capex_kw=4500, fixed_om_kw=90.0, var_om_mwh=8.0, fuel_mwh=0.0, cf=0.85, life=25, capacity_credit=0.90, flexibility=0.7, emission_t_mwh=0.0, water_m3_mwh=1.5, gwp_kg_mwh=38.0, source="OECD-NEA/EPRI 2025 geothermal median LCOE 105 USD/MWh"),
 "biomass": dict(name="Biomass", capex_kw=4200, fixed_om_kw=120.0, var_om_mwh=10.0, fuel_mwh=28.0, cf=0.70, life=25, capacity_credit=0.80, flexibility=0.8, emission_t_mwh=0.23, water_m3_mwh=2.0, gwp_kg_mwh=230.0, source="OECD-NEA/EPRI 2025 biomass (biogenic CO2 reported separately)"),
 "marine": dict(name="Marine / tidal", capex_kw=6500, fixed_om_kw=180.0, var_om_mwh=5.0, fuel_mwh=0.0, cf=0.30, life=25, capacity_credit=0.40, flexibility=0.4, emission_t_mwh=0.0, water_m3_mwh=0.0, gwp_kg_mwh=20.0, source="IEA Technology Collaboration Programme ocean energy estimates (indicative)"),
 "gas_ccgt": dict(name="Gas CCGT", capex_kw=1400, fixed_om_kw=18.0, var_om_mwh=3.0, fuel_mwh=38.0, cf=0.55, life=30, capacity_credit=0.95, flexibility=0.9, emission_t_mwh=0.37, water_m3_mwh=0.8, gwp_kg_mwh=490.0, source="OECD-NEA/EPRI 2025 CCGT median LCOE 98 USD/MWh incl. carbon price"),
 "gas_ocgt": dict(name="Gas OCGT (peaking)", capex_kw=800, fixed_om_kw=12.0, var_om_mwh=5.0, fuel_mwh=55.0, cf=0.15, life=25, capacity_credit=0.95, flexibility=1.0, emission_t_mwh=0.50, water_m3_mwh=0.8, gwp_kg_mwh=650.0, source="OECD-NEA/EPRI 2025 OCGT peaking (>200 USD/MWh at low CF)"),
 "coal": dict(name="Coal (unabated)", capex_kw=3200, fixed_om_kw=60.0, var_om_mwh=5.0, fuel_mwh=22.0, cf=0.65, life=30, capacity_credit=0.95, flexibility=0.4, emission_t_mwh=0.85, water_m3_mwh=1.5, gwp_kg_mwh=950.0, source="OECD-NEA/EPRI 2025 coal median LCOE 130 USD/MWh incl. carbon price"),
 "nuclear": dict(name="Nuclear (large, NOAK)", capex_kw=5502, fixed_om_kw=120.0, var_om_mwh=8.0, fuel_mwh=8.0, cf=0.85, life=60, capacity_credit=0.95, flexibility=0.15, emission_t_mwh=0.0, water_m3_mwh=2.5, gwp_kg_mwh=12.0, source="OECD-NEA/EPRI 2025 NOAK overnight 5502 USD/kW median, LCOE 81 USD/MWh"),
 "nuclear_sm_r": dict(name="Nuclear SMR (NOAK)", capex_kw=7092, fixed_om_kw=140.0, var_om_mwh=8.0, fuel_mwh=8.0, cf=0.85, life=60, capacity_credit=0.95, flexibility=0.2, emission_t_mwh=0.0, water_m3_mwh=2.5, gwp_kg_mwh=12.0, source="OECD-NEA/EPRI 2025 SMR NOAK median overnight 7092 USD/kW"),
 "battery_storage": dict(name="Battery storage (4h)", capex_kw=1169, fixed_om_kw=12.0, var_om_mwh=2.0, fuel_mwh=0.0, cf=0.167, life=15, capacity_credit=0.90, flexibility=1.0, emission_t_mwh=0.0, water_m3_mwh=0.1, gwp_kg_mwh=40.0, source="OECD-NEA/EPRI 2025 battery 4h median overnight 1169 USD/kW; NREL ATB 2024"),
}
ASSUMPTION_VERSION = "2026.1 (IRENA RPGC 2024; OECD-NEA/EPRI 2025; NREL ATB 2024)"

def tech(key: str) -> dict[str, Any]:
    if key not in TECHNOLOGIES: raise KeyError(f"Unknown technology '{key}'. Available: {sorted(TECHNOLOGIES)}")
    return dict(TECHNOLOGIES[key])


def annual_generation_mwh(capacity_kw: float, cf: float) -> float:
    return capacity_kw * cf * 8760.0 / 1000.0


# Structured per-technology citations (D29/D30): standard / edition / locator /
# retrieved / verification_status. Parity-tested against
# docs/assumptions/assumptions.yaml (test_phase_d_enforcement.py) — the YAML
# remains the documentation mirror; this dict is the runtime source for
# /api/assumptions and report citation appendices.
CITATIONS: dict[str, dict[str, str]] = {'battery_storage': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
                     'locator': 'OECD-NEA/EPRI 2025 battery 4h median overnight 1169 USD/kW; NREL ATB 2024',
                     'retrieved': '2026-12-30',
                     'standard': 'OECD-NEA/EPRI',
                     'verification_status': 'verified'},
 'biomass': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
             'locator': 'OECD-NEA/EPRI 2025 biomass (biogenic CO2 reported separately)',
             'retrieved': '2026-12-30',
             'standard': 'OECD-NEA/EPRI',
             'verification_status': 'verified'},
 'coal': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
          'locator': 'OECD-NEA/EPRI 2025 coal median LCOE 130 USD/MWh incl. carbon price',
          'retrieved': '2026-12-30',
          'standard': 'OECD-NEA/EPRI',
          'verification_status': 'verified'},
 'csp': {'edition': 'Renewable Power Generation Costs in 2024',
         'locator': 'IRENA RPGC 2024: TIC 3677 USD/kW, CF 41%, LCOE 0.092 USD/kWh',
         'retrieved': '2026-12-30',
         'standard': 'IRENA',
         'verification_status': 'verified'},
 'gas_ccgt': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
              'locator': 'OECD-NEA/EPRI 2025 CCGT median LCOE 98 USD/MWh incl. carbon price',
              'retrieved': '2026-12-30',
              'standard': 'OECD-NEA/EPRI',
              'verification_status': 'verified'},
 'gas_ocgt': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
              'locator': 'OECD-NEA/EPRI 2025 OCGT peaking (>200 USD/MWh at low CF)',
              'retrieved': '2026-12-30',
              'standard': 'OECD-NEA/EPRI',
              'verification_status': 'verified'},
 'geothermal': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
                'locator': 'OECD-NEA/EPRI 2025 geothermal median LCOE 105 USD/MWh',
                'retrieved': '2026-12-30',
                'standard': 'OECD-NEA/EPRI',
                'verification_status': 'verified'},
 'hydro': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
           'locator': 'OECD-NEA/EPRI 2025 median LCOE hydro 77-84 USD/MWh',
           'retrieved': '2026-12-30',
           'standard': 'OECD-NEA/EPRI',
           'verification_status': 'verified'},
 'marine': {'edition': 'TCP annual report estimates',
            'locator': 'IEA Technology Collaboration Programme ocean energy estimates (indicative)',
            'retrieved': '2026-12-30',
            'standard': 'IEA Technology Collaboration Programme (Ocean Energy)',
            'verification_status': 'indicative'},
 'nuclear': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
             'locator': 'OECD-NEA/EPRI 2025 NOAK overnight 5502 USD/kW median, LCOE 81 USD/MWh',
             'retrieved': '2026-12-30',
             'standard': 'OECD-NEA/EPRI',
             'verification_status': 'verified'},
 'nuclear_sm_r': {'edition': 'Projected Costs of Generating Electricity 2025 (2025 ed.)',
                  'locator': 'OECD-NEA/EPRI 2025 SMR NOAK median overnight 7092 USD/kW',
                  'retrieved': '2026-12-30',
                  'standard': 'OECD-NEA/EPRI',
                  'verification_status': 'verified'},
 'offshore_wind': {'edition': 'Renewable Power Generation Costs in 2024',
                   'locator': 'IRENA RPGC 2024: TIC 2852 USD/kW, CF 42%, LCOE 0.079 USD/kWh',
                   'retrieved': '2026-12-30',
                   'standard': 'IRENA',
                   'verification_status': 'verified'},
 'onshore_wind': {'edition': 'Renewable Power Generation Costs in 2024',
                  'locator': 'IRENA RPGC 2024: TIC 1041 USD/kW, CF 34%, LCOE 0.034 USD/kWh',
                  'retrieved': '2026-12-30',
                  'standard': 'IRENA',
                  'verification_status': 'verified'},
 'solar_pv': {'edition': 'Renewable Power Generation Costs in 2024',
              'locator': 'IRENA RPGC 2024: TIC 691 USD/kW, CF 17.4%, LCOE 0.043 USD/kWh',
              'retrieved': '2026-12-30',
              'standard': 'IRENA',
              'verification_status': 'verified'}}
