"""Calculation routes (Phase-B enforcement split, D21/D20): valuation,
finance, carbon/CBDC, sensitivity/Monte Carlo and secondary calculators.
Request contracts live in routers/schemas.py (strict models for the core
endpoints; legacy CalcIn retained for secondary calculators).
"""
from __future__ import annotations

from typing import Any

from collections.abc import Iterator

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from .. import engine as eng
from .schemas import CalcIn, CarbonIn, CashflowIn, CbdcIn, FirmIn, LcoeIn, LcosIn, MonteCarloIn, SensitivityIn, ValcoeIn

router = APIRouter()


def _require(payload: dict[str, Any], *keys: str) -> None:
    """Boundary presence validation for free-form CalcIn payloads (Phase E, D10/D20):
    missing required fields are a 422 validation envelope, not an unhandled 500."""
    missing = [k for k in keys if k not in payload]
    if missing:
        raise HTTPException(422, f"payload is missing required field(s): {', '.join(missing)}")


@router.post("/api/lcoe")
def api_lcoe(body: LcoeIn) -> dict[str, Any]:
    p = body.payload
    over = {k: v for k, v in p.model_dump(exclude_none=True).items()
            if k not in ("technology", "discount_rate", "carbon_price_t")}
    return {**eng.lcoe_for_technology(p.technology,
            discount_rate=p.discount_rate if p.discount_rate is not None else 0.07,
            carbon_price_t=p.carbon_price_t if p.carbon_price_t is not None else 0.0, **over)}


@router.post("/api/valcoe")
def api_valcoe(body: ValcoeIn) -> dict[str, Any]:
    p = body.payload
    t = eng.tech(p.technology)
    base = eng.lcoe_for_technology(p.technology,
            discount_rate=p.discount_rate if p.discount_rate is not None else 0.07)["lcoe_usd_mwh"]
    def _nz(v: float | None, d: float) -> float:
        return d if v is None else v
    return eng.valcoe(base,
        energy_value_x=_nz(p.energy_value_x, 60), energy_value_system=_nz(p.energy_value_system, 70),
        capacity_credit_x=_nz(p.capacity_credit_x, t["capacity_credit"]),
        capacity_credit_system=_nz(p.capacity_credit_system, 0.5),
        capacity_price_kw_yr=_nz(p.capacity_price_kw_yr, 50),
        cf=_nz(p.capacity_factor, t["cf"]),
        flexibility_x=t["flexibility"], flexibility_system=_nz(p.flexibility_system, 0.6),
        flexibility_value_x_usd_mwh=p.flexibility_value_x_usd_mwh,
        flexibility_value_system_usd_mwh=p.flexibility_value_system_usd_mwh,
        renewable_share=_nz(p.renewable_share, 0.3),
        peaking_capex_kw=_nz(p.peaking_capex_kw, 800.0),
        peaking_life=int(_nz(p.peaking_life, 25)),
        discount_rate=_nz(p.discount_rate, 0.07))


@router.post("/api/firm-lcoe")
def api_firm(body: FirmIn) -> dict[str, Any]:
    p = body.payload
    t = eng.tech(p.technology)
    base = eng.lcoe_for_technology(p.technology)["lcoe_usd_mwh"]
    kw = {k: v for k, v in p.model_dump(exclude_none=True).items()
          if k not in ("technology", "cf", "capacity_factor")}
    if p.capacity_factor is not None:
        kw["cf"] = p.capacity_factor
    elif p.cf is not None:
        kw["cf"] = p.cf
    else:
        kw["cf"] = t["cf"]
    return eng.firm_lcoe(base, **kw)


@router.post("/api/lcos")
def api_lcos(body: LcosIn) -> dict[str, Any]:
    return eng.lcos(**body.payload.model_dump(exclude_none=True))


@router.post("/api/cashflow")
def api_cashflow(body: CashflowIn) -> dict[str, Any]:
    raw = body.payload.model_dump(exclude_none=True)
    if "technology" not in raw:
        raise HTTPException(422, "technology is required")
    return eng.build_cashflow(raw)


@router.post("/api/savings")
def api_savings(body: CalcIn) -> dict[str, Any]:
    p = body.payload; return eng.carrier_savings(p.get("baseline", {}), p.get("project", {}), p.get("prices", {}))


@router.post("/api/carbon")
def api_carbon(body: CarbonIn) -> dict[str, Any]:
    r = eng.carbon_credits(**body.payload.model_dump())
    if r["errors"]:
        raise HTTPException(422, {"message": "Carbon credit validation failed", "errors": r["errors"]})
    return r


@router.post("/api/cbdc-settlement")
def api_cbdc(body: CbdcIn) -> dict[str, Any]:
    return eng.cbdc_settlement(**body.payload.model_dump())


@router.post("/api/sensitivity")
def api_sens(body: SensitivityIn) -> dict[str, Any]:
    p = body.payload
    return eng.sensitivity(p.inputs, p.params, p.metric)


@router.post("/api/monte-carlo")
def api_mc(body: MonteCarloIn) -> dict[str, Any]:
    p = body.payload
    return eng.monte_carlo(p.inputs, p.distributions, n=p.n, seed=p.seed, correlations=p.correlations)


@router.get("/api/monte-carlo/stream")
def mc_stream(n: int = 500, seed: int = 42) -> StreamingResponse:
    """SSE live progress while Monte Carlo runs in chunks."""
    def gen() -> Iterator[str]:
        yield 'event: progress\ndata: {"pct": 0, "stage": "starting"}\n\n'
        inp = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 70, "discount_rate": 0.07}
        for i in range(1, 6):
            part = eng.monte_carlo(inp, {"capacity_factor": {"dist": "normal", "mean": 0.174, "std": 0.02, "bounds": [0.05, 0.6]},
                        "capex_usd_kw": {"dist": "normal", "mean": 691, "std": 70, "bounds": [300, 2000]},
                        "electricity_price_usd_mwh": {"dist": "normal", "mean": 70, "std": 10, "bounds": [10, 200]}}, n=max(1, n//5), seed=seed+i)
            yield f'event: progress\ndata: {json.dumps({"pct": i*20, "npv_median": part["npv_median"]})}\n\n'
        yield 'event: done\ndata: {"pct": 100}\n\n'
    return StreamingResponse(gen(), media_type="text/event-stream")


@router.post("/api/rov")
def api_rov(body: CalcIn) -> dict[str, Any]:
    p = body.payload; _require(p, "tree")
    return eng.rov_tree(p["tree"], discount_rate=p.get("discount_rate", 0.07), static_npv=p.get("static_npv"))


@router.post("/api/environmental")
def api_env(body: CalcIn) -> dict[str, Any]:
    _require(body.payload, "technology", "capacity_kw")
    try:
        return eng.environmental(**body.payload)
    except TypeError as ex:
        raise HTTPException(422, str(ex))


@router.post("/api/proforma")
def api_proforma(body: CalcIn) -> dict[str, Any]: return eng.proforma(eng.build_cashflow(body.payload))


@router.post("/api/dispatch")
def api_dispatch(body: CalcIn) -> dict[str, Any]:
    _require(body.payload, "technology", "capacity_mw")
    try:
        return eng.dispatch(**body.payload)
    except TypeError as ex:
        raise HTTPException(422, str(ex))


@router.post("/api/forecast")
def api_forecast(body: CalcIn) -> dict[str, Any]:
    p = body.payload; _require(p, "series")
    return {**eng.holt_forecast(p["series"], periods=p.get("periods", 12)),
            "predictive_maintenance": eng.predictive_maintenance_cost(p.get("age_years", 10)) if "age_years" in p else None}


@router.post("/api/climate")
def api_climate(body: CalcIn) -> dict[str, Any]:
    _require(body.payload, "scenario", "annual_generation_mwh", "annual_opex")
    try:
        return eng.climate_resilience(**body.payload)
    except TypeError as ex:
        raise HTTPException(422, str(ex))


@router.post("/api/mcda")
def api_mcda(body: CalcIn) -> dict[str, Any]:
    _require(body.payload, "criteria_scores", "weights")
    return eng.mcda(body.payload["criteria_scores"], body.payload["weights"])


@router.post("/api/portfolio")
def api_port(body: CalcIn) -> dict[str, Any]:
    _require(body.payload, "projects", "budget_usd")
    return eng.portfolio_optimize(body.payload["projects"], body.payload["budget_usd"])


@router.post("/api/gis")
def api_gis(body: CalcIn) -> dict[str, Any]:
    p = body.payload
    return {"geojson": eng.gis_geojson(p.get("name", "Project"), p.get("lat", 0), p.get("lon", 0), p.get("resource", "solar")),
            "connectors": {"nasa_power": eng.nasa_power_url(p.get("lat", 0), p.get("lon", 0)), "pvgis": eng.pvgis_url(p.get("lat", 0), p.get("lon", 0))}}


@router.post("/api/narrative")
def api_narrative(body: CalcIn) -> dict[str, Any]:
    p = body.payload; _require(p, "inputs")
    base = eng.build_cashflow(p["inputs"]); sens = eng.sensitivity(p["inputs"], p.get("params", {}))
    return {"narrative": eng.driver_narrative(base, sens), "indicators": base["indicators"]}
