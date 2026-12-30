"use client";
import { useEffect, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { postJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmtMoney, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

export default function ForecastPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [seriesText, setSeriesText] = useState("8200, 8450, 8100, 8700, 9100, 8950, 9300, 9600, 9450, 9800, 10100, 10300");
  const [periods, setPeriods] = useState(12); const [age, setAge] = useState(10);
  const [r, setR] = useState<any>(null); const [err, setErr] = useState("");
  async function run() {
    setErr("");
    const series = seriesText.split(/[,\s]+/).filter(Boolean).map(Number).filter((x: number) => isFinite(x));
    if (series.length < 2) { setErr("Enter at least two numeric observations separated by commas."); return; }
    try { setR(await postJSON("/api/forecast", { series, periods, age_years: age })); }
    catch (e: any) { setErr(String(e.message || e)); }
  }
  useEffect(() => { run(); }, [seriesText, periods, age]); // eslint-disable-line
  const data = (r?.forecast || []).map((v: number, i: number) => ({ period: `+${i + 1}`, Forecast: Math.round(v), Lower80: Math.round(r.lower_80[i]), Upper80: Math.round(r.upper_80[i]) }));
  const pm = r?.predictive_maintenance;
  return (
    <ModuleShell title="Forecasting & Predictive Maintenance" moduleCode="5.13" helpSlug="operations"
      purpose={`Holt exponential smoothing for demand/price/generation series relevant to ${tech.label}, with 80% prediction interval, plus a Weibull-hazard predictive-maintenance cost estimate by asset age.`}
      standards={["Holt (1957) ETS", "statsmodels/Prophet are registry extensions"]}>
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Next-period forecast" value={r ? fmtMoney(r.forecast[0]) : "—"} sub={`units of your series (e.g. MWh/month, ${carrier})`} />
        <KpiCard label="Trend per period" value={r ? fmt2(r.trend) : "—"} />
        <KpiCard label="Residual σ" value={r ? fmt2(r.sigma) : "—"} sub="Drives the 80% band" />
        <KpiCard label="Expected O&M at age shown" value={pm ? fmtMoney(pm.total_expected_om_usd) : "—"} tone="neg" sub={pm ? `hazard ${pm.annual_hazard_rate.toExponential(2)}/yr` : ""} />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <label className="field">Historical series (comma-separated numbers)
          <textarea rows={3} value={seriesText} onChange={e => setSeriesText(e.target.value)} aria-label="Historical series, comma separated" /></label>
        <div className="grid inputs" style={{ marginTop: 10 }}>
          <NumField label="Forecast horizon" unit="periods" value={periods} onChange={setPeriods} min={1} max={60} />
          <NumField label="Asset age" unit="years" value={age} onChange={setAge} min={0} step={0.5} hint="Weibull shape 2, scale 30 yrs." />
        </div>
        <div role="img" aria-label="Forecast chart with 80 percent interval bands for future periods." style={{ marginTop: 12 }}>
          <ResponsiveContainer width="100%" height={260}><LineChart data={data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="period" /><YAxis /><Tooltip /><Legend />
            <Line type="monotone" dataKey="Forecast" stroke="#0b6e4f" /><Line type="monotone" dataKey="Lower80" name="Lower 80%" stroke="#94a3b8" strokeDasharray="4 4" /><Line type="monotone" dataKey="Upper80" name="Upper 80%" stroke="#94a3b8" strokeDasharray="4 4" /></LineChart></ResponsiveContainer></div>
        <p className="formula" style={{ marginTop: 8 }}>Level/Trend Holt updates (α, β) · Forecast_h = level + h·trend · Hazard h(t) = (k/λ)(t/λ)^(k−1)</p>
      </div>
    </ModuleShell>
  );
}
