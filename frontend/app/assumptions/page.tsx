"use client";
import { useEffect, useState } from "react";
import { errMsg, getJSON } from "@/lib/api";
import type { AssumptionsResult, ModulesResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { ErrorNotice, ModuleShell } from "@/components/ui";

export default function AssumptionsPage() {
  const { technology } = useStore();
  const [assump, setAssump] = useState<AssumptionsResult | null>(null);
  const [mods, setMods] = useState<ModulesResult | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([getJSON<AssumptionsResult>("/api/assumptions"), getJSON<ModulesResult>("/api/modules")])
      .then(([a, m]) => {
        setAssump(a);
        setMods(m);
      })
      .catch((e: unknown) => setErr(errMsg(e)));
  }, []);
  return (
    <ModuleShell
      title="Assumption Library & Module Registry"
      moduleCode="5.17 / 10"
      helpSlug="assumptions"
      purpose="Centralised, versioned cost references and emission factors (IRENA 2024, OECD-NEA/EPRI 2025, NREL ATB 2024) with citation metadata, plus the backend module registry proving the platform's modular structure."
      standards={["ISO/TS 14076 documentation", "OECD-NEA/EPRI 2025", "IRENA RPGC 2024"]}
    >
      <ErrorNotice msg={err} />
      {assump && (
        <p className="notice" role="status">
          Assumption version: <strong>{assump.version}</strong>
        </p>
      )}
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
        <table>
          <caption>Technology default parameters (live from /api/assumptions)</caption>
          <thead>
            <tr>
              <th scope="col">Technology</th>
              <th scope="col">CAPEX (USD/kW)</th>
              <th scope="col">Capacity factor</th>
              <th scope="col">Life (yrs)</th>
              <th scope="col">Emission factor (tCO₂/MWh)</th>
              <th scope="col">Source</th>
            </tr>
          </thead>
          <tbody>
            {assump &&
              Object.entries(assump.technologies).map(([k, v]) => (
                <tr key={k} style={k === technology ? { background: "var(--bg)", fontWeight: 600 } : undefined}>
                  <th scope="row">
                    {v.name}
                    {k === technology ? " ← selected" : ""}
                  </th>
                  <td className="num">{v.capex_kw}</td>
                  <td className="num">{v.cf}</td>
                  <td className="num">{v.life}</td>
                  <td className="num">{assump.emission_factors_t_mwh[k]}</td>
                  <td style={{ textAlign: "left" }}>{v.source}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      <h2>Backend module registry (13 packages)</h2>
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
        <table>
          <caption>app.modules.* packages and their public APIs</caption>
          <thead>
            <tr>
              <th scope="col">Module (§)</th>
              <th scope="col">Package</th>
              <th scope="col">Public API</th>
            </tr>
          </thead>
          <tbody>
            {mods?.modules.map((m) => (
              <tr key={m.package}>
                <th scope="row">
                  {m.title} ({m.section})
                </th>
                <td className="num">{m.package}</td>
                <td style={{ textAlign: "left" }}>{m.api.join(", ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">
        Add a technology: one registry row in `backend/app/modules/assumptions.py` (+ frontend `techMeta.ts`). Add a module: new file in `app/modules/`,
        register it, add tests + Help — see CONTRIBUTING.md.
      </p>
    </ModuleShell>
  );
}
