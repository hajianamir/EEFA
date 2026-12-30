"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { postJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { CARRIERS, TECHNOLOGIES, TECH_LIST, defaultsFor, fmtMoney, fmtPct, fmtX } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, TechParamFields } from "@/components/ui";

const MODULE_MAP = [
  { href: "/valuation/lcoe", title: "Core Valuation", desc: "LCOE · VALCOE · Firm LCOE · LCOS per OECD-NEA/EPRI & IEA" },
  { href: "/savings", title: "Carrier Savings", desc: "Water, electricity, gas, heat & cooling vs baseline" },
  { href: "/carbon", title: "Carbon & CBDC", desc: "ICVCM CCP credits, MRV workflow, Genesis-style settlement" },
  { href: "/finance", title: "Finance & Pro-Forma", desc: "NPV/IRR/DSCR/LLCR, sculpted debt, IS/CF/BS (EN 17463)" },
  { href: "/risk/monte-carlo", title: "Risk & Real Options", desc: "Tornado sensitivity, Monte Carlo, VaR/CVaR, ENPV trees" },
  { href: "/operations/dispatch", title: "System & Operations", desc: "Hourly dispatch, storage, DSM, forecasting" },
  { href: "/climate", title: "Climate & Supply Chain", desc: "IPCC SSP scenarios, adaptation CBA, delay risk" },
  { href: "/data", title: "Data, GIS & Library", desc: "NASA POWER / PVGIS connectors, maps, assumption registry" },
];

export default function Dashboard() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const dflt = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [params, setParams] = useState<Record<string, number>>({});
  const [capKw, setCapKw] = useState(10000);
  const [price, setPrice] = useState(80);
  const [result, setResult] = useState<any>(null);
  const [lcoeVal, setLcoeVal] = useState<any>(null);
  const [err, setErr] = useState("");
  const c = CARRIERS[carrier];

  useEffect(() => { setParams(Object.fromEntries(tech.fields.map(f => [f.key, f.def]))); setCapKw(dflt.capacity_kw); setPrice(dflt.price_value); }, [technology]); // eslint-disable-line
  useEffect(() => { setPrice(CARRIERS[carrier].defaultPrice); }, [carrier]);

  async function run() {
    setErr("");
    try {
      const inputs: any = { technology, capacity_kw: capKw, capacity_factor: tech.cf, capex_usd_kw: tech.capex_kw, electricity_price_usd_mwh: carrier === "electricity" ? price : 80, discount_rate: 0.07, debt_fraction: 0.6, debt_rate: 0.05, debt_tenor_years: 15, tax_rate: 0.25, degradation: params["degradation"] ?? 0.005 };
      tech.fields.forEach(f => { if (f.mapped) inputs[f.mapped] = params[f.key]; });
      if (params["fuel_usd_mwh"] != null) inputs.fuel_usd_mwh = params["fuel_usd_mwh"];
      const [cf, lc] = await Promise.all([
        postJSON("/api/cashflow", inputs),
        postJSON("/api/lcoe", { technology, discount_rate: 0.07, degradation: params["degradation"] ?? 0 }),
      ]);
      setResult(cf); setLcoeVal(lc.lcoe_usd_mwh);
    } catch (e: any) { setErr(String(e.message || e)); }
  }
  useEffect(() => { run(); }, [technology, carrier]); // eslint-disable-line

  const ind = result?.indicators || {};
  return (
    <section aria-labelledby="dash-h">
      <p className="crumb">EEFA · Overview</p>
      <h1 id="dash-h">Modular energy-economics platform</h1>
      <p className="lead">Select a <strong>technology</strong> and an <strong>energy carrier</strong> in the top bar — every module below
        (forms, fields, units, defaults and guidance) adapts to your selection. Currently analysing:
        <strong> {tech.label}</strong> ({tech.source}) selling <strong>{c.label}</strong> at <strong>{c.defaultPrice} {c.priceUnit}</strong>.</p>
      <ErrorNotice msg={err} />

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Quick indicators — {tech.label}</h2>
        <div className="grid kpis">
          <KpiCard label="LCOE (USD/MWh)" value={lcoeVal != null ? Number(lcoeVal).toFixed(1) : "—"} sub={tech.source} />
          <KpiCard label="NPV (USD)" value={fmtMoney(ind.npv_usd)} tone={ind.npv_usd >= 0 ? "pos" : "neg"} sub="EN 17463 criterion NPV > 0" />
          <KpiCard label="Project IRR" value={fmtPct(ind.irr)} sub={`WACC hurdle 7.0%`} />
          <KpiCard label="Min DSCR" value={fmtX(ind.min_dscr)} tone={ind.min_dscr && ind.min_dscr < 1.2 ? "neg" : "pos"} sub="Bankability ≥ 1.20x" />
          <KpiCard label="Capacity factor" value={fmtPct(tech.cf)} sub={`${tech.life}-year life`} />
          <KpiCard label="Primary carrier" value={c.label} sub={`${c.qtyUnit} · ${c.priceUnit}`} />
        </div>
        <div className="grid inputs" style={{ marginTop: 14 }}>
          <label className="field">Capacity (kW)<input type="number" value={capKw} min={1} onChange={e => setCapKw(+e.target.value)} /></label>
          <label className="field">{c.priceLabel} ({c.priceUnit})<input type="number" value={price} min={0} step="any" onChange={e => setPrice(+e.target.value)} /><span className="hint">Unit follows the selected carrier.</span></label>
        </div>
        <TechParamFields fields={tech.fields} values={params} onChange={(k, v) => setParams(p => ({ ...p, [k]: v }))} />
        <p className="hint" style={{ marginTop: 8 }}>{tech.notes}</p>
        <div className="btnrow"><button onClick={run}>Recalculate with my parameters</button>
          <Link href="/finance"><button className="secondary" type="button">Open full Finance module →</button></Link></div>
      </div>

      <h2>All modules</h2>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(260px,1fr))" }}>
        {MODULE_MAP.map(m => (
          <Link key={m.href} href={m.href} className="card" style={{ textDecoration: "none", color: "inherit" }}>
            <h3 style={{ marginTop: 0 }}>{m.title}</h3><p style={{ color: "var(--muted)" }}>{m.desc}</p>
            <span style={{ fontWeight: 700, color: "var(--brand)" }}>Open module →</span></Link>
        ))}
      </div>
      <p className="hint" style={{ marginTop: 10 }}>14 technologies in the registry — {TECH_LIST.map(t => t.label).join(" · ").replace(/^\s+/, "")}.</p>
    </section>
  );
}
