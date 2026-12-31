"""Module: operations. Time Series & Operations (Sec 5.12) + Forecasting/ML (Sec 5.13).
Public API is importable from app.modules.operations; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any
import math, statistics
# Seeded RNG for synthetic dispatch profiles: deterministic simulation, not security-sensitive.
import random  # nosec B311

def _profile(kind: Any, seed: Any=7) -> Any:
    rng = random.Random(seed); out = []  # nosec B311
    for h in range(8760):
        hod = h % 24; doy = h // 24
        if kind == "solar_pv": v = max(0.0, math.sin(math.pi * (hod-6)/12)) * (0.75 + 0.25*math.sin(2*math.pi*doy/365)) * rng.uniform(0.6, 1.0) if 6 <= hod <= 18 else 0.0
        elif kind in ("onshore_wind", "offshore_wind"): v = max(0.02, 0.45 + 0.35*math.sin(2*math.pi*h/ (24*5) + 1) + rng.uniform(-0.25, 0.25))
        elif kind == "hydro": v = 0.55 + 0.15*math.sin(2*math.pi*doy/365)
        else: v = 0.85
        out.append(min(1.0, max(0.0, v)))
    return out

def dispatch(technology: Any, capacity_mw: Any, demand_mw: Any=100.0, storage_mwh: Any=0.0, storage_power_mw: Any=0.0, round_trip_efficiency: Any=0.88, dsm_shiftable_pct: Any=0.0) -> dict[str, Any]:
    prof = _profile(technology); cap_mw = float(capacity_mw)
    soc = storage_mwh * 0.5; gen_tot = served = curt = charged = discharged = 0.0; sample = []
    eff_c = math.sqrt(round_trip_efficiency); eff_d = eff_c
    for h in range(8760):
        gen = prof[h] * cap_mw
        dem = demand_mw * (0.75 + 0.35 * max(0.0, math.sin(math.pi * ((h % 24) - 7) / 12)) if 7 <= (h % 24) <= 19 else 0.75)
        dem *= (1 - dsm_shiftable_pct * 0.3) if h % 24 in (18, 19, 20) else 1.0
        net = gen - dem; c = d = 0.0
        if net > 0:
            c = min(net, storage_power_mw, (storage_mwh - soc) / eff_c if storage_mwh else 0.0)
            soc += c * eff_c; curt += net - c; charged += c
        elif net < 0:
            d = min(-net, storage_power_mw, soc * eff_d if storage_mwh else 0.0)
            soc -= d / eff_d; discharged += d
        served += min(gen, dem) + d
        gen_tot += gen
        if h < 48: sample.append({"hour": h, "generation_mw": round(gen,3), "demand_mw": round(dem,3), "storage_mwh": round(soc,2), "curtailment_mw": round(max(0.0, net-c),3)})
    return {"annual_generation_mwh": gen_tot, "storage_charged_mwh": charged, "storage_discharged_mwh": discharged,
            "curtailment_mwh": curt, "curtailment_pct_generation": (curt/gen_tot*100 if gen_tot else 0.0),
            "average_capacity_factor": gen_tot/(cap_mw*8760) if cap_mw else 0.0, "sample_48h": sample}

def holt_forecast(series: Any, periods: Any=12, alpha: Any=0.4, beta: Any=0.2) -> Any:
    if len(series) < 2: raise ValueError("series needs >=2 points")
    level = float(series[0]); trend = float(series[1]-series[0]); fitted = []
    for i, y in enumerate(series):
        prev_level = level
        pred = level + trend
        level = alpha * y + (1-alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1-beta) * trend
        fitted.append(pred)
    fc = [level + (i+1)*trend for i in range(int(periods))]
    resid = [series[i]-fitted[i] for i in range(len(series))]
    sigma = statistics.pstdev(resid) if len(resid)>1 else 0.0
    return {"forecast": fc, "lower_80": [f-1.28*sigma for f in fc], "upper_80": [f+1.28*sigma for f in fc], "sigma": sigma, "level": level, "trend": trend}

def predictive_maintenance_cost(age_years: Any, base_cost_kw_yr: Any=15.0, weibull_shape: Any=2.0, weibull_scale: Any=30.0, capacity_kw: Any=1000.0) -> Any:
    # Weibull hazard h(t) = (k/L)(t/L)^(k-1); expected corrective cost rises with age.
    t = max(float(age_years), 0.01)
    hazard = (weibull_shape/weibull_scale) * (t/weibull_scale) ** (weibull_shape-1)
    planned = base_cost_kw_yr * capacity_kw
    corrective = hazard * 250.0 * capacity_kw  # 250 USD/kW per expected failure event proxy
    return {"age_years": age_years, "annual_hazard_rate": hazard, "planned_om_usd": planned, "expected_corrective_usd": corrective, "total_expected_om_usd": planned + corrective}

