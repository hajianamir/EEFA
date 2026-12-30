"use client";
import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { postJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, TECH_LIST, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField, TechParamFields } from "@/components/ui";

export default function LcoePage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [params, setParams] = useState<Record<string, number>>({});
  const [discount, setDiscount] = useState(0.07);
  const [carbonPrice, setCarbonPrice] = useState(50);
  const [capex, setCapex] = useState(tech.capex_kw);
  const [cf, setCf] = useState(tech.cf);
  const [result, setResult] = useState<any>(null);
  const [all, setAll] = useState<any[]>([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    setParams(Object.fromEntries(tech.fields.map(f => [f.key, f.def])));
    setCapex(tech.capex_kw); setCf(tech.cf);
  }, [technology]); // eslint-disable-line

  const payload = useMemo(() => {
    const p: any = { technology, discount_rate: discount, carbon_price_t: carbonPrice, capex_kw: capex, cf };
    tech.fields.forEach(f => { if (f.mapped) p[f.mapped] = params[f.key]; if (f.key === "degradation") p.degradation = params[f.key]; });
    if (params["fuel_usd_mwh"] != null) p.fuel_mwh = params["fuel_usd_mwh"];
    return p;
  }, [technology, discount, carbonPrice, capex, cf, params]); // eslint-disable-line

  async function run() {
    setErr("");
    try {
      setResult(await postJSON("/api/lcoe", payload));
      const rows = await Promise.all(TECH_LIST.map(async t => {
        const r = await postJSON("/api/lcoe", { technology: t.key, discount_rate: discount, carbon_price_t: carbonPrice }).catch(() => null);
        return { tech: t.label.replace(/^Wind — /, ""), lcoe: r ? r.lcoe_usd_mwh : 0 };
      }));
      setAll(rows.sort((a, b) => a.lcoe - b.lcoe));
    } catch (e: any) { setErr(String(e.message || e)); }
  }
  useEffect(() => { run(); }, [payload]); // eslint-disable-line

  return (
    <ModuleShell title="LCOE — Levelised Cost of Electricity" moduleCode="5.1" helpSlug="lcoe"
      purpose={`Discounted lifetime cost divided by discounted generation for ${tech.label} (source: ${tech.source}). Change technology or carrier in the top bar — fields, units and defaults update. Carrier: ${carrier}.`}
      standards={["OECD-NEA/EPRI 2025", "IRENA RPGC 2024", "NREL ATB 2024"]}>
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="LCOE (USD/MWh)" value={result ? fmt2(result.lcoe_usd_mwh) : "—"} sub={tech.label} tone="pos" />
        <KpiCard label="CAPEX (USD/kW)" value={String(capex)} sub={tech.source} />
        <KpiCard label="Capacity factor" value={`${(cf * 100).toFixed(1)}%`} sub={`${tech.life}-yr life`} />
        <KpiCard label="Carbon price (USD/t)" value={String(carbonPrice)} sub="NEA/EPRI illustrative: 50" />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField label="CAPEX" unit="USD/kW" value={capex} onChange={setCapex} min={0} hint="Overnight capital cost incl. grid connection." />
          <NumField label="Capacity factor" unit="0–1" value={cf} onChange={setCf} min={0.01} max={1} hint="Annual generation ÷ (capacity × 8760 h)." />
          <NumField label="Discount rate" unit="/yr" value={discount} onChange={setDiscount} min={0} max={0.3} hint="NEA/EPRI 2025: 5% real; IEA 2020: 7%." />
          <NumField label="Carbon price" unit="USD/tCO₂" value={carbonPrice} onChange={setCarbonPrice} min={0} hint="Applied to the technology emission factor." />
        </div>
        <TechParamFields fields={tech.fields} values={params} onChange={(k, v) => setParams(p => ({ ...p, [k]: v }))} />
        <p className="formula" style={{ marginTop: 10 }}>LCOE = Σ_t (CAPEX_t + FOM_t + VOM_t + Fuel_t + CO₂_t)/(1+r)^t ÷ Σ_t Generation_t/(1+r)^t</p>
        <p className="hint">{tech.notes}</p>
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>All technologies at {Math.round(discount * 100)}% discount, {carbonPrice} USD/t CO₂ (USD/MWh)</h3>
        <div role="img" aria-label="Bar chart comparing LCOE of all technologies, sorted ascending. Exact values are in the table below.">
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={all}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="tech" interval={0} angle={-28} textAnchor="end" height={90} /><YAxis /><Tooltip /><Legend />
              <Bar dataKey="lcoe" name="LCOE USD/MWh" fill="#0b6e4f" /></BarChart>
          </ResponsiveContainer></div>
        <div className="tablewrap"><table><caption>LCOE by technology (USD/MWh)</caption>
          <thead><tr><th scope="col">Technology</th><th scope="col">LCOE</th></tr></thead>
          <tbody>{all.map(r => <tr key={r.tech}><th scope="row">{r.tech}</th><td className="num">{fmt2(r.lcoe)}</td></tr>)}</tbody></table></div>
      </div>
    </ModuleShell>
  );
}
