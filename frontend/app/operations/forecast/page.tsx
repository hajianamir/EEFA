"use client";
import { useEffect, useMemo, useState } from "react";
import { Chart } from "@/components/Chart";
import { errMsg, postJSON } from "@/lib/api";
import type { ForecastResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmtMoney, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

export default function ForecastPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [seriesText, setSeriesText] = useState("8200, 8450, 8100, 8700, 9100, 8950, 9300, 9600, 9450, 9800, 10100, 10300");
  const [periods, setPeriods] = useState(12);
  const [age, setAge] = useState(10);
  const [r, setR] = useState<ForecastResult | null>(null);
  const [err, setErr] = useState("");
  const series = useMemo(
    () =>
      seriesText
        .split(/[,\s]+/)
        .filter(Boolean)
        .map(Number)
        .filter((x) => isFinite(x)),
    [seriesText],
  );
  const seriesInvalid = series.length < 2;
  // Fetch-on-inputs-change: error cleared during render when inputs change;
  // state set only in continuations; stale responses dropped (F10). The
  // "at least two observations" message is derived state (shown below in
  // place of the fetch error while the series is invalid).
  const inputKey = [seriesText, periods, age].join("|");
  const [prevInputKey, setPrevInputKey] = useState(inputKey);
  if (prevInputKey !== inputKey) {
    setPrevInputKey(inputKey);
    if (err) setErr("");
  }
  useEffect(() => {
    if (seriesInvalid) return;
    let cancelled = false;
    postJSON<ForecastResult>("/api/forecast", { series, periods, age_years: age })
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
  }, [series, periods, age, seriesInvalid]);
  const fc = r?.forecast ?? [];
  const lo80 = r?.lower_80 ?? [];
  const up80 = r?.upper_80 ?? [];
  const data = fc.map((v, i) => ({
    period: `+${i + 1}`,
    Forecast: Math.round(v),
    Lower80: Math.round(lo80[i] ?? 0),
    Upper80: Math.round(up80[i] ?? 0),
  }));
  const pm = r?.predictive_maintenance;
  return (
    <ModuleShell
      title="Forecasting & Predictive Maintenance"
      moduleCode="5.13"
      helpSlug="operations"
      purpose={`Holt exponential smoothing for demand/price/generation series relevant to ${tech.label}, with 80% prediction interval, plus a Weibull-hazard predictive-maintenance cost estimate by asset age.`}
      standards={["Holt (1957) ETS", "statsmodels/Prophet are registry extensions"]}
    >
      <ErrorNotice msg={seriesInvalid ? "Enter at least two numeric observations separated by commas." : err} />
      <div className="grid kpis">
        <KpiCard label="Next-period forecast" value={r ? fmtMoney(r.forecast[0]) : "—"} sub={`units of your series (e.g. MWh/month, ${carrier})`} />
        <KpiCard label="Trend per period" value={r ? fmt2(r.trend) : "—"} />
        <KpiCard label="Residual σ" value={r ? fmt2(r.sigma) : "—"} sub="Drives the 80% band" />
        <KpiCard
          label="Expected O&M at age shown"
          value={pm ? fmtMoney(pm.total_expected_om_usd) : "—"}
          tone="neg"
          sub={pm ? `hazard ${pm.annual_hazard_rate.toExponential(2)}/yr` : ""}
        />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <label className="field">
          Historical series (comma-separated numbers)
          <textarea rows={3} value={seriesText} onChange={(e) => setSeriesText(e.target.value)} aria-label="Historical series, comma separated" />
        </label>
        <div className="grid inputs" style={{ marginTop: 10 }}>
          <NumField label="Forecast horizon" unit="periods" value={periods} onChange={setPeriods} min={1} max={60} />
          <NumField label="Asset age" unit="years" value={age} onChange={setAge} min={0} step={0.5} hint="Weibull shape 2, scale 30 yrs." />
        </div>
        <Chart
          ariaLabel="Forecast line chart with dashed lower and upper 80 percent prediction interval lines for future periods."
          data={
            data.length
              ? [
                  {
                    x: data.map((d) => d.period),
                    y: data.map((d) => d.Forecast),
                    type: "scatter",
                    mode: "lines+markers",
                    name: "Forecast",
                    line: { color: "#0b6e4f" },
                  },
                  {
                    x: data.map((d) => d.period),
                    y: data.map((d) => d.Lower80),
                    type: "scatter",
                    mode: "lines",
                    name: "Lower 80%",
                    line: { color: "#94a3b8", dash: "dash" },
                  },
                  {
                    x: data.map((d) => d.period),
                    y: data.map((d) => d.Upper80),
                    type: "scatter",
                    mode: "lines",
                    name: "Upper 80%",
                    line: { color: "#94a3b8", dash: "dash" },
                  },
                ]
              : []
          }
          layout={{ xaxis: { title: "Future period" }, yaxis: { title: "Value" }, legend: { orientation: "h" } }}
          height={260}
          className="mt-3"
        />
        <p className="formula" tabIndex={0} style={{ marginTop: 8 }}>
          Level/Trend Holt updates (α, β) · Forecast_h = level + h·trend · Hazard h(t) = (k/λ)(t/λ)^(k−1)
        </p>
      </div>
    </ModuleShell>
  );
}
