"""EEFA FastAPI application: API routes -> services (engine) -> repository (SQLite/Postgres-ready)."""
from __future__ import annotations
import copy, json, os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse, FileResponse
from pydantic import BaseModel, Field

from . import engine as eng

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("EEFA_DB", ROOT / "eefa.db"))
REPORTS_DIR = ROOT / "reports"; REPORTS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Energy Economy & Financial Analysis (EEFA)", version="1.0.0",
              description="LCOE/VALCOE and comprehensive techno-economic analysis. See /docs and docs/STANDARDS.md.")

# Phase-A (D10/D11): calculation validation errors are client errors (422)
# with a clear English message, never a bare 500.  (Full error envelope with
# request IDs arrives with the Phase-B API hardening.)
@app.exception_handler(ValueError)
async def _value_error_handler(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ---------------------------------------------------------------- repository
def db() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, name TEXT, payload TEXT, created_at TEXT, updated_at TEXT, status TEXT, approved_by TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS scenarios(id TEXT PRIMARY KEY, project_id TEXT, name TEXT, payload TEXT, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY, event_type TEXT, payload TEXT, created_at TEXT, published INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY, actor TEXT, action TEXT, entity TEXT, before TEXT, after TEXT, created_at TEXT)")
    return c

def emit(event_type: str, payload: dict, actor: str, action: str, entity: str, before=None):
    """Outbox event + audit row written in the same transaction (Section 4.3)."""
    now = datetime.now(timezone.utc).isoformat()
    with db() as c:
        c.execute("INSERT INTO outbox VALUES(?,?,?,?,0)", (str(uuid.uuid4()), event_type, json.dumps(payload), now))
        c.execute("INSERT INTO audit VALUES(?,?,?,?,?,?,?)", (str(uuid.uuid4()), actor, action, entity,
                    json.dumps(before), json.dumps(payload), now))

def require_role(role: str | None, allowed: list[str]):
    r = (role or "analyst").lower()
    if r not in ("analyst", "reviewer", "manager"): raise HTTPException(403, f"Unknown role '{r}'. Use analyst, reviewer or manager.")
    if r not in allowed: raise HTTPException(403, f"Role '{r}' may not perform this action; requires one of {allowed}.")
    return r

class ProjectIn(BaseModel):
    name: str = Field(..., min_length=1)
    inputs: dict[str, Any] = {}

class CalcIn(BaseModel):
    payload: dict[str, Any] = {}

@app.get("/api/health")
def health(): return {"status": "ok", "service": "EEFA", "assumption_version": eng.ASSUMPTION_VERSION,
                      "database": str(DB_PATH), "time": datetime.now(timezone.utc).isoformat()}

@app.get("/api/modules")
def modules_registry():
    """Sec 10 registry: one entry per Section-5 module package."""
    from .modules import MODULES, assumptions, valuation, finance, savings, carbon, risk, rov, environmental, operations, climate, decision, connectors, reporting
    pkgs = {k: v for k, v in list(globals().items())}
    out = []
    for key, meta in MODULES.items():
        out.append({**meta, "package": f"app.modules.{key}"})
    return {"modules": out, "count": len(out)}

@app.get("/api/technologies")
def technologies(): return {"technologies": eng.TECHNOLOGIES, "assumption_version": eng.ASSUMPTION_VERSION}

@app.get("/api/assumptions")
def assumptions(): return {"version": eng.ASSUMPTION_VERSION, "technologies": {k: {"name": v["name"], "source": v["source"],
    "capex_kw": v["capex_kw"], "cf": v["cf"], "life": v["life"]} for k, v in eng.TECHNOLOGIES.items()},
    "emission_factors_t_mwh": {k: v["emission_t_mwh"] for k, v in eng.TECHNOLOGIES.items()}}

@app.post("/api/lcoe")
def api_lcoe(body: CalcIn):
    p = body.payload or {}
    return {**eng.lcoe_for_technology(p.get("technology", "solar_pv"), discount_rate=p.get("discount_rate", 0.07),
            carbon_price_t=p.get("carbon_price_t", 0.0),
            **{k: v for k, v in p.items() if k not in ("technology", "discount_rate", "carbon_price_t")})}

@app.post("/api/valcoe")
def api_valcoe(body: CalcIn):
    p = body.payload; base = eng.lcoe_for_technology(p.get("technology", "solar_pv"), discount_rate=p.get("discount_rate", 0.07))["lcoe_usd_mwh"]
    t = eng.tech(p.get("technology", "solar_pv"))
    return eng.valcoe(base, energy_value_x=p.get("energy_value_x", 60), energy_value_system=p.get("energy_value_system", 70),
        capacity_credit_x=p.get("capacity_credit_x", t["capacity_credit"]), capacity_credit_system=p.get("capacity_credit_system", 0.5),
        capacity_price_kw_yr=p.get("capacity_price_kw_yr", 50), cf=p.get("capacity_factor", t["cf"]),
        flexibility_x=t["flexibility"], flexibility_system=p.get("flexibility_system", 0.6),
        flexibility_value_x_usd_mwh=p.get("flexibility_value_x_usd_mwh"),
        flexibility_value_system_usd_mwh=p.get("flexibility_value_system_usd_mwh"),
        renewable_share=p.get("renewable_share", 0.3), discount_rate=p.get("discount_rate", 0.07))

@app.post("/api/firm-lcoe")
def api_firm(body: CalcIn):
    p = body.payload; t = eng.tech(p.get("technology", "solar_pv"))
    base = eng.lcoe_for_technology(p.get("technology", "solar_pv"))["lcoe_usd_mwh"]
    return eng.firm_lcoe(base, storage_capex_kw=p.get("storage_capex_kw", 0), overbuild_factor=p.get("overbuild_factor", 1.0),
        complementarity_discount=p.get("complementarity_discount", 0.0), cf=p.get("capacity_factor", t["cf"]),
        firm_energy_mwh_yr=p.get("firm_energy_mwh_yr"), base_generation_mwh_yr=p.get("base_generation_mwh_yr"),
        residual_deficit_mwh_yr=p.get("residual_deficit_mwh_yr"), storage_capex_kwh=p.get("storage_capex_kwh"),
        storage_duration_h=p.get("storage_duration_h", 4.0), storage_cycles_per_year=p.get("storage_cycles_per_year", 250.0),
        round_trip_efficiency=p.get("round_trip_efficiency", 0.85), charging_price_mwh=p.get("charging_price_mwh"))

@app.post("/api/lcos")
def api_lcos(body: CalcIn): return eng.lcos(**{k: v for k, v in (body.payload or {}).items() if k in eng.lcos.__code__.co_varnames})

@app.post("/api/cashflow")
def api_cashflow(body: CalcIn):
    if "technology" not in body.payload: raise HTTPException(422, "technology is required")
    return eng.build_cashflow(body.payload)

@app.post("/api/savings")
def api_savings(body: CalcIn):
    p = body.payload; return eng.carrier_savings(p.get("baseline", {}), p.get("project", {}), p.get("prices", {}))

@app.post("/api/carbon")
def api_carbon(body: CalcIn):
    r = eng.carbon_credits(**body.payload)
    if r["errors"]: raise HTTPException(422, {"message": "Carbon credit validation failed", "errors": r["errors"]})
    return r

@app.post("/api/cbdc-settlement")
def api_cbdc(body: CalcIn): return eng.cbdc_settlement(**body.payload)

@app.post("/api/sensitivity")
def api_sens(body: CalcIn):
    p = body.payload; return eng.sensitivity(p["inputs"], p.get("params", {}), p.get("metric", "npv_usd"))

@app.post("/api/monte-carlo")
def api_mc(body: CalcIn):
    p = body.payload; return eng.monte_carlo(p["inputs"], p.get("distributions", {}), n=p.get("n", 1000), seed=p.get("seed", 42))

@app.get("/api/monte-carlo/stream")
def mc_stream(n: int = 500, seed: int = 42):
    """SSE live progress while Monte Carlo runs in chunks."""
    import random as _r
    def gen():
        yield 'event: progress\ndata: {"pct": 0, "stage": "starting"}\n\n'
        inp = {"technology": "solar_pv", "capacity_kw": 10000, "electricity_price_usd_mwh": 70, "discount_rate": 0.07}
        for i in range(1, 6):
            part = eng.monte_carlo(inp, {"capacity_factor": {"dist": "normal", "mean": 0.174, "std": 0.02, "bounds": [0.05, 0.6]},
                        "capex_usd_kw": {"dist": "normal", "mean": 691, "std": 70, "bounds": [300, 2000]},
                        "electricity_price_usd_mwh": {"dist": "normal", "mean": 70, "std": 10, "bounds": [10, 200]}}, n=max(1, n//5), seed=seed+i)
            yield f'event: progress\ndata: {json.dumps({"pct": i*20, "npv_median": part["npv_median"]})}\n\n'
        yield 'event: done\ndata: {"pct": 100}\n\n'
    return StreamingResponse(gen(), media_type="text/event-stream")

@app.post("/api/rov")
def api_rov(body: CalcIn):
    p = body.payload; return eng.rov_tree(p["tree"], discount_rate=p.get("discount_rate", 0.07), static_npv=p.get("static_npv"))

@app.post("/api/environmental")
def api_env(body: CalcIn): return eng.environmental(**body.payload)

@app.post("/api/proforma")
def api_proforma(body: CalcIn): return eng.proforma(eng.build_cashflow(body.payload))

@app.post("/api/dispatch")
def api_dispatch(body: CalcIn): return eng.dispatch(**body.payload)

@app.post("/api/forecast")
def api_forecast(body: CalcIn):
    p = body.payload; return {**eng.holt_forecast(p["series"], periods=p.get("periods", 12)),
            "predictive_maintenance": eng.predictive_maintenance_cost(p.get("age_years", 10)) if "age_years" in p else None}

@app.post("/api/climate")
def api_climate(body: CalcIn): return eng.climate_resilience(**body.payload)

@app.post("/api/mcda")
def api_mcda(body: CalcIn): return eng.mcda(body.payload["criteria_scores"], body.payload["weights"])

@app.post("/api/portfolio")
def api_port(body: CalcIn): return eng.portfolio_optimize(body.payload["projects"], body.payload["budget_usd"])

@app.post("/api/gis")
def api_gis(body: CalcIn):
    p = body.payload
    return {"geojson": eng.gis_geojson(p.get("name", "Project"), p.get("lat", 0), p.get("lon", 0), p.get("resource", "solar")),
            "connectors": {"nasa_power": eng.nasa_power_url(p.get("lat", 0), p.get("lon", 0)), "pvgis": eng.pvgis_url(p.get("lat", 0), p.get("lon", 0))}}

@app.post("/api/narrative")
def api_narrative(body: CalcIn):
    p = body.payload; base = eng.build_cashflow(p["inputs"]); sens = eng.sensitivity(p["inputs"], p.get("params", {}))
    return {"narrative": eng.driver_narrative(base, sens), "indicators": base["indicators"]}

# ---------------------------------------------------------------- projects / scenarios / governance
@app.post("/api/projects", status_code=201)
def create_project(body: ProjectIn, x_user_role: str | None = Header(None), x_actor: str = Header("analyst")):
    role = require_role(x_user_role, ["analyst", "manager"])
    pid = str(uuid.uuid4()); now = datetime.now(timezone.utc).isoformat()
    payload = {"name": body.name, "inputs": body.inputs}
    result = eng.build_cashflow(body.inputs) if body.inputs.get("technology") else None
    with db() as c:
        c.execute("INSERT INTO projects VALUES(?,?,?,?,?,?,NULL)", (pid, body.name, json.dumps(payload), now, now, "draft"))
        c.execute("INSERT INTO scenarios VALUES(?,?,?,?,?)", (str(uuid.uuid4()), pid, "Base case", json.dumps(body.inputs), now))
    emit("project.created", {"project_id": pid, "name": body.name}, x_actor, "create_project", pid)
    return {"id": pid, "name": body.name, "inputs": body.inputs, "indicators": result["indicators"] if result else None}

@app.get("/api/projects")
def list_projects():
    with db() as c: rows = c.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    out = []
    for r in rows:
        p = json.loads(r["payload"]); ind = None
        try: ind = eng.build_cashflow(p["inputs"])["indicators"] if p["inputs"].get("technology") else None
        except Exception: ind = None
        out.append({"id": r["id"], "name": r["name"], "status": r["status"], "approved_by": r["approved_by"], "indicators": ind})
    return {"projects": out}

@app.post("/api/projects/{pid}/scenarios", status_code=201)
def add_scenario(pid: str, body: ProjectIn, x_user_role: str | None = Header(None), x_actor: str = Header("analyst")):
    require_role(x_user_role, ["analyst", "manager"])
    with db() as c:
        row = c.execute("SELECT payload FROM projects WHERE id=?", (pid,)).fetchone()
        if not row: raise HTTPException(404, "Project not found")
        sid = str(uuid.uuid4()); now = datetime.now(timezone.utc).isoformat()
        c.execute("INSERT INTO scenarios VALUES(?,?,?,?,?)", (sid, pid, body.name, json.dumps(body.inputs), now))
    emit("scenario.created", {"project_id": pid, "scenario": body.name}, x_actor, "add_scenario", pid)
    ind = eng.build_cashflow(body.inputs)["indicators"] if body.inputs.get("technology") else None
    return {"id": sid, "project_id": pid, "name": body.name, "indicators": ind}

@app.get("/api/projects/{pid}/compare")
def compare(pid: str):
    with db() as c: rows = c.execute("SELECT * FROM scenarios WHERE project_id=? ORDER BY created_at", (pid,)).fetchall()
    if not rows: raise HTTPException(404, "Project or scenarios not found")
    out = []
    for r in rows:
        inp = json.loads(r["payload"])
        ind = eng.build_cashflow(inp)["indicators"] if inp.get("technology") else None
        out.append({"scenario": r["name"], "indicators": ind})
    return {"project_id": pid, "scenarios": out}

@app.post("/api/projects/{pid}/approve")
def approve(pid: str, x_user_role: str | None = Header(None), x_actor: str = Header("manager")):
    require_role(x_user_role, ["manager"])
    with db() as c:
        cur = c.execute("UPDATE projects SET status='approved', approved_by=? WHERE id=?", (x_actor, pid))
        if cur.rowcount == 0: raise HTTPException(404, "Project not found")
    emit("project.approved", {"project_id": pid}, x_actor, "approve_project", pid)
    return {"id": pid, "status": "approved", "approved_by": x_actor}

@app.get("/api/audit")
def audit(limit: int = 100):
    with db() as c: rows = c.execute("SELECT * FROM audit ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return {"audit": [dict(r) for r in rows]}

@app.get("/api/outbox")
def outbox(limit: int = 100):
    with db() as c: rows = c.execute("SELECT * FROM outbox ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return {"outbox": [dict(r) for r in rows]}

# ---------------------------------------------------------------- reports
def _report_rows(project: dict):
    inp = project["inputs"]; cf = eng.build_cashflow(inp)
    # Phase-A (D14): sensitivity validates parameters; the report only varies
    # parameters resolvable from the stored inputs / technology defaults.
    _tech = eng.TECHNOLOGIES.get(inp.get("technology", ""), {})
    _resolvable = {"capex_usd_kw", "capacity_factor"} if _tech else set()
    _params = {k: v for k, v in {"capex_usd_kw": (-0.2, 0.2), "electricity_price_usd_mwh": (-0.2, 0.2),
                                 "capacity_factor": (-0.15, 0.15)}.items()
               if k in inp or k in _resolvable}
    sens = eng.sensitivity(inp, _params) if _params else {"base": cf["indicators"].get("npv_usd"), "metric": "npv_usd", "tornado": []}
    env = eng.environmental(technology=inp.get("technology", "solar_pv"), capacity_kw=inp.get("capacity_kw", 1000))
    return cf, sens, env



def _levelized_block(project: dict):
    """Levelized Costs section rows: (metric, unit, value, carbon intensity, warnings)."""
    inp = project.get("inputs") or {}
    items = inp.get("levelized_items") or []
    rows, warnings = [], []
    if items:
        from .modules.levelized import get_metric as _gm
        for it in items:
            try:
                r = _gm(it["metric_id"]).run(it.get("values") or {})
                ci = (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_t_nh3") or \
                     (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_kwh_th") or \
                     (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_kg_h2") or \
                     (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_m3") or "—"
                rows.append((r["display_name"], r["unit"], r["value"], ci))
                warnings += [f"{r['metric_id']}: {w}" for w in r["warnings"]]
            except Exception as ex:
                warnings.append(f"{it.get('metric_id')}: {ex}")
    return rows, warnings

def _carrier_savings_block(project: dict):
    """Multi-Carrier Savings section data: never conflates carriers (A11)."""
    inp = project.get("inputs") or {}
    items = inp.get("carrier_savings_items") or []
    if items:
        from .modules.savings import aggregate_savings as _agg
        try:
            agg = _agg(items, carbon_price_usd_t=float(inp.get("carbon_price_usd_t", 50.0)))
            rows = [(r["display_name"], r["unit_canonical"], r["baseline_consumption"], r["project_consumption"],
                     r["net_savings"], r["year1_savings_usd"], r["co2e_avoided_t"]) for r in agg["carriers"]]
            return rows, agg["totals"], agg["warnings"]
        except Exception:
            pass
    cs = inp.get("carrier_savings") or {}
    if isinstance(cs, dict) and cs:
        rows = []
        for k, v in cs.items():
            if isinstance(v, dict):
                rows.append((k, "—", v.get("baseline_qty", "—"), "—", v.get("qty_saved", "—"),
                             v.get("annual_money_saved", "—"), "—"))
        return rows, {}, []
    return [], {}, []

def generate_report(project: dict, fmt: str) -> Path:
    name = project["name"].replace(" ", "_"); cf, sens, env = _report_rows(project)
    mc_rows, mc_totals, mc_warnings = _carrier_savings_block(project)
    lv_rows, lv_warnings = _levelized_block(project)
    lv_html = ("<p>No levelized-cost metrics recorded for this project.</p>" if not lv_rows else
               "<table><tr><th>Metric</th><th>Unit</th><th>Value</th><th>Carbon intensity</th></tr>" +
               "".join(f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td></tr>" for r in lv_rows) +
               "</table>" + ("<p>Warnings:</p><ul>" + "".join(f"<li>{w}</li>" for w in lv_warnings) + "</ul>" if lv_warnings else ""))
    mc_html = ("<p>No carrier savings recorded for this project.</p>" if not mc_rows else
               "<table><tr><th>Carrier</th><th>Unit</th><th>Baseline</th><th>Project</th><th>Net saved/yr</th><th>Year-1 USD</th><th>tCO2e/yr</th></tr>" +
               "".join(f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td><td>{r[4]}</td><td>{r[5]}</td><td>{r[6]}</td></tr>" for r in mc_rows) +
               f"</table><p>Totals: year-1 savings USD {mc_totals.get('year1_savings_usd','—')}; PV USD {mc_totals.get('pv_savings_usd','—')}; "
               f"CO2e avoided {mc_totals.get('co2e_avoided_t_per_year','—')} t/yr.</p>" +
               ("<p>Warnings (assumptions appendix):</p><ul>" + "".join(f"<li>{w}</li>" for w in mc_warnings) + "</ul>" if mc_warnings else ""))
    ind = cf["indicators"]; narrative = eng.driver_narrative(cf, sens)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    if fmt == "html":
        rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in ind.items() if isinstance(v, (int, float)))
        body = f"<h1>{project['name']} — EEFA Investment Report</h1><p>Generated {datetime.now(timezone.utc).isoformat()} · Assumption version {eng.ASSUMPTION_VERSION}</p>" \
               f"<h2>Key indicators</h2><table>{rows}</table><h2>Driver analysis</h2><ul>{''.join('<li>'+n+'</li>' for n in narrative)}</ul>" \
               f"<h2>Assumptions appendix</h2><pre>{json.dumps(project['inputs'], indent=2)}</pre>" \
               f"<h2>Multi-Carrier Savings</h2>{mc_html}<h2>Levelized Costs</h2>{lv_html}<h2>Environmental</h2><pre>{json.dumps(env, indent=2)}</pre><p>IFRS 9/7 nature-dependent PPA disclosures: see docs/STANDARDS.md §IFRS.</p>"
        path = REPORTS_DIR / f"{name}_{stamp}.html"; path.write_text(body, encoding="utf-8"); return path
    if fmt == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Indicators"
        ws.append(["EEFA report", project["name"]]); ws.append(["Assumption version", eng.ASSUMPTION_VERSION])
        for k, v in ind.items(): ws.append([k, json.dumps(v) if isinstance(v, (list, dict)) else v])
        ws2 = wb.create_sheet("Cashflow")
        for r in cf["years"]: ws2.append([r["year"], r["revenue"], r["ebitda"], r["net_income"], r["dscr"]])
        ws3 = wb.create_sheet("Assumptions&Env"); ws3.append(["input", json.dumps(project["inputs"])]); ws3.append(["environment", json.dumps(env)])
        ws4 = wb.create_sheet("CarrierSavings")
        ws4.append(["carrier", "unit", "baseline/yr", "project/yr", "net_saved/yr", "year1_usd", "co2e_avoided_t_yr"])
        for r in mc_rows: ws4.append(list(r))
        ws4.append([]); ws4.append(["year1_savings_usd_total", mc_totals.get("year1_savings_usd", "")])
        ws4.append(["pv_savings_usd_total", mc_totals.get("pv_savings_usd", "")])
        ws4.append(["co2e_avoided_t_per_year", mc_totals.get("co2e_avoided_t_per_year", "")])
        for w in mc_warnings: ws4.append(["warning", w])
        ws5 = wb.create_sheet("LevelizedCosts"); ws5.append(["metric", "unit", "value", "carbon_intensity"])
        for r in lv_rows: ws5.append(list(r))
        for w in lv_warnings: ws5.append(["warning", w])
        path = REPORTS_DIR / f"{name}_{stamp}.xlsx"; wb.save(path); return path
    if fmt == "docx":
        from docx import Document
        doc = Document(); doc.add_heading(f"{project['name']} — EEFA Investment Report", 0)
        doc.add_paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} · Assumption version {eng.ASSUMPTION_VERSION}")
        doc.add_heading("Key indicators", 1)
        for k, v in ind.items():
            if isinstance(v, (int, float)): doc.add_paragraph(f"{k}: {v}")
        doc.add_heading("Driver analysis", 1)
        for n in narrative: doc.add_paragraph(n, style="List Bullet")
        doc.add_heading("Assumptions appendix (ISO/TS 14076)", 1); doc.add_paragraph(json.dumps(project["inputs"], indent=2))
        doc.add_heading("Environmental indicators", 1); doc.add_paragraph(json.dumps(env, indent=2))
        doc.add_heading("Multi-Carrier Savings", 1)
        if not mc_rows: doc.add_paragraph("No carrier savings recorded for this project.")
        for r in mc_rows: doc.add_paragraph(f"{r[0]} ({r[1]}): baseline {r[2]} -> project {r[3]}; net saved {r[4]}/yr; year-1 USD {r[5]}; avoided {r[6]} tCO2e/yr.")
        if mc_totals: doc.add_paragraph(f"Totals: year-1 USD {mc_totals.get('year1_savings_usd','-')}; PV USD {mc_totals.get('pv_savings_usd','-')}; CO2e avoided {mc_totals.get('co2e_avoided_t_per_year','-')} t/yr.")
        for w in mc_warnings: doc.add_paragraph(f"Warning: {w}", style="List Bullet")
        doc.add_heading("Levelized Costs", 1)
        if not lv_rows: doc.add_paragraph("No levelized-cost metrics recorded for this project.")
        for r in lv_rows: doc.add_paragraph(f"{r[0]}: {r[2]} {r[1]} (carbon intensity {r[3]}).")
        for w in lv_warnings: doc.add_paragraph(f"Warning: {w}", style="List Bullet")
        doc.add_paragraph("IFRS 9/IFRS 7 nature-dependent electricity contract disclosures are structured per IASB December 2024 amendments (effective 1 Jan 2026).")
        path = REPORTS_DIR / f"{name}_{stamp}.docx"; doc.save(path); return path
    if fmt == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
        path = REPORTS_DIR / f"{name}_{stamp}.pdf"; styles = getSampleStyleSheet()
        story = [Paragraph(f"{project['name']} \u2014 EEFA Investment Report", styles["Title"]),
                 Paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} \u00b7 Assumption version {eng.ASSUMPTION_VERSION}", styles["Normal"]), Spacer(1, 12),
                 Paragraph("Key indicators", styles["Heading1"]),
                 Table([[k, str(v)] for k, v in ind.items() if isinstance(v, (int, float))]),
                 Paragraph("Driver analysis", styles["Heading1"])]
        story += [Paragraph(n, styles["Normal"]) for n in narrative]
        story.append(Paragraph("Multi-Carrier Savings", styles["Heading1"]))
        if not mc_rows:
            story.append(Paragraph("No carrier savings recorded for this project.", styles["Normal"]))
        else:
            for r in mc_rows:
                story.append(Paragraph(f"{r[0]} ({r[1]}): baseline {r[2]} -> project {r[3]}; net saved {r[4]}/yr; year-1 USD {r[5]}; avoided {r[6]} tCO2e/yr.", styles["Normal"]))
            story.append(Paragraph(f"Totals: year-1 USD {mc_totals.get('year1_savings_usd','-')}; PV USD {mc_totals.get('pv_savings_usd','-')}; CO2e {mc_totals.get('co2e_avoided_t_per_year','-')} t/yr.", styles["Normal"]))
            for w in mc_warnings:
                story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Levelized Costs", styles["Heading1"]))
        if not lv_rows:
            story.append(Paragraph("No levelized-cost metrics recorded for this project.", styles["Normal"]))
        else:
            for r in lv_rows:
                story.append(Paragraph(f"{r[0]}: {r[2]} {r[1]} (carbon intensity {r[3]}).", styles["Normal"]))
            for w in lv_warnings:
                story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Assumptions appendix", styles["Heading1"]))
        story.append(Paragraph(json.dumps(project["inputs"], indent=1).replace("\n", "<br/>"), styles["Code"]))
        SimpleDocTemplate(str(path), pagesize=A4).build(story); return path
    raise HTTPException(400, "format must be html, xlsx, docx or pdf")

@app.post("/api/projects/{pid}/report")
def report(pid: str, fmt: str = "html", x_user_role: str | None = Header(None), x_actor: str = Header("analyst")):
    require_role(x_user_role, ["analyst", "reviewer", "manager"])
    with db() as c: row = c.execute("SELECT payload FROM projects WHERE id=?", (pid,)).fetchone()
    if not row: raise HTTPException(404, "Project not found")
    project = json.loads(row["payload"]); path = generate_report(project, fmt)
    emit("report.generated", {"project_id": pid, "format": fmt, "file": path.name}, x_actor, "generate_report", pid)
    return FileResponse(path, filename=path.name)

# ------------------------------------------------- carriers & savings (Addendum A)
from .modules.carriers import list_carriers as _list_carriers, get_carrier as _get_carrier
from .modules.savings import aggregate_savings as _aggregate_savings

class CarrierCalcIn(BaseModel):
    values: dict[str, Any] = {}

class SavingsAggregateIn(BaseModel):
    items: list[dict[str, Any]] = []
    carbon_price_usd_t: float = 50.0

class SaveScenarioIn(BaseModel):
    name: str = Field(..., min_length=1)
    project_id: str | None = None
    items: list[dict[str, Any]] = []
    carbon_price_usd_t: float = 50.0
    base_inputs: dict[str, Any] = {}

def _carrier_or_400(carrier_id: str):
    try: return _get_carrier(carrier_id)
    except KeyError as ex: raise HTTPException(400, str(ex))

@app.get("/api/v1/carriers")
def v1_carriers():
    summaries = []
    for c in _list_carriers():
        summaries.append({"carrier_id": c["carrier_id"], "display_name": c["display_name"], "icon": c["icon"],
                          "group": c["group"], "description": c["description"], "unit_canonical": c["unit_canonical"],
                          "standards": c["standards"], "field_count": len(c["fields"])})
    groups: dict[str, list] = {}
    for s in summaries: groups.setdefault(s["group"], []).append(s["carrier_id"])
    return {"carriers": summaries, "count": len(summaries), "groups": groups,
            "water_note": "Water is registered per source type (water_seawater, water_wastewater, water_well, water_river, water_brackish, water_rain); generic 'water' is rejected — source selection is mandatory."}

@app.get("/api/v1/carriers/{carrier_id}/schema")
def v1_carrier_schema(carrier_id: str):
    return _carrier_or_400(carrier_id).describe()

def _run_carrier(carrier_id: str, values: dict, emit_event: bool, actor: str):
    carrier = _carrier_or_400(carrier_id)
    try:
        result = carrier.calculate(values or {})
    except ValueError as ex:
        raise HTTPException(422, {"carrier_id": carrier_id, "error": str(ex)})
    result["warnings"] = result.get("warnings", [])
    if emit_event:
        emit("savings.completed", {"carrier_id": carrier_id, "year1_savings_usd": result["year1_savings_usd"],
                                   "pv_savings_usd": result["pv_savings_usd"], "co2e_avoided_t": result["co2e_avoided_t"],
                                   "warnings": result["warnings"]}, actor, "carrier_calculate", carrier_id)
    return result

@app.post("/api/v1/carriers/{carrier_id}/preview")
def v1_carrier_preview(carrier_id: str, body: CarrierCalcIn):
    """Live preview — side-effect free (no Outbox event)."""
    return _run_carrier(carrier_id, body.values, False, "analyst")

@app.post("/api/v1/carriers/{carrier_id}/calculate")
def v1_carrier_calculate(carrier_id: str, body: CarrierCalcIn, x_actor: str = Header("analyst")):
    """Professional calculation — publishes savings.completed to the Outbox."""
    return _run_carrier(carrier_id, body.values, True, x_actor)

@app.post("/api/v1/savings/aggregate")
def v1_savings_aggregate(body: SavingsAggregateIn, x_actor: str = Header("analyst")):
    try:
        agg = _aggregate_savings(body.items, carbon_price_usd_t=body.carbon_price_usd_t)
    except KeyError as ex: raise HTTPException(400, str(ex))
    except ValueError as ex: raise HTTPException(422, str(ex))
    emit("savings.completed", {"scope": "aggregate", "carriers": [r["carrier_id"] for r in agg["carriers"]],
                               "year1_savings_usd": agg["totals"]["year1_savings_usd"], "pv_savings_usd": agg["totals"]["pv_savings_usd"],
                               "co2e_avoided_t_per_year": agg["totals"]["co2e_avoided_t_per_year"], "warnings": agg["warnings"]},
         x_actor, "savings_aggregate", "multi-carrier")
    return agg

@app.post("/api/v1/savings/save-as-scenario", status_code=201)
def v1_save_as_scenario(body: SaveScenarioIn, x_actor: str = Header("analyst")):
    try:
        agg = _aggregate_savings(body.items, carbon_price_usd_t=body.carbon_price_usd_t)
    except KeyError as ex: raise HTTPException(400, str(ex))
    except ValueError as ex: raise HTTPException(422, str(ex))
    now = datetime.now(timezone.utc).isoformat(); sid = str(uuid.uuid4())
    with db() as c:
        pid = body.project_id
        if pid:
            row = c.execute("SELECT id FROM projects WHERE id=?", (pid,)).fetchone()
            if not row: raise HTTPException(404, "Project not found")
        else:
            pid = str(uuid.uuid4())
            c.execute("INSERT INTO projects VALUES(?,?,?,?,?,?,?)", (pid, body.name + " (carriers)", json.dumps({"inputs": body.base_inputs}), now, now, "draft", None))
        payload = {"kind": "carrier_savings", "items": body.items, "carbon_price_usd_t": body.carbon_price_usd_t, "base_inputs": body.base_inputs}
        c.execute("INSERT INTO scenarios VALUES(?,?,?,?,?)", (sid, pid, body.name, json.dumps(payload), now))
    emit("savings.completed", {"scope": "save-as-scenario", "scenario_id": sid, "project_id": pid,
                               "year1_savings_usd": agg["totals"]["year1_savings_usd"], "warnings": agg["warnings"]},
         x_actor, "savings_save_as_scenario", sid)
    emit("scenario.created", {"project_id": pid, "scenario": body.name, "kind": "carrier_savings"}, x_actor, "add_scenario", pid)
    return {"scenario_id": sid, "project_id": pid, "name": body.name, "aggregate": agg}

@app.get("/api/v1/savings/{scenario_id}")
def v1_get_savings_scenario(scenario_id: str):
    with db() as c:
        row = c.execute("SELECT * FROM scenarios WHERE id=?", (scenario_id,)).fetchone()
    if not row: raise HTTPException(404, "Savings scenario not found")
    payload = json.loads(row["payload"])
    if payload.get("kind") != "carrier_savings":
        raise HTTPException(404, "Scenario is not a carrier-savings scenario")
    agg = _aggregate_savings(payload.get("items") or [], carbon_price_usd_t=float(payload.get("carbon_price_usd_t", 50.0)))
    return {"scenario_id": row["id"], "name": row["name"], "project_id": row["project_id"], "created_at": row["created_at"],
            "items": payload.get("items") or [], "base_inputs": payload.get("base_inputs") or {}, "aggregate": agg}


class SavingsExportIn(BaseModel):
    items: list[dict[str, Any]] = []
    carbon_price_usd_t: float = 50.0
    format: str = "xlsx"

@app.post("/api/v1/savings/export")
def v1_savings_export(body: SavingsExportIn, x_actor: str = Header("analyst")):
    """Excel/PDF export of a multi-carrier savings calculation (Addendum A6)."""
    try:
        agg = _aggregate_savings(body.items, carbon_price_usd_t=body.carbon_price_usd_t)
    except KeyError as ex: raise HTTPException(400, str(ex))
    except ValueError as ex: raise HTTPException(422, str(ex))
    emit("savings.completed", {"scope": "export", "format": body.format,
                               "year1_savings_usd": agg["totals"]["year1_savings_usd"]}, x_actor, "savings_export", "multi-carrier")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    head = ["Carrier", "Unit", "Baseline/yr", "Project/yr", "Net saved/yr", "Year-1 savings USD",
            "PV savings USD", "tCO2e avoided/yr", "Payback yrs", "NPV measure USD"]
    rows = [[r["display_name"], r["unit_canonical"], r["baseline_consumption"], r["project_consumption"], r["net_savings"],
             r["year1_savings_usd"], r["pv_savings_usd"], r["co2e_avoided_t"], r["simple_payback_years"], r["npv_measure_usd"]] for r in agg["carriers"]]
    if body.format == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Carrier Savings"
        ws.append(["EEFA Multi-Carrier Savings", stamp]); ws.append(head)
        for row in rows: ws.append(row)
        ws.append([]); ws.append(["Year-1 savings USD (total)", agg["totals"]["year1_savings_usd"]])
        ws.append(["PV savings USD (total)", agg["totals"]["pv_savings_usd"]])
        ws.append(["tCO2e avoided/yr (total)", agg["totals"]["co2e_avoided_t_per_year"]])
        ws.append(["Warnings", "; ".join(agg["warnings"]) or "none"])
        ws2 = wb.create_sheet("Assumptions & Citations")
        ws2.append(["carrier_id", "field", "value", "unit", "source"])
        for it in body.items:
            car = _get_carrier(it["carrier_id"]); vals = it.get("values") or {}
            for f in car.fields:
                ws2.append([it["carrier_id"], f["key"], vals.get(f["key"], f.get("default")), f.get("unit", ""), f.get("source", "")])
        path = REPORTS_DIR / f"savings_{stamp}.xlsx"; wb.save(path)
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if body.format == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        path = REPORTS_DIR / f"savings_{stamp}.pdf"; styles = getSampleStyleSheet()
        story = [Paragraph("EEFA \u2014 Multi-Carrier Savings", styles["Title"]),
                 Paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} \u00b7 Carriers are reported separately and never conflated.", styles["Normal"]), Spacer(1, 10)]
        tbl = Table([head] + rows)
        tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
                                 ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                 ("FONTSIZE", (0, 0), (-1, -1), 7.5)]))
        story.append(tbl); story.append(Spacer(1, 8))
        story.append(Paragraph(f"Totals \u2014 Year-1 savings USD {agg['totals']['year1_savings_usd']}; PV USD {agg['totals']['pv_savings_usd']}; CO2e avoided {agg['totals']['co2e_avoided_t_per_year']} t/yr.", styles["Normal"]))
        for w in agg["warnings"]: story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Assumptions appendix: every field value, unit and source is listed in the companion XLSX export (Assumptions & Citations sheet) and in the calculation trace.", styles["Normal"]))
        SimpleDocTemplate(str(path), pagesize=A4).build(story)
        return FileResponse(path, filename=path.name, media_type="application/pdf")
    raise HTTPException(400, "format must be xlsx or pdf")


# --------------------------------------- levelized metrics (Addendum B)
from .modules.levelized import list_metrics as _list_metrics, get_metric as _get_metric

class LevelizedCalcIn(BaseModel):
    values: dict[str, Any] = {}

class LevelizedSaveIn(BaseModel):
    name: str = Field(..., min_length=1)
    metric_id: str = Field(..., min_length=1)
    values: dict[str, Any] = {}
    base_inputs: dict[str, Any] = {}
    product_price_usd_per_unit: float | None = None

class LCOExUpstreamIn(BaseModel):
    scenario_id: str | None = None
    upstream_metric_id: str | None = None
    upstream_value_usd_per_unit: float | None = None
    upstream_exergy_factor: float | None = None
    lcoex_in_usd_per_kwh_ex: float | None = None
    values: dict[str, Any] = {}

class LevelizedExportIn(BaseModel):
    metric_id: str = Field(..., min_length=1)
    values: dict[str, Any] = {}
    format: str = "xlsx"

def _metric_or_400(metric_id: str):
    try: return _get_metric(metric_id)
    except KeyError as ex: raise HTTPException(404, str(ex))

def _run_metric(metric_id: str, values: dict, emit_event: bool, actor: str, scope: str = "calculate"):
    metric = _metric_or_400(metric_id)
    try:
        result = metric.run(values or {})
    except ValueError as ex:
        raise HTTPException(422, {"metric_id": metric_id, "error": str(ex)})
    if emit_event:
        base_payload = {"metric_id": metric_id, "value": result["value"], "unit": result["unit"],
                        "selector": result.get("selector"), "warnings": result["warnings"], "scope": scope}
        if metric_id == "lcow": emit("lcow.completed", base_payload, actor, "levelized_calculate", metric_id)
        if metric_id == "lcoh_h2": emit("lcoh_h2.completed", base_payload, actor, "levelized_calculate", metric_id)
        emit("levelized.completed", base_payload, actor, "levelized_calculate", metric_id)
    return result

@app.get("/api/v1/levelized")
def v1_levelized_list():
    out = []
    for m in _list_metrics():
        out.append({"metric_id": m["metric_id"], "display_name": m["display_name"], "icon": m["icon"],
                    "output_unit": m["output_unit"], "description": m["description"], "standards": m["standards"],
                    "selector_key": m["selector_key"], "field_count": len(m["fields"])})
    return {"metrics": out, "count": len(out)}

@app.get("/api/v1/levelized/{metric_id}/schema")
def v1_levelized_schema(metric_id: str):
    return _metric_or_400(metric_id).describe()

@app.post("/api/v1/levelized/{metric_id}/preview")
def v1_levelized_preview(metric_id: str, body: LevelizedCalcIn):
    """Live preview — side-effect free (no Outbox event)."""
    return _run_metric(metric_id, body.values, False, "analyst")

@app.post("/api/v1/levelized/{metric_id}/calculate")
def v1_levelized_calculate(metric_id: str, body: LevelizedCalcIn, x_actor: str = Header("analyst")):
    """Professional calculation — publishes levelized.completed (+ lcow.completed / lcoh_h2.completed)."""
    return _run_metric(metric_id, body.values, True, x_actor)

@app.post("/api/v1/levelized/lcoex/from-upstream")
def v1_lcoex_from_upstream(body: LCOExUpstreamIn, x_actor: str = Header("analyst")):
    """Chain LCOEx from an upstream metric/scenario (B2.6/B5).

    Resolution order: explicit lcoex_in > saved scenario (value/exergy_factor)
    > upstream_value / upstream_exergy_factor (electricity: factor 1 → LCOEx_in = LCOE).
    """
    vals = dict(body.values or {})
    lcoex_in = body.lcoex_in_usd_per_kwh_ex
    chained_from = "direct_input"
    if lcoex_in is None and body.scenario_id:
        with db() as c:
            row = c.execute("SELECT payload FROM scenarios WHERE id=?", (body.scenario_id,)).fetchone()
        if not row: raise HTTPException(404, "Upstream levelized scenario not found")
        payload = json.loads(row["payload"])
        if payload.get("kind") != "levelized": raise HTTPException(404, "Scenario is not a levelized-cost scenario")
        stored = payload.get("result") or {}
        f_e = stored.get("exergy_factor")
        if stored.get("value") is None: raise HTTPException(422, "Stored scenario has no numeric value to chain from")
        lcoex_in = float(stored["value"]) / float(f_e) if f_e else float(stored["value"])
        chained_from = f"scenario:{body.scenario_id} ({stored.get('metric_id')}, value {stored.get('value')} {stored.get('unit')}, f_e={f_e})"
    if lcoex_in is None and body.upstream_value_usd_per_unit is not None:
        f_e = body.upstream_exergy_factor if body.upstream_exergy_factor else 1.0
        lcoex_in = float(body.upstream_value_usd_per_unit) / float(f_e)
        chained_from = f"upstream:{body.upstream_metric_id or 'value'} (f_e={f_e})"
    if lcoex_in is None:
        raise HTTPException(422, "Provide one of: lcoex_in_usd_per_kwh_ex, scenario_id, or upstream_value_usd_per_unit (+ upstream_exergy_factor).")
    vals["output_type"] = vals.get("output_type") or "heat"
    vals["lcoex_in_usd_per_kwh_ex"] = float(lcoex_in)
    vals["chained_from"] = chained_from
    result = _run_metric("lcoex", vals, True, x_actor, scope="from_upstream")
    result["chained_from"] = chained_from
    return result

@app.post("/api/v1/levelized/save-as-scenario", status_code=201)
def v1_levelized_save(body: LevelizedSaveIn, x_actor: str = Header("analyst")):
    result = _run_metric(body.metric_id, body.values, True, x_actor, scope="save_as_scenario")
    now = datetime.now(timezone.utc).isoformat(); sid = str(uuid.uuid4())
    base_inputs = dict(body.base_inputs or {})
    # Finance integration: saved levelized result becomes a carrier_savings line
    # (annual margin = output x (product price - levelized cost)) when the base
    # project has a technology and a product price is supplied.
    fr = result.get("finance_ready") or {}
    if base_inputs.get("technology") and body.product_price_usd_per_unit is not None and fr.get("annual_output"):
        margin_unit = float(body.product_price_usd_per_unit) - float(result["value"])
        cs = dict(base_inputs.get("carrier_savings") or {})
        cs[f"levelized:{body.metric_id}"] = {"qty_saved": float(fr["annual_output"]),
                                             "unit_price": margin_unit, "escalation": 0.02,
                                             "annual_money_saved": float(fr["annual_output"]) * margin_unit}
        base_inputs["carrier_savings"] = cs
    payload = {"kind": "levelized", "metric_id": body.metric_id, "values": body.values,
               "result": result, "base_inputs": base_inputs,
               "product_price_usd_per_unit": body.product_price_usd_per_unit}
    with db() as c:
        c.execute("INSERT INTO scenarios VALUES(?,?,?,?,?)", (sid, "levelized", body.name, json.dumps(payload), now))
    emit("scenario.created", {"scenario": body.name, "kind": "levelized", "metric_id": body.metric_id},
         x_actor, "add_scenario", "levelized")
    return {"scenario_id": sid, "name": body.name, "metric_id": body.metric_id, "result": result,
            "finance_integration": "base_inputs.carrier_savings injected" if base_inputs.get("carrier_savings") else "stored result only (supply base_inputs.technology + product_price_usd_per_unit to inject into Finance cash flow)"}

@app.get("/api/v1/levelized/{scenario_id}")
def v1_levelized_get(scenario_id: str):
    with db() as c:
        row = c.execute("SELECT * FROM scenarios WHERE id=?", (scenario_id,)).fetchone()
    if not row: raise HTTPException(404, "Levelized scenario not found")
    payload = json.loads(row["payload"])
    if payload.get("kind") != "levelized":
        raise HTTPException(404, "Scenario is not a levelized-cost scenario")
    result = _run_metric(payload["metric_id"], payload.get("values") or {}, False, "analyst")
    return {"scenario_id": row["id"], "name": row["name"], "created_at": row["created_at"],
            "metric_id": payload["metric_id"], "values": payload.get("values") or {},
            "base_inputs": payload.get("base_inputs") or {}, "result": result}

@app.post("/api/v1/levelized/export")
def v1_levelized_export(body: LevelizedExportIn, x_actor: str = Header("analyst")):
    """XLSX/PDF export of one levelized metric (trace + assumptions & citations)."""
    result = _run_metric(body.metric_id, body.values, True, x_actor, scope="export")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    metric = _metric_or_400(body.metric_id)
    if body.format == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Levelized Result"
        ws.append(["EEFA Levelized Cost", result["display_name"], stamp])
        ws.append(["Value", result["value"], result["unit"]])
        ws.append(["Boundary", result["boundary"]])
        ws.append(["Selector", json.dumps(result.get("selector") or {})])
        ws.append([]); ws.append(["Alternative units", json.dumps(result.get("alternatives") or {})])
        ws.append(["Carbon ready", json.dumps(result.get("carbon_ready") or {})])
        ws.append(["Finance ready", json.dumps(result.get("finance_ready") or {})])
        ws.append(["Warnings", "; ".join(result["warnings"]) or "none"])
        ws2 = wb.create_sheet("Trace"); ws2.append(["intermediate", "value"])
        for k, val in (result.get("trace") or {}).items(): ws2.append([k, json.dumps(val) if isinstance(val, (dict, list)) else val])
        ws3 = wb.create_sheet("Assumptions & Citations"); ws3.append(["field", "value", "unit", "source"])
        for k, a in (result.get("assumptions") or {}).items():
            ws3.append([k, a.get("value"), a.get("unit"), a.get("source", "")])
        path = REPORTS_DIR / f"levelized_{body.metric_id}_{stamp}.xlsx"; wb.save(path)
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if body.format == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        path = REPORTS_DIR / f"levelized_{body.metric_id}_{stamp}.pdf"; styles = getSampleStyleSheet()
        story = [Paragraph(f"EEFA \u2014 {result['display_name']}", styles["Title"]),
                 Paragraph(f"Value: <b>{result['value']} {result['unit']}</b> \u00b7 {datetime.now(timezone.utc).isoformat()}", styles["Normal"]),
                 Paragraph(f"Boundary: {result['boundary']}", styles["Normal"]), Spacer(1, 8)]
        rows = [["Intermediate", "Value"]] + [[str(k), str(val)[:90]] for k, val in (result.get("trace") or {}).items()]
        tbl = Table(rows); tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
                                                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                                    ("FONTSIZE", (0, 0), (-1, -1), 8)]))
        story.append(tbl); story.append(Spacer(1, 8))
        for w in result["warnings"]: story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Assumptions appendix: every field value, unit and source is listed in the companion XLSX export (Assumptions & Citations sheet).", styles["Normal"]))
        SimpleDocTemplate(str(path), pagesize=A4).build(story)
        return FileResponse(path, filename=path.name, media_type="application/pdf")
    raise HTTPException(400, "format must be xlsx or pdf")


@app.get("/")
def root(): return {"service": "EEFA API", "docs": "/docs", "health": "/api/health", "frontend": "http://localhost:3000"}
