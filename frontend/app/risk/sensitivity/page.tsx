"use client";
import { useEffect, useMemo, useState } from "react";
import { Chart } from "@/components/Chart";
import { errMsg, postJSON } from "@/lib/api";
import type { SensitivityResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, ResultTable } from "@/components/ui";

const PARAMS = [
  { key: "capex_usd_kw", label: "CAPEX" },
  { key: "electricity_price_usd_mwh", label: "Power price" },
  { key: "capacity_factor", label: "Capacity factor" },
  { key: "fixed_om_usd_kw_yr", label: "Fixed O&M" },
  { key: "discount_rate", label: "Discount rate" },
  { key: "fuel_usd_mwh", label: "Fuel cost" },
];
export default function SensitivityPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [sel, setSel] = useState<string[]>(["capex_usd_kw", "electricity_price_usd_mwh", "capacity_factor"]);
  const [swing, setSwing] = useState(20);
  const [r, setR] = useState<SensitivityResult | null>(null);
  const [err, setErr] = useState("");
  const inputs = useMemo(
    () => ({
      technology,
      capacity_kw: d.capacity_kw,
      capex_usd_kw: d.capex_usd_kw,
      capacity_factor: d.capacity_factor,
      fixed_om_usd_kw_yr: d.fixed_om_usd_kw_yr,
      electricity_price_usd_mwh: 80,
      discount_rate: 0.07,
      fuel_usd_mwh: 20,
      debt_fraction: 0.6,
      debt_rate: 0.05,
      debt_tenor_years: 15,
    }),
    [technology, d],
  );
  // Fetch-on-inputs-change: error cleared during render when inputs change;
  // state set only in continuations; stale responses dropped (F10).
  const [prevFetchInputs, setPrevFetchInputs] = useState({ sel, swing, technology });
  if (prevFetchInputs.sel !== sel || prevFetchInputs.swing !== swing || prevFetchInputs.technology !== technology) {
    setPrevFetchInputs({ sel, swing, technology });
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    const params: Record<string, [number, number]> = {};
    sel.forEach((k) => (params[k] = [-swing / 100, swing / 100]));
    postJSON<SensitivityResult>("/api/sensitivity", { inputs, params })
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
  }, [sel, swing, technology, inputs]);
  const data = (r?.tornado || []).map((t) => ({ parameter: t.parameter.replace(/_/g, " "), Swing_kUSD: Math.round(t.swing / 1000) }));
  return (
    <ModuleShell
      title="Sensitivity Analysis (Tornado)"
      moduleCode="5.6"
      helpSlug="risk"
      purpose={`One-way sensitivity of NPV for ${tech.label}: each parameter is varied ±${swing}% while others hold. EN 17463 makes this analysis mandatory. Sorted by NPV swing.`}
      standards={["EN 17463:2021 (mandatory sensitivity)", "ISO/TS 14076 Clause 6.6"]}
    >
      <ErrorNotice msg={err} />
      <KpiCard label="Base NPV (USD)" value={r ? fmtMoney(r.base) : "—"} tone={r && r.base >= 0 ? "pos" : "neg"} />
      <div className="card" style={{ marginTop: 12 }}>
        <fieldset>
          <legend>Parameters to vary (toggle) &amp; swing ±%</legend>
          <div className="flex" style={{ marginTop: 6, gap: 18, flexWrap: "wrap" }}>
            {PARAMS.map((p) => (
              <label key={p.key} className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
                <input
                  type="checkbox"
                  style={{ width: 20, minHeight: 20 }}
                  checked={sel.includes(p.key)}
                  onChange={(e) => setSel((s) => (e.target.checked ? [...s, p.key] : s.filter((x) => x !== p.key)))}
                />{" "}
                {p.label}
              </label>
            ))}
            <label className="field">
              Swing ±%
              <input type="number" min={5} max={50} value={swing} onChange={(e) => setSwing(+e.target.value)} />
            </label>
          </div>
        </fieldset>
        <Chart
          ariaLabel="Tornado chart of NPV swing per parameter in thousands of USD. Exact values are in the table below."
          data={[
            {
              y: data.map((d) => d.parameter),
              x: data.map((d) => d.Swing_kUSD),
              type: "bar",
              orientation: "h",
              name: "NPV swing (kUSD)",
              marker: { color: "#d97706" },
            },
          ]}
          layout={{ xaxis: { title: "NPV swing (kUSD)" }, yaxis: { autorange: "reversed" } }}
          height={300}
        />
      </div>
      {r && (
        <ResultTable
          caption="Sensitivity results (NPV, USD)"
          head={["Parameter", "NPV at low", "NPV at high", "Swing"]}
          rows={r.tornado.map((t) => [t.parameter, fmtMoney(t.value_low), fmtMoney(t.value_high), fmtMoney(t.swing)])}
        />
      )}
    </ModuleShell>
  );
}
