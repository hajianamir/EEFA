"use client";
import { useEffect, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { FirmLcoeResult, LcosResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField, ResultTable } from "@/components/ui";

export default function FirmPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [firm, setFirm] = useState({ storage_capex_kw: 1169, overbuild: 1.2, complementarity: 0.1 });
  const [lcosIn, setLcosIn] = useState({ capex_kwh: 300, fom: 2, cycles: 300, dod: 0.9, rte: 0.88, charge_price: 40, life: 15 });
  const [fr, setFr] = useState<FirmLcoeResult | null>(null);
  const [lr, setLr] = useState<LcosResult | null>(null);
  const [err, setErr] = useState("");
  // Fetch-on-inputs-change (two sequential calls, as before): error cleared
  // during render when inputs change; state set only in async continuations;
  // stale responses dropped via `cancelled` (F10 restructure).
  const [prevFetchInputs, setPrevFetchInputs] = useState({ technology, firm, lcosIn });
  if (prevFetchInputs.technology !== technology || prevFetchInputs.firm !== firm || prevFetchInputs.lcosIn !== lcosIn) {
    setPrevFetchInputs({ technology, firm, lcosIn });
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const frRes = await postJSON<FirmLcoeResult>("/api/firm-lcoe", {
          technology,
          storage_capex_kw: firm.storage_capex_kw,
          overbuild_factor: firm.overbuild,
          complementarity_discount: firm.complementarity,
        });
        if (cancelled) return;
        setFr(frRes);
        const lrRes = await postJSON<LcosResult>("/api/lcos", {
          capex_kwh: lcosIn.capex_kwh,
          fom_kwh_yr: lcosIn.fom,
          cycles_per_year: lcosIn.cycles,
          depth_of_discharge: lcosIn.dod,
          round_trip_efficiency: lcosIn.rte,
          charging_price_mwh: lcosIn.charge_price,
          life: lcosIn.life,
        });
        if (!cancelled) setLr(lrRes);
      } catch (e: unknown) {
        if (!cancelled) setErr(errMsg(e));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [technology, firm, lcosIn]);
  const sf = (k: keyof typeof firm) => (v: number) => setFirm((s) => ({ ...s, [k]: v }));
  const sl = (k: keyof typeof lcosIn) => (v: number) => setLcosIn((s) => ({ ...s, [k]: v }));
  return (
    <ModuleShell
      title="Firm LCOE & LCOS (Storage)"
      moduleCode="5.1"
      helpSlug="firm-lcos"
      purpose={`Make ${tech.label} firm: add storage and overbuild cost, credit resource complementarity. LCOS prices the storage itself (USD per MWh discharged) — essential for ${technology === "battery_storage" ? "your selected technology" : "battery technologies"}.`}
      standards={["OECD-NEA/EPRI 2025 (storage medians)", "NREL ATB 2024"]}
    >
      <ErrorNotice msg={err} />
      {fr?.method === "indicative_heuristic" && (
        <div className="notice" role="note">
          <strong>Indicative heuristic:</strong> {fr.warnings?.[0] || "Adder model without firming optimisation or dispatch."}
        </div>
      )}
      {fr?.method === "simplified_firming_model" && (
        <div className="notice" role="note">
          <strong>Simplified firming model:</strong> annual-energy balance with storage sized by cycles/duration — not a chronological dispatch optimisation.
        </div>
      )}
      <div className="grid kpis">
        <KpiCard label="Base LCOE (USD/MWh)" value={fr ? fmt2(fr.base_lcoe_usd_mwh) : "—"} />
        <KpiCard
          label="Firm LCOE (USD/MWh)"
          value={fr ? fmt2(fr.firm_lcoe_usd_mwh) : "—"}
          tone="neg"
          sub={fr ? `storage adder ${fmt2(fr.storage_adder_usd_mwh)}` : ""}
        />
        <KpiCard
          label="LCOS (USD/MWh discharged)"
          value={lr ? fmt2(lr.lcos_usd_mwh) : "—"}
          tone="pos"
          sub={lr ? `charging ${fmt2(lr.charging_usd_mwh)}` : ""}
        />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>Firming {tech.label}</h3>
        <div className="grid inputs">
          <NumField
            label="Storage CAPEX"
            unit="USD/kW"
            value={firm.storage_capex_kw}
            onChange={sf("storage_capex_kw")}
            hint="Per kW of firmed capacity (4h battery median ≈ 1,169)."
          />
          <NumField label="Overbuild factor" unit="x" value={firm.overbuild} onChange={sf("overbuild")} min={1} hint="1.2 = 20% extra nameplate." />
          <NumField
            label="Complementarity benefit"
            unit="fraction"
            value={firm.complementarity}
            onChange={sf("complementarity")}
            min={0}
            max={0.9}
            hint="Wind+solar/geographic smoothing benefit."
          />
        </div>
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>LCOS — battery / storage</h3>
        <div className="grid inputs">
          <NumField label="CAPEX" unit="USD/kWh" value={lcosIn.capex_kwh} onChange={sl("capex_kwh")} />
          <NumField label="Fixed O&M" unit="USD/kWh-yr" value={lcosIn.fom} onChange={sl("fom")} />
          <NumField label="Cycles" unit="/yr" value={lcosIn.cycles} onChange={sl("cycles")} hint="~365 = daily cycling." />
          <NumField label="Depth of discharge" unit="0–1" value={lcosIn.dod} onChange={sl("dod")} min={0.1} max={1} />
          <NumField label="Round-trip efficiency" unit="0–1" value={lcosIn.rte} onChange={sl("rte")} min={0.5} max={1} />
          <NumField label="Charging price" unit="USD/MWh" value={lcosIn.charge_price} onChange={sl("charge_price")} />
          <NumField label="Life" unit="years" value={lcosIn.life} onChange={sl("life")} />
        </div>
        <p className="formula" tabIndex={0} style={{ marginTop: 10 }}>
          LCOS = [CRF·CAPEX_kWh + FOM] ÷ (cycles·DoD/1000) + P_charge/η_rt + VOM
        </p>
      </div>
      {lr && (
        <ResultTable
          caption="LCOS decomposition"
          head={["Component", "USD/MWh"]}
          rows={[
            ["Fixed (annualised)", fmt2(lr.fixed_usd_mwh)],
            ["Charging energy", fmt2(lr.charging_usd_mwh)],
            ["LCOS total", fmt2(lr.lcos_usd_mwh)],
            ["Discharged per kWh-yr (MWh)", String(lr.annual_discharged_mwh_per_kwh.toFixed(3))],
          ]}
        />
      )}
    </ModuleShell>
  );
}
