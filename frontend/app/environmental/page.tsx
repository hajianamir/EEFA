"use client";
import { useEffect, useMemo, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { EnvironmentalResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField, TechParamFields } from "@/components/ui";

export default function EnvPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [capKw, setCapKw] = useState(() => d.capacity_kw);
  const [socialCost, setSocialCost] = useState(50);
  const [waterPrice, setWaterPrice] = useState(0.5);
  const [embodied, setEmbodied] = useState(1.2);
  const [params, setParams] = useState<Record<string, number>>(() => Object.fromEntries(tech.fields.map((f) => [f.key, f.def])));
  const [r, setR] = useState<EnvironmentalResult | null>(null);
  const [err, setErr] = useState("");
  // Reset tech-derived fields during render when technology/carrier changes
  // (render-phase adjustment per React docs; F10 restructure — replaces the
  // set-state-in-effect reset below).
  const techKey = `${technology}|${carrier}`;
  const [prevTechKey, setPrevTechKey] = useState(techKey);
  if (prevTechKey !== techKey) {
    setPrevTechKey(techKey);
    setParams(Object.fromEntries(tech.fields.map((f) => [f.key, f.def])));
    setCapKw(d.capacity_kw);
  }
  // Fetch-on-inputs-change: error cleared during render when inputs change;
  // state set only in promise continuations; stale responses dropped (F10).
  const inputKey = [technology, capKw, socialCost, waterPrice, embodied].join("|");
  const [prevInputKey, setPrevInputKey] = useState(inputKey);
  if (prevInputKey !== inputKey) {
    setPrevInputKey(inputKey);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<EnvironmentalResult>("/api/environmental", {
      technology,
      capacity_kw: capKw,
      social_cost_t: socialCost,
      water_price_m3: waterPrice,
      embodied_mwh_per_kw: embodied,
      discount_rate: 0.07,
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
  }, [technology, capKw, socialCost, waterPrice, embodied]);
  return (
    <ModuleShell
      title="Environmental & Social LCOE"
      moduleCode="5.9"
      helpSlug="environmental"
      purpose={`Lifecycle assessment for ${tech.label}: GWP, water footprint, energy payback time and Social LCOE (financial LCOE + monetised externalities). Use the Water carrier in Savings to cross-check consumptive water use.`}
      standards={["ISO/TS 14076:2025 (eTEA)", "ISO 14040/14044 (LCA)", "GRI disclosure"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Financial LCOE (USD/MWh)" value={r ? fmt2(r.lcoe_usd_mwh) : "—"} />
        <KpiCard label="External cost (USD/MWh)" value={r ? fmt2(r.external_cost_usd_mwh) : "—"} tone="neg" />
        <KpiCard label="Social LCOE (USD/MWh)" value={r ? fmt2(r.social_lcoe_usd_mwh) : "—"} tone="pos" />
        <KpiCard label="Lifetime GWP (tCO₂e)" value={r ? fmtMoney(r.lifetime_gwp_tco2e) : "—"} />
        <KpiCard label="Lifetime water (m³)" value={r ? fmtMoney(r.lifetime_water_m3) : "—"} />
        <KpiCard label="Energy payback (yrs)" value={r ? fmt2(r.epbt_years) : "—"} sub="EPBT" />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField label="Capacity" unit="kW" value={capKw} onChange={setCapKw} />
          <NumField
            label="Social cost of carbon"
            unit="USD/tCO₂e"
            value={socialCost}
            onChange={setSocialCost}
            hint="Damage cost used for externality pricing."
          />
          <NumField label="Water price" unit="USD/m³" value={waterPrice} onChange={setWaterPrice} step={0.1} />
          <NumField
            label="Embodied energy"
            unit="MWh/kW built"
            value={embodied}
            onChange={setEmbodied}
            step={0.1}
            hint="Manufacturing + construction energy per kW."
          />
        </div>
        <TechParamFields fields={tech.fields} values={params} onChange={(k, v) => setParams((p) => ({ ...p, [k]: v }))} />
        <p className="formula" tabIndex={0} style={{ marginTop: 10 }}>
          Social LCOE = LCOE + (GWP_kg/MWh ÷ 1000)·SCC + Water_m3/MWh·price_water · EPBT = Embodied_MWh ÷ Annual_generation_MWh
        </p>
        <p className="hint">
          {r
            ? `${tech.label}: ${fmt2(r.gwp_kg_mwh)} kgCO₂e/MWh lifecycle, ${fmt2(r.water_m3_mwh)} m³ water/MWh, lifetime generation ${fmtMoney(r.lifetime_generation_mwh)} MWh.`
            : ""}
        </p>
      </div>
    </ModuleShell>
  );
}
