"use client";
import { useEffect, useMemo, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { ClimateResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

const SSP_LIST = ["SSP1-1.9", "SSP1-2.6", "SSP2-4.5", "SSP3-7.0", "SSP5-8.5"];
export default function ClimatePage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [ssp, setSsp] = useState("SSP2-4.5");
  const [gen, setGen] = useState(() => Math.round(d.capacity_kw * d.capacity_factor * 8.76));
  const [opex, setOpex] = useState(() => Math.round(d.capacity_kw * d.fixed_om_usd_kw_yr));
  const [adaptCost, setAdaptCost] = useState(500000);
  const [adaptRed, setAdaptRed] = useState(50);
  const [r, setR] = useState<ClimateResult | null>(null);
  const [err, setErr] = useState("");
  // Reset tech-derived fields during render when technology/carrier changes
  // (render-phase adjustment per React docs; F10 restructure).
  const techKey = `${technology}|${carrier}`;
  const [prevTechKey, setPrevTechKey] = useState(techKey);
  if (prevTechKey !== techKey) {
    setPrevTechKey(techKey);
    setGen(Math.round(d.capacity_kw * d.capacity_factor * 8.76));
    setOpex(Math.round(d.capacity_kw * d.fixed_om_usd_kw_yr));
  }
  // Fetch-on-inputs-change: error cleared during render when inputs change;
  // state set only in promise continuations; stale responses dropped (F10).
  // (The discarded `/api/portfolio` probe call that previously lived here was
  // dead code — its result was never rendered — and is removed.)
  const inputKey = [ssp, gen, opex, adaptCost, adaptRed].join("|");
  const [prevInputKey, setPrevInputKey] = useState(inputKey);
  if (prevInputKey !== inputKey) {
    setPrevInputKey(inputKey);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<ClimateResult>("/api/climate", {
      scenario: ssp,
      annual_generation_mwh: gen,
      annual_opex: opex,
      adaptation_cost: adaptCost,
      adaptation_loss_reduction_pct: adaptRed,
    })
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
  }, [ssp, gen, opex, adaptCost, adaptRed]);
  const [esc, setEsc] = useState(15);
  const [delay, setDelay] = useState(6);
  const [revLoss, setRevLoss] = useState(120000);
  const [ld, setLd] = useState(20000);
  const scRisk = delay * Math.max(0, revLoss - ld);
  return (
    <ModuleShell
      title="Climate Resilience & Supply Chain"
      moduleCode="5.14"
      helpSlug="climate"
      purpose={`IPCC AR6 SSP-RCP stress test for ${tech.label}: flood/storm/heat multipliers translate into generation loss and O&M uplift; adaptation is appraised as a cost–benefit (PV avoided loss − adaptation cost). Local-content and supply-chain delay risks are modelled below.`}
      standards={["IPCC AR6 SSP-RCP", "ISO/TS 14076 Clause 6.7 interpretation"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Scenario" value={ssp} sub={r ? `≈${fmt2(r.warming_2100)} °C by 2100` : ""} />
        <KpiCard label="PV climate loss (USD)" value={r ? fmtMoney(r.pv_climate_loss_usd) : "—"} tone="neg" />
        <KpiCard
          label="Adaptation benefit PV (USD)"
          value={r ? fmtMoney(r.adaptation_benefit_pv_usd) : "—"}
          tone={r && Number(r.adaptation_benefit_pv_usd) > 0 ? "pos" : "neg"}
          sub={r && Number(r.adaptation_benefit_pv_usd) > 0 ? "Adaptation pays back" : "Adaptation does not pay at these inputs"}
        />
        <KpiCard
          label="Annual generation loss"
          value={r ? `${fmtMoney(r.annual_generation_loss_mwh)} MWh` : "—"}
          sub={r ? `adapted: ${fmtMoney(r.adapted_generation_loss_mwh)} MWh` : ""}
        />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <label className="field">
            IPCC scenario (SSP–RCP)
            <select value={ssp} onChange={(e) => setSsp(e.target.value)}>
              {SSP_LIST.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <span className="hint">SSP1-1.9 (1.5 °C) → SSP5-8.5 (4.4 °C by 2100, AR6 best estimates).</span>
          </label>
          <NumField label="Annual generation" unit="MWh/yr" value={gen} onChange={setGen} />
          <NumField label="Annual O&M" unit="USD/yr" value={opex} onChange={setOpex} />
          <NumField label="Adaptation cost (one-off)" unit="USD" value={adaptCost} onChange={setAdaptCost} hint="Flood defences, cooling, hardening…" />
          <NumField label="Loss reduction from adaptation" unit="%" value={adaptRed} onChange={setAdaptRed} min={0} max={100} />
        </div>
        {r && (
          <p className="hint" style={{ marginTop: 8 }}>
            Multipliers — flood ×{r.flood_mult}, storm ×{r.storm_mult}, heat ×{r.heat_mult}; O&M uplift {r.opex_uplift_pct}%/yr, generation loss{" "}
            {r.gen_loss_pct}%/yr (before adaptation).
          </p>
        )}
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>Supply-chain risk (panels, turbines, transformers)</h3>
        <div className="grid inputs">
          <NumField label="Component price escalation" unit="%" value={esc} onChange={setEsc} />
          <NumField label="Delivery delay" unit="months" value={delay} onChange={setDelay} />
          <NumField label="Monthly revenue at risk" unit="USD/mo" value={revLoss} onChange={setRevLoss} />
          <NumField label="Liquidated damages protection" unit="USD/mo" value={ld} onChange={setLd} />
        </div>
        <p style={{ marginTop: 10 }}>
          Net exposure from delay: <strong className="num">{fmtMoney(scRisk)} USD</strong>
          <span className="hint">
            {" "}
            = months × max(0, revenue loss − LDs). Escalation of {esc}% applies to imported components — combine with a local-content share in the Investment
            case to reduce exposure.
          </span>
        </p>
      </div>
    </ModuleShell>
  );
}
