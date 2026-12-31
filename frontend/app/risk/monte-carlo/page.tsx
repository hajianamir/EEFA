"use client";
import { useMemo, useState } from "react";
import { Chart } from "@/components/Chart";
import { errMsg, postJSON } from "@/lib/api";
import type { MonteCarloResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney, fmtPct } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

export default function McPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [n, setN] = useState(1000);
  const [seed, setSeed] = useState(42);
  const [cfStd, setCfStd] = useState(0.03);
  const [priceStd, setPriceStd] = useState(12);
  const [capexStdPct, setCapexStdPct] = useState(10);
  const [r, setR] = useState<MonteCarloResult | null>(null);
  const [pct, setPct] = useState(0);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    setErr("");
    setBusy(true);
    setPct(0);
    const token = useStore.getState().token;
    const es = new EventSource(`/api/monte-carlo/stream?n=${Math.max(100, n)}&seed=${seed}${token ? `&access_token=${encodeURIComponent(token)}` : ""}`);
    es.addEventListener("progress", (ev: MessageEvent<string>) => {
      try {
        setPct((JSON.parse(ev.data) as { pct?: number }).pct || 0);
      } catch {}
    });
    es.addEventListener("done", () => es.close());
    es.onerror = () => es.close();
    try {
      const inputs = {
        technology,
        capacity_kw: d.capacity_kw,
        capex_usd_kw: d.capex_usd_kw,
        capacity_factor: d.capacity_factor,
        electricity_price_usd_mwh: 80,
        discount_rate: 0.07,
        debt_fraction: 0.6,
        debt_rate: 0.05,
        debt_tenor_years: 15,
      };
      setR(
        await postJSON<MonteCarloResult>("/api/monte-carlo", {
          inputs,
          n,
          seed,
          distributions: {
            capacity_factor: { dist: "normal", mean: d.capacity_factor, std: cfStd, bounds: [0.02, 0.97] },
            capex_usd_kw: { dist: "normal", mean: d.capex_usd_kw, std: (d.capex_usd_kw * capexStdPct) / 100, bounds: [200, 30000] },
            electricity_price_usd_mwh: { dist: "normal", mean: 80, std: priceStd, bounds: [5, 400] },
          },
        }),
      );
      setPct(100);
    } catch (e: unknown) {
      setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  }
  const hist = useMemo(() => {
    if (!r?.npv_samples) return [];
    const s = [...r.npv_samples].sort((a: number, b: number) => a - b);
    const bins: { bin: string; count: number }[] = [];
    const B = 12;
    const lo = s[0],
      hi = s[s.length - 1],
      w = (hi - lo) / B || 1;
    for (let i = 0; i < B; i++) {
      const a = lo + i * w,
        b = a + w;
      bins.push({ bin: `${Math.round(a / 1000)}k`, count: s.filter((x: number) => x >= a && (i === B - 1 ? x <= b : x < b)).length });
    }
    return bins;
  }, [r]);
  return (
    <ModuleShell
      title="Monte Carlo Simulation · VaR / CVaR"
      moduleCode="5.6"
      helpSlug="risk"
      purpose={`Seeded probabilistic NPV for ${tech.label}: capacity factor, CAPEX and power price are drawn from normal distributions (means from the ${tech.source} registry row). Progress streams live via SSE; the same seed reproduces identical results.`}
      standards={["EN 17463 scenario analysis", "ISO/TS 14076 Clause 6.6"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Median NPV (USD)" value={r ? fmtMoney(r.npv_median) : "—"} tone={r && Number(r.npv_median) >= 0 ? "pos" : "neg"} />
        <KpiCard label="P5 – P95 NPV" value={r ? `${fmtMoney(r.npv_p5)} … ${fmtMoney(r.npv_p95)}` : "—"} sub="90% interval" />
        <KpiCard label="P(NPV > 0)" value={r ? fmtPct(r.prob_npv_positive) : "—"} />
        <KpiCard label="VaR95 downside (USD)" value={r ? fmtMoney(r.var_95_npv_loss) : "—"} tone="neg" sub="−P5(NPV)" />
        <KpiCard label="CVaR95 downside (USD)" value={r ? fmtMoney(r.cvar_95_npv_loss) : "—"} tone="neg" sub="Mean of worst 5%" />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField label="Simulations" value={n} onChange={setN} min={50} max={20000} step={100} />
          <NumField label="Random seed" value={seed} onChange={setSeed} hint="Fix for reproducibility." />
          <NumField label="Capacity-factor σ" unit="0–1" value={cfStd} onChange={setCfStd} step={0.005} />
          <NumField label="Power-price σ" unit="USD/MWh" value={priceStd} onChange={setPriceStd} />
          <NumField label="CAPEX σ" unit="%" value={capexStdPct} onChange={setCapexStdPct} />
        </div>
        <label htmlFor="mcprog" style={{ fontWeight: 700 }}>
          Simulation progress
        </label>
        <progress id="mcprog" value={pct} max={100} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} />
        <div className="btnrow">
          <button onClick={run} disabled={busy}>
            {busy ? "Simulating…" : `Run ${n} simulations`}
          </button>
        </div>
      </div>
      {hist.length > 0 && (
        <div className="card" style={{ marginTop: 12 }}>
          <h3 style={{ marginTop: 0 }}>NPV distribution (sampled deciles)</h3>
          <Chart
            ariaLabel="Histogram of simulated NPV values in thousands of USD (bin edges on the horizontal axis). Summary statistics are in the KPI cards."
            data={[{ x: hist.map((b) => b.bin), y: hist.map((b) => b.count), type: "bar", name: "Simulations", marker: { color: "#3b82c4" } }]}
            layout={{ xaxis: { title: "NPV bin (kUSD)" }, yaxis: { title: "Simulations" } }}
            height={260}
          />
        </div>
      )}
    </ModuleShell>
  );
}
