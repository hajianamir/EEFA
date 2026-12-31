"use client";
import { useEffect, useState } from "react";
import { Chart } from "@/components/Chart";
import { errMsg, postJSON } from "@/lib/api";
import type { DispatchResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmtMoney, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField } from "@/components/ui";

export default function DispatchPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [capMw, setCapMw] = useState(100);
  const [demand, setDemand] = useState(80);
  const [storageMwh, setStorageMwh] = useState(200);
  const [storageMw, setStorageMw] = useState(50);
  const [rte, setRte] = useState(0.88);
  const [dsm, setDsm] = useState(0.1);
  const [r, setR] = useState<DispatchResult | null>(null);
  const [err, setErr] = useState("");
  // Fetch-on-inputs-change: error cleared during render when inputs change;
  // state set only in continuations; stale responses dropped (F10).
  const inputKey = [technology, capMw, demand, storageMwh, storageMw, rte, dsm].join("|");
  const [prevInputKey, setPrevInputKey] = useState(inputKey);
  if (prevInputKey !== inputKey) {
    setPrevInputKey(inputKey);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<DispatchResult>("/api/dispatch", {
      technology,
      capacity_mw: capMw,
      demand_mw: demand,
      storage_mwh: storageMwh,
      storage_power_mw: storageMw,
      round_trip_efficiency: rte,
      dsm_shiftable_pct: dsm,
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
  }, [technology, capMw, demand, storageMwh, storageMw, rte, dsm]);
  const sample = (r?.sample_48h || []).map((h) => ({
    hour: h.hour,
    Generation: +Number(h.generation_mw).toFixed(1),
    Demand: +Number(h.demand_mw).toFixed(1),
    Storage: +Number(h.storage_mwh).toFixed(0),
  }));
  return (
    <ModuleShell
      title="Hourly Dispatch, Curtailment & DSM"
      moduleCode="5.12"
      helpSlug="operations"
      purpose={`Simulated 8,760-hour dispatch of ${tech.label} (synthetic profile seeded per technology) against demand, with greedy storage charge/discharge, curtailment accounting and demand-side management shifting.`}
      standards={["Hourly power-system practice", "PyPSA/Sienna are registry extensions (see Help)"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Annual generation (MWh)" value={r ? fmtMoney(r.annual_generation_mwh) : "—"} />
        <KpiCard label="Avg capacity factor" value={r ? `${(r.average_capacity_factor * 100).toFixed(1)}%` : "—"} sub="Profile-implied" />
        <KpiCard
          label="Curtailment"
          value={r ? `${fmt2(r.curtailment_pct_generation)}%` : "—"}
          tone={r && r.curtailment_pct_generation > 10 ? "neg" : undefined}
          sub={r ? `${fmtMoney(r.curtailment_mwh)} MWh spilled` : ""}
        />
        <KpiCard label="Storage discharged" value={r ? `${fmtMoney(r.storage_discharged_mwh)} MWh` : "—"} tone="pos" />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField label="Installed capacity" unit="MW" value={capMw} onChange={setCapMw} />
          <NumField label="Mean demand" unit="MW" value={demand} onChange={setDemand} />
          <NumField label="Storage energy" unit="MWh" value={storageMwh} onChange={setStorageMwh} />
          <NumField label="Storage power" unit="MW" value={storageMw} onChange={setStorageMw} />
          <NumField label="Round-trip efficiency" unit="0–1" value={rte} onChange={setRte} min={0.5} max={1} step={0.01} />
          <NumField
            label="DSM shiftable share"
            unit="0–1"
            value={dsm}
            onChange={setDsm}
            min={0}
            max={1}
            step={0.05}
            hint="Flexible load moved out of the evening peak."
          />
        </div>
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>First 48 hours — generation vs demand vs storage level</h3>
        <Chart
          ariaLabel="Line chart of the first 48 simulated hours: generation, demand and storage level in MW/MWh. Annual totals are in the KPI cards."
          data={
            sample.length
              ? [
                  {
                    x: sample.map((s) => s.hour),
                    y: sample.map((s) => s.Generation),
                    type: "scatter",
                    mode: "lines",
                    name: "Generation",
                    line: { color: "#0b6e4f" },
                  },
                  {
                    x: sample.map((s) => s.hour),
                    y: sample.map((s) => s.Demand),
                    type: "scatter",
                    mode: "lines",
                    name: "Demand",
                    line: { color: "#b42318" },
                  },
                  {
                    x: sample.map((s) => s.hour),
                    y: sample.map((s) => s.Storage),
                    type: "scatter",
                    mode: "lines",
                    name: "Storage",
                    line: { color: "#3b82c4" },
                  },
                ]
              : []
          }
          layout={{ xaxis: { title: "Hour" }, yaxis: { title: "MW / MWh" }, legend: { orientation: "h" } }}
          height={280}
        />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>Charge / discharge totals</h3>
        <Chart
          ariaLabel="Bar chart of annual storage energy charged, discharged and curtailed, in MWh."
          data={[
            {
              x: ["Charged", "Discharged", "Curtailed"],
              y: r ? [Math.round(r.storage_charged_mwh), Math.round(r.storage_discharged_mwh), Math.round(r.curtailment_mwh)] : [0, 0, 0],
              type: "bar",
              name: "MWh",
              marker: { color: "#3b82c4" },
            },
          ]}
          layout={{ yaxis: { title: "MWh" } }}
          height={200}
        />
      </div>
    </ModuleShell>
  );
}
