"use client";
import { useEffect, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { RovResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmtMoney } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

const PRESETS = ["Defer investment", "Expand later", "Abandon option"] as const;
export default function RovPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [preset, setPreset] = useState<(typeof PRESETS)[number]>("Defer investment");
  const [good, setGood] = useState(4000000);
  const [bad, setBad] = useState(-1500000);
  const [pGood, setPGood] = useState(0.5);
  const [expandPayoff, setExpandPayoff] = useState(2500000);
  const [waitPayoff, setWaitPayoff] = useState(800000);
  const [staticNpv, setStaticNpv] = useState(1200000);
  const [rate, setRate] = useState(0.07);
  const [r, setR] = useState<RovResult | null>(null);
  const [err, setErr] = useState("");

  function tree() {
    if (preset === "Defer investment")
      return {
        type: "decision",
        name: "Invest now or wait?",
        children: [
          {
            name: "Build now",
            node: {
              type: "chance",
              children: [
                { probability: pGood, node: { type: "terminal", name: "High price", payoff: good } },
                { probability: 1 - pGood, node: { type: "terminal", name: "Low price", payoff: bad } },
              ],
            },
          },
          { name: "Wait one period", node: { type: "terminal", name: "Deferred value", payoff: waitPayoff } },
        ],
      };
    if (preset === "Expand later")
      return {
        type: "decision",
        name: "Expand?",
        children: [
          {
            name: "Expand capacity",
            node: {
              type: "chance",
              children: [
                { probability: pGood, node: { type: "terminal", payoff: good + expandPayoff } },
                { probability: 1 - pGood, node: { type: "terminal", payoff: bad } },
              ],
            },
          },
          {
            name: "Hold",
            node: {
              type: "chance",
              children: [
                { probability: pGood, node: { type: "terminal", payoff: good } },
                { probability: 1 - pGood, node: { type: "terminal", payoff: bad } },
              ],
            },
          },
        ],
      };
    return {
      type: "decision",
      name: "Continue or abandon?",
      children: [
        {
          name: "Continue operating",
          node: {
            type: "chance",
            children: [
              { probability: pGood, node: { type: "terminal", payoff: good } },
              { probability: 1 - pGood, node: { type: "terminal", payoff: bad } },
            ],
          },
        },
        { name: "Abandon (salvage)", node: { type: "terminal", payoff: expandPayoff } },
      ],
    };
  }
  async function run() {
    setErr("");
    try {
      setR(await postJSON<RovResult>("/api/rov", { tree: tree(), discount_rate: rate, static_npv: staticNpv }));
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<RovResult>("/api/rov", { tree: tree(), discount_rate: rate, static_npv: staticNpv })
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
  }, [preset, good, bad, pGood, expandPayoff, waitPayoff, staticNpv, rate]); // eslint-disable-line react-hooks/exhaustive-deps -- tree() reads latest closure state; trigger deps listed explicitly
  return (
    <ModuleShell
      title="Real Options Valuation (ENPV)"
      moduleCode="5.7"
      helpSlug="rov"
      purpose={`Managerial flexibility for ${tech.label} valued by backward induction on a decision tree. Choose a preset option (defer / expand / abandon), edit the payoffs, and compare the Expanded NPV against the static NPV.`}
      standards={["Real-options practice (ENPV)", "EN 17463 scenario consistency"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Expanded NPV (USD)" value={r ? fmtMoney(r.expanded_npv_usd) : "—"} tone="pos" sub="Decision-grade value" />
        <KpiCard label="Optimal first choice" value={r?.optimal_first_choice || "—"} />
        <KpiCard label="Option premium (USD)" value={r?.option_premium_usd != null ? fmtMoney(r.option_premium_usd) : "—"} sub="ENPV − static NPV" />
        <KpiCard label="Static NPV (USD)" value={fmtMoney(staticNpv)} />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <label className="field">
            Managerial option preset
            <select value={preset} onChange={(e) => setPreset(e.target.value as (typeof PRESETS)[number])}>
              {PRESETS.map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
            <span className="hint">Deferral, expansion and abandonment are alternative decision branches.</span>
          </label>
          <NumField
            label={preset === "Abandon option" ? "Salvage payoff" : preset === "Expand later" ? "Expansion incremental payoff" : "Wait / deferred payoff"}
            unit="USD"
            value={preset === "Defer investment" ? waitPayoff : expandPayoff}
            onChange={preset === "Defer investment" ? setWaitPayoff : setExpandPayoff}
          />
          <NumField label="Payoff — favourable outcome" unit="USD" value={good} onChange={setGood} step={100000} />
          <NumField label="Payoff — unfavourable outcome" unit="USD" value={bad} onChange={setBad} step={100000} />
          <NumField label="Probability favourable" unit="0–1" value={pGood} onChange={setPGood} min={0} max={1} step={0.05} />
          <NumField label="Static NPV (no flexibility)" unit="USD" value={staticNpv} onChange={setStaticNpv} step={100000} />
          <NumField label="Discount rate" unit="/yr" value={rate} onChange={setRate} step={0.01} />
        </div>
        <div className="btnrow">
          <button onClick={run}>Evaluate tree (backward induction)</button>
        </div>
        <p className="formula" tabIndex={0} style={{ marginTop: 10 }}>
          ENPV = max over decisions of E[ branch value ] · Option premium = ENPV − static NPV
        </p>
        <p className="hint">{r?.note}</p>
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>Tree being valued</h3>
        <pre style={{ overflowX: "auto", fontSize: 12 }}>{JSON.stringify(tree(), null, 1)}</pre>
      </div>
    </ModuleShell>
  );
}
