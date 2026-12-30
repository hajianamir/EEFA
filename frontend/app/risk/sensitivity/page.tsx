"use client";
import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { postJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, ResultTable } from "@/components/ui";

const PARAMS = [
  { key: "capex_usd_kw", label: "CAPEX" }, { key: "electricity_price_usd_mwh", label: "Power price" },
  { key: "capacity_factor", label: "Capacity factor" }, { key: "fixed_om_usd_kw_yr", label: "Fixed O&M" },
  { key: "discount_rate", label: "Discount rate" }, { key: "fuel_usd_mwh", label: "Fuel cost" },
];
export default function SensitivityPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [sel, setSel] = useState<string[]>(["capex_usd_kw", "electricity_price_usd_mwh", "capacity_factor"]);
  const [swing, setSwing] = useState(20);
  const [r, setR] = useState<any>(null); const [err, setErr] = useState("");
  const inputs: any = { technology, capacity_kw: d.capacity_kw, capex_usd_kw: d.capex_usd_kw, capacity_factor: d.capacity_factor,
    fixed_om_usd_kw_yr: d.fixed_om_usd_kw_yr, electricity_price_usd_mwh: 80, discount_rate: 0.07, fuel_usd_mwh: 20, debt_fraction: 0.6, debt_rate: 0.05, debt_tenor_years: 15 };
  async function run() {
    setErr("");
    try {
      const params: any = {}; sel.forEach(k => params[k] = [-swing / 100, swing / 100]);
      setR(await postJSON("/api/sensitivity", { inputs, params }));
    } catch (e: any) { setErr(String(e.message || e)); }
  }
  useEffect(() => { run(); }, [sel, swing, technology]); // eslint-disable-line
  const data = (r?.tornado || []).map((t: any) => ({ parameter: t.parameter.replace(/_/g, " "), Swing_kUSD: Math.round(t.swing / 1000) }));
  return (
    <ModuleShell title="Sensitivity Analysis (Tornado)" moduleCode="5.6" helpSlug="risk"
      purpose={`One-way sensitivity of NPV for ${tech.label}: each parameter is varied ±${swing}% while others hold. EN 17463 makes this analysis mandatory. Sorted by NPV swing.`}
      standards={["EN 17463:2021 (mandatory sensitivity)", "ISO/TS 14076 Clause 6.6"]}>
      <ErrorNotice msg={err} />
      <KpiCard label="Base NPV (USD)" value={r ? fmtMoney(r.base) : "—"} tone={r && r.base >= 0 ? "pos" : "neg"} />
      <div className="card" style={{ marginTop: 12 }}>
        <fieldset><legend>Parameters to vary (toggle) &amp; swing ±%</legend>
          <div className="flex" style={{ marginTop: 6, gap: 18, flexWrap: "wrap" }}>
            {PARAMS.map(p => (
              <label key={p.key} className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
                <input type="checkbox" style={{ width: 20, minHeight: 20 }} checked={sel.includes(p.key)}
                  onChange={e => setSel(s => e.target.checked ? [...s, p.key] : s.filter(x => x !== p.key))} /> {p.label}</label>))}
            <label className="field">Swing ±%<input type="number" min={5} max={50} value={swing} onChange={e => setSwing(+e.target.value)} /></label>
          </div></fieldset>
        <div role="img" aria-label="Tornado chart of NPV swing per parameter. Exact values are in the table.">
          <ResponsiveContainer width="100%" height={300}><BarChart data={data} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" /><XAxis type="number" /><YAxis type="category" dataKey="parameter" width={150} /><Tooltip />
            <Bar dataKey="Swing_kUSD" name="NPV swing (kUSD)" fill="#d97706" /></BarChart></ResponsiveContainer></div>
      </div>
      {r && <ResultTable caption="Sensitivity results (NPV, USD)" head={["Parameter", "NPV at low", "NPV at high", "Swing"]}
        rows={r.tornado.map((t: any) => [t.parameter, fmtMoney(t.value_low), fmtMoney(t.value_high), fmtMoney(t.swing)])} />}
    </ModuleShell>
  );
}
