"use client";
import { useEffect, useState } from "react";
import { postJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField, ResultTable } from "@/components/ui";

export default function ValcoePage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [f, setF] = useState({ energy_x: 55, energy_sys: 70, cap_sys_credit: 0.5, cap_price: 50, flex_sys: 0.6, renewable_share: 0.3, discount: 0.07 });
  const [r, setR] = useState<any>(null);
  const [err, setErr] = useState("");
  /* eslint-disable react-hooks/set-state-in-effect -- intentional trigger deps (effect reads latest state via closure); see also set-state-in-effect justification */
  useEffect(() => {
    setF((s) => ({ ...s }));
  }, [technology]);
  /* eslint-enable react-hooks/set-state-in-effect */
  async function run() {
    setErr("");
    try {
      setR(
        await postJSON("/api/valcoe", {
          technology,
          discount_rate: f.discount,
          energy_value_x: f.energy_x,
          energy_value_system: f.energy_sys,
          capacity_credit_system: f.cap_sys_credit,
          capacity_price_kw_yr: f.cap_price,
          flexibility_system: f.flex_sys,
          renewable_share: f.renewable_share,
        }),
      );
    } catch (e: any) {
      setErr(String(e.message || e));
    }
  }
  /* eslint-disable react-hooks/set-state-in-effect, react-hooks/exhaustive-deps -- fetch-on-trigger effect: run() is re-created each render and reads latest state via closure; synchronous err/busy reset before fetch is intentional (bounded trigger deps) */
  useEffect(() => {
    run();
  }, [f, technology]);
  /* eslint-enable react-hooks/set-state-in-effect, react-hooks/exhaustive-deps */
  const set = (k: string) => (v: number) => setF((s) => ({ ...s, [k]: v }));
  return (
    <ModuleShell
      title="VALCOE — Value-Adjusted LCOE"
      moduleCode="5.1"
      helpSlug="valcoe"
      purpose={`IEA VALCOE structure: LCOE adjusted for energy, capacity and flexibility value of ${tech.label} relative to the system average (capacity credit ${tech.capacity_credit}, flexibility index ${tech.flexibility}). The flexibility component is standards-based only when absolute flexibility values (USD/MWh) from a system study are supplied; otherwise it is labeled an indicative heuristic.`}
      standards={["IEA VALCOE (2020)", "OECD-NEA/EPRI 2025"]}
    >
      <ErrorNotice msg={err} />
      {r?.method === "indicative_heuristic" && (
        <div className="notice" role="note">
          <strong>Indicative heuristic:</strong>{" "}
          {r.warnings?.[0] || "Flexibility adjustment uses a peaking-plant proxy, not IEA system-dispatch flexibility values."}
        </div>
      )}
      <div className="grid kpis">
        <KpiCard label="LCOE (USD/MWh)" value={r ? fmt2(r.lcoe_usd_mwh) : "—"} />
        <KpiCard
          label="VALCOE (USD/MWh)"
          value={r ? fmt2(r.valcoe_usd_mwh) : "—"}
          tone={r && r.valcoe_usd_mwh < r.lcoe_usd_mwh ? "pos" : "neg"}
          sub={r ? (r.valcoe_usd_mwh < r.lcoe_usd_mwh ? "System value exceeds plant cost penalty" : "Value penalty vs system average") : ""}
        />
        <KpiCard label="Energy adjustment" value={r ? fmt2(r.energy_adjustment) : "—"} sub="USD/MWh" />
        <KpiCard label="Capacity adjustment" value={r ? fmt2(r.capacity_adjustment) : "—"} sub="USD/MWh" />
        <KpiCard label="Flexibility adjustment" value={r ? fmt2(r.flexibility_adjustment) : "—"} sub="USD/MWh" />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField
            label="Capture energy value of technology"
            unit="USD/MWh"
            value={f.energy_x}
            onChange={set("energy_x")}
            hint={`Generation-weighted price earned by ${tech.label}.`}
          />
          <NumField label="System average energy value" unit="USD/MWh" value={f.energy_sys} onChange={set("energy_sys")} />
          <NumField
            label="System capacity credit"
            unit="0–1"
            value={f.cap_sys_credit}
            onChange={set("cap_sys_credit")}
            min={0}
            max={1}
            hint={`Technology credit (${tech.capacity_credit}) comes from the registry.`}
          />
          <NumField label="Capacity price" unit="USD/kW-yr" value={f.cap_price} onChange={set("cap_price")} />
          <NumField label="System flexibility index" unit="0–1" value={f.flex_sys} onChange={set("flex_sys")} min={0} max={1} />
          <NumField
            label="Renewable share of system"
            unit="0–1"
            value={f.renewable_share}
            onChange={set("renewable_share")}
            min={0}
            max={1}
            hint="Flexibility value grows with VRE share."
          />
          <NumField label="Discount rate" unit="/yr" value={f.discount} onChange={set("discount")} />
        </div>
        <p className="formula" tabIndex={0} style={{ marginTop: 10 }}>
          VALCOE_x = LCOE_x + (E_sys − E_x) + (C_sys − C_x) + (F_sys − F_x)
        </p>
      </div>
      {r && (
        <ResultTable
          caption="VALCOE decomposition (USD/MWh)"
          head={["Component", "Value"]}
          rows={[
            ["LCOE", fmt2(r.lcoe_usd_mwh)],
            ["Energy adjustment", fmt2(r.energy_adjustment)],
            ["Capacity adjustment", fmt2(r.capacity_adjustment)],
            ["Flexibility adjustment", fmt2(r.flexibility_adjustment)],
            ["VALCOE", fmt2(r.valcoe_usd_mwh)],
            ["Capacity value of technology", fmt2(r.capacity_value_x_usd_mwh)],
            ["Flexibility value of technology", fmt2(r.flexibility_value_x_usd_mwh)],
          ]}
        />
      )}
    </ModuleShell>
  );
}
