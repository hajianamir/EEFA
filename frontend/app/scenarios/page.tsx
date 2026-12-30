"use client";
import { useMemo, useState } from "react";
import { postJSON, getJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney, fmtPct, fmtX } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, OkNotice } from "@/components/ui";

export default function ScenariosPage() {
  const { technology, carrier, role, projectId, projectName, setProject } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [compare, setCompare] = useState<any[]>([]); const [err, setErr] = useState(""); const [msg, setMsg] = useState("");
  const [scenarioName, setScenarioName] = useState("Low-price case (−30% power price)");
  const [variant, setVariant] = useState("price");
  const baseInputs: any = { technology, capacity_kw: d.capacity_kw, electricity_price_usd_mwh: 80, capex_usd_kw: d.capex_usd_kw, capacity_factor: d.capacity_factor, discount_rate: 0.07, debt_fraction: 0.6, debt_rate: 0.05, debt_tenor_years: 15, tax_rate: 0.25 };

  async function save() {
    setErr(""); setMsg("");
    try {
      const r = await fetch("/api/projects", { method: "POST", headers: { "Content-Type": "application/json", "x-user-role": role, "x-actor": role }, body: JSON.stringify({ name: projectName, inputs: baseInputs }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.detail || "Save failed");
      setProject(j.id, projectName); setMsg(`Project saved: ${projectName} (ID ${j.id.slice(0, 8)}…). Base-case scenario created.`);
      setCompare([{ scenario: "Base case", indicators: j.indicators }]);
    } catch (e: any) { setErr(String(e.message || e)); }
  }
  async function addScenario() {
    setErr(""); setMsg("");
    if (!projectId) { setErr("Save the project first."); return; }
    const inp = { ...baseInputs };
    if (variant === "price") inp.electricity_price_usd_mwh *= 0.7;
    if (variant === "capex") inp.capex_usd_kw *= 1.2;
    if (variant === "carbon") { inp.carbon_price_usd_t = 50; inp.carbon_credits_t_per_year = Math.round(inp.capacity_kw * inp.capacity_factor * 8.76 * 0.23); }
    try {
      const r = await fetch(`/api/projects/${projectId}/scenarios`, { method: "POST", headers: { "Content-Type": "application/json", "x-user-role": role }, body: JSON.stringify({ name: scenarioName, inputs: inp }) });
      if (!r.ok) throw new Error("Scenario creation failed");
      const comp = await getJSON(`/api/projects/${projectId}/compare`);
      setCompare(comp.scenarios); setMsg(`Scenario "${scenarioName}" added — comparison refreshed below.`);
    } catch (e: any) { setErr(String(e.message || e)); }
  }
  async function approve() {
    setErr(""); setMsg("");
    if (!projectId) { setErr("Save a project first."); return; }
    try {
      const r = await fetch(`/api/projects/${projectId}/approve`, { method: "POST", headers: { "x-user-role": role, "x-actor": role } });
      const j = await r.json();
      if (!r.ok) throw new Error(`Approval denied for role "${role}" — switch the role selector (top bar) to Manager.`);
      setMsg(`Project approved by ${j.approved_by}. Status recorded in audit trail.`);
    } catch (e: any) { setErr(String(e.message || e)); }
  }
  return (
    <ModuleShell title="Scenario Manager, Batch & Approval Workflow" moduleCode="5.18 / 5.19" helpSlug="scenarios"
      purpose={`Create named scenarios from a shared base case for ${tech.label}, compare NPV/IRR/DSCR/CAPEX side-by-side, and run the analyst→reviewer→manager approval workflow. Current role: ${role} (top bar).`}
      standards={["EN 17463 scenarios (best / most-likely / worst)", "ISO/TS 14076 baselines of comparison"]}>
      <ErrorNotice msg={err} /><OkNotice msg={msg} />
      <KpiCard label="Saved project" value={projectId ? projectName : "none saved yet"} sub={projectId ? `ID ${projectId.slice(0, 8)}…` : "Click Save project"} />
      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <label className="field">Scenario preset
            <select value={variant} onChange={e => setVariant(e.target.value)}>
              <option value="price">Power price −30%</option><option value="capex">CAPEX +20%</option><option value="carbon">Add carbon revenue @ 50 USD/t</option></select></label>
          <label className="field">Scenario name<input value={scenarioName} onChange={e => setScenarioName(e.target.value)} /></label>
        </div>
        <div className="btnrow">
          <button onClick={save}>Save project (+ base scenario)</button>
          <button className="secondary" onClick={addScenario}>Add scenario</button>
          <button className="secondary" onClick={approve}>Approve project (Manager only)</button>
        </div>
        <p className="hint">Batch processing: save several projects (one per site/technology), then compare each project's scenarios here; reports aggregate per project. Scheduled Prefect workflows are a registry extension — the same REST endpoints are callable from any scheduler/CLI.</p>
      </div>
      {compare.length > 0 && <div className="tablewrap"><table><caption>Side-by-side scenario comparison — {projectName}</caption>
        <thead><tr><th scope="col">Scenario</th><th scope="col">NPV (USD)</th><th scope="col">IRR</th><th scope="col">Min DSCR</th><th scope="col">CAPEX (USD)</th><th scope="col">Equity IRR</th></tr></thead>
        <tbody>{compare.map((s: any, i: number) => (
          <tr key={i}><th scope="row">{s.scenario}</th><td className="num">{fmtMoney(s.indicators?.npv_usd)}</td><td className="num">{fmtPct(s.indicators?.irr)}</td>
          <td className="num">{fmtX(s.indicators?.min_dscr)}</td><td className="num">{fmtMoney(s.indicators?.capex_total_usd)}</td><td className="num">{fmtPct(s.indicators?.equity_irr)}</td></tr>))}
        </tbody></table></div>}
    </ModuleShell>
  );
}
