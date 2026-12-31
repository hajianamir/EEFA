"use client";
import { useEffect, useMemo, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { CarbonResult, CbdcResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmtMoney } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

const METHODOLOGIES = [
  ["VMR0017", "Verra — Grid-connected renewable electricity (CCP-approved)"],
  ["VM0047", "Verra — Afforestation/Reforestation/Revegetation (CCP-approved)"],
  ["VM0044", "Verra — Biochar (CCP-approved)"],
  ["ACM0008", "Verra — Coal mine methane (CCP-approved)"],
  ["VM0052", "Verra — Accelerated coal retirement (CCP-approved 2026)"],
  ["GS-RECH", "Gold Standard — Clean cooking/heating (CCP-approved)"],
  ["GS-JUST", "Gold Standard — JUST fossil-generator replacement (CCP-approved)"],
  ["CUSTOM", "Custom / non-CCP methodology (will be rejected)"],
];
const EF_PRESETS: Record<string, number> = {
  "Grid average (EU)": 0.23,
  "Gas CCGT displaced": 0.37,
  "Coal displaced": 0.85,
  "Oil displaced": 0.65,
  "Project zero-emission": 0,
};

export default function CarbonPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [gen, setGen] = useState(100000);
  const [efLabel, setEfLabel] = useState("Grid average (EU)");
  const [projEf, setProjEf] = useState(0);
  const [method, setMethod] = useState("VMR0017");
  const [removalType, setRemovalType] = useState("reduction");
  const [direct, setDirect] = useState(true);
  const [additional, setAdditional] = useState(true);
  const [uncertainty, setUncertainty] = useState(10);
  const [buffer, setBuffer] = useState(5);
  const [price, setPrice] = useState(25);
  const [r, setR] = useState<CarbonResult | null>(null);
  const [err, setErr] = useState("");
  const [mrvDone, setMrvDone] = useState<string[]>(["monitoring_plan", "monitoring"]);
  const [cbdc, setCbdc] = useState<CbdcResult | null>(null);
  const [cbdcBalance, setCbdcBalance] = useState(5000000);

  const payload = useMemo(
    () => ({
      generation_mwh: gen,
      baseline_ef_t_mwh: EF_PRESETS[efLabel],
      project_ef_t_mwh: projEf,
      methodology: method,
      removal_type: removalType,
      direct_measurement: direct,
      additionality: additional,
      uncertainty_pct: uncertainty,
      buffer_pct: buffer / 100,
    }),
    [gen, efLabel, projEf, method, removalType, direct, additional, uncertainty, buffer],
  );

  // Fetch-on-payload-change: error cleared during render when the payload
  // changes; state set only in promise continuations; on error the previous
  // result is cleared (previous behaviour); stale responses dropped (F10).
  const [prevPayload, setPrevPayload] = useState(payload);
  if (prevPayload !== payload) {
    setPrevPayload(payload);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<CarbonResult>("/api/carbon", payload)
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setR(null);
          setErr(errMsg(e));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [payload]);
  async function settle() {
    if (!r) return;
    setErr("");
    try {
      setCbdc(await postJSON<CbdcResult>("/api/cbdc-settlement", { credits_t: r.net_credits_tco2e, price_usd_t: price, buyer_cbdc_balance: cbdcBalance }));
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  const mrv = ["monitoring_plan", "monitoring", "reporting", "verification", "issuance", "cbdc_settlement"];
  const nextStage = mrv.find((s) => !mrvDone.includes(s));
  const needsDirect = ["daccu", "nature-based", "removal"].includes(removalType);

  return (
    <ModuleShell
      title="Carbon Module — Removal, Economics & CBDC Settlement"
      moduleCode="5.3"
      helpSlug="carbon"
      purpose={`Net CO₂e credits for ${tech.label} with additionality, uncertainty deduction and buffer pool — only ICVCM CCP-approved Verra/Gold Standard methodologies are accepted, and direct measurement is mandatory for DACCU/nature-based removals.`}
      standards={["ICVCM CCP Framework", "Verra VCS v5", "Gold Standard", "BIS Project Genesis 2.0"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Gross avoided (tCO₂e)" value={r ? fmtMoney(r.gross_tco2e) : "—"} />
        <KpiCard
          label="Net credits (tCO₂e)"
          value={r ? fmtMoney(r.net_credits_tco2e) : "rejected"}
          tone={r ? "pos" : "neg"}
          sub={r?.ccp_approved ? "CCP-approved methodology" : ""}
        />
        <KpiCard label="Carbon revenue (USD/yr)" value={r ? fmtMoney(Number(r.net_credits_tco2e) * price) : "—"} tone="pos" sub={`at ${price} USD/t`} />
        <KpiCard label="CBDC settlement" value={cbdc ? cbdc.status : "not run"} sub={cbdc ? `${fmtMoney(cbdc.total_cbdc_usd)} USD atomic DvP` : ""} />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField label="Annual generation" unit="MWh/yr" value={gen} onChange={setGen} />
          <label className="field">
            Baseline emission factor (preset)
            <select value={efLabel} onChange={(e) => setEfLabel(e.target.value)}>
              {Object.keys(EF_PRESETS).map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
            <span className="hint">{EF_PRESETS[efLabel]} tCO₂/MWh</span>
          </label>
          <NumField label="Project emission factor" unit="tCO₂/MWh" value={projEf} onChange={setProjEf} step={0.01} />
          <label className="field">
            Methodology (ICVCM CCP)
            <select value={method} onChange={(e) => setMethod(e.target.value)}>
              {METHODOLOGIES.map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Credit type
            <select value={removalType} onChange={(e) => setRemovalType(e.target.value)}>
              <option value="reduction">Emission reduction</option>
              <option value="daccu">DACCU (direct air capture + storage)</option>
              <option value="nature-based">Nature-based removal</option>
              <option value="removal">Other removal</option>
            </select>
            <span className="hint">{needsDirect ? "Direct measurement REQUIRED for this type." : "Standard MRV applies."}</span>
          </label>
          <label className="field">
            Direct measurement in place?
            <select value={String(direct)} onChange={(e) => setDirect(e.target.value === "true")}>
              <option value="true">Yes — continuous direct measurement</option>
              <option value="false">No</option>
            </select>
          </label>
          <label className="field">
            Additionality demonstrated?
            <select value={String(additional)} onChange={(e) => setAdditional(e.target.value === "true")}>
              <option value="true">Yes (investment/barrier test)</option>
              <option value="false">No</option>
            </select>
          </label>
          <NumField
            label="Uncertainty"
            unit="%"
            value={uncertainty}
            onChange={setUncertainty}
            min={0}
            max={40}
            hint="Deducted from gross credits (capped logic per Verra)."
          />
          <NumField
            label="Buffer pool"
            unit="%"
            value={buffer}
            onChange={setBuffer}
            min={0}
            max={60}
            hint="Reversal-risk buffer (forestry typically higher)."
          />
          <NumField label="Carbon price" unit="USD/tCO₂e" value={price} onChange={setPrice} />
        </div>
        <p className="formula" tabIndex={0} style={{ marginTop: 10 }}>
          Net credits = [Gen·(EF_base − EF_proj) − Leakage] · (1 − uncertainty%) · (1 − buffer%)
        </p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(320px,1fr))", marginTop: 12 }}>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>MRV workflow (Verra / Gold Standard)</h3>
          <p className="hint">
            Tick completed stages in order. Next required: <strong>{nextStage || "complete ✓"}</strong>
          </p>
          {mrv.map((s) => (
            <label key={s} className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <input
                type="checkbox"
                style={{ width: 20, minHeight: 20 }}
                checked={mrvDone.includes(s)}
                onChange={(e) => setMrvDone((d) => (e.target.checked ? [...d, s] : d.filter((x) => x !== s)))}
              />{" "}
              {s.replace(/_/g, " ")}
              {s === nextStage && <span className="badge">next</span>}
            </label>
          ))}
        </div>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>CBDC settlement simulation (BIS Genesis pattern)</h3>
          <div className="grid inputs">
            <NumField label="Buyer CBDC balance" unit="USD" value={cbdcBalance} onChange={setCbdcBalance} />
          </div>
          <div className="btnrow">
            <button onClick={settle} disabled={!r}>
              Tokenise &amp; settle (DvP)
            </button>
          </div>
          {cbdc && (
            <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
              <table>
                <caption>Hash-chained settlement ledger</caption>
                <thead>
                  <tr>
                    <th scope="col">Step</th>
                    <th scope="col">Hash</th>
                    <th scope="col">Event</th>
                  </tr>
                </thead>
                <tbody>
                  {cbdc.ledger.map((l, i) => (
                    <tr key={i}>
                      <th scope="row">{i + 1}</th>
                      <td className="num">{l.hash}</td>
                      <td style={{ textAlign: "left" }}>{l.payload}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="hint">
            Atomic delivery-vs-payment: <strong>{cbdc ? String(cbdc.atomic_delivery_vs_payment) : "—"}</strong>. Simulation only — no real CBDC or registry
            transaction (§5.3, disclosure).
          </p>
        </div>
      </div>
    </ModuleShell>
  );
}
