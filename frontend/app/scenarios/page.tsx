"use client";
import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { flexRender, getCoreRowModel, useReactTable, type ColumnDef } from "@tanstack/react-table";
import { apiFetch, errMsg, getJSON } from "@/lib/api";
import type { CashflowIndicators, ScenarioInputs } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney, fmtPct, fmtX } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, OkNotice } from "@/components/ui";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

type ProjectRow = { id: string; name: string; status: string; approved_by: string | null; indicators: CashflowIndicators };
type CompareRow = { scenario: string; indicators: CashflowIndicators };

const projectColumns: ColumnDef<ProjectRow>[] = [
  { accessorKey: "name", header: "Project" },
  { accessorKey: "status", header: "Status" },
  { accessorKey: "approved_by", header: "Approved by", cell: ({ getValue }) => (getValue() as string) || "—" },
  { id: "npv", header: "NPV (USD)", cell: ({ row }) => <span className="num">{fmtMoney(row.original.indicators?.npv_usd)}</span> },
  { id: "irr", header: "Project IRR", cell: ({ row }) => <span className="num">{fmtPct(row.original.indicators?.irr)}</span> },
];

const compareColumns: ColumnDef<CompareRow>[] = [
  { accessorKey: "scenario", header: "Scenario" },
  { id: "npv", header: "NPV (USD)", cell: ({ row }) => <span className="num">{fmtMoney(row.original.indicators?.npv_usd)}</span> },
  { id: "irr", header: "IRR", cell: ({ row }) => <span className="num">{fmtPct(row.original.indicators?.irr)}</span> },
  { id: "dscr", header: "Min DSCR", cell: ({ row }) => <span className="num">{fmtX(row.original.indicators?.min_dscr)}</span> },
  { id: "capex", header: "CAPEX (USD)", cell: ({ row }) => <span className="num">{fmtMoney(row.original.indicators?.capex_total_usd)}</span> },
  { id: "eqirr", header: "Equity IRR", cell: ({ row }) => <span className="num">{fmtPct(row.original.indicators?.equity_irr)}</span> },
];

function DataTable<T>({ caption, columns, data }: { caption: string; columns: ColumnDef<T>[]; data: T[] }) {
  // eslint-disable-next-line react-hooks/incompatible-library -- TanStack useReactTable instance is not memoizable; React Compiler is not enabled
  const table = useReactTable({ data, columns, getCoreRowModel: getCoreRowModel() });
  return (
    <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
      <table>
        <caption>{caption}</caption>
        <thead>
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id}>
              {hg.headers.map((h) => (
                <th key={h.id} scope="col">
                  {flexRender(h.column.columnDef.header, h.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id}>
              {row.getVisibleCells().map((c, i) =>
                i === 0 ? (
                  <th key={c.id} scope="row">
                    {flexRender(c.column.columnDef.cell, c.getContext())}
                  </th>
                ) : (
                  <td key={c.id}>{flexRender(c.column.columnDef.cell, c.getContext())}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ScenariosPage() {
  const { technology, carrier, user, projectId, projectName, setProject } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const role = user?.role || "analyst";
  const [compare, setCompare] = useState<CompareRow[]>([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [scenarioName, setScenarioName] = useState("Low-price case (−30% power price)");
  const [variant, setVariant] = useState("price");
  const baseInputs: ScenarioInputs = {
    technology,
    capacity_kw: d.capacity_kw,
    electricity_price_usd_mwh: 80,
    capex_usd_kw: d.capex_usd_kw,
    capacity_factor: d.capacity_factor,
    discount_rate: 0.07,
    debt_fraction: 0.6,
    debt_rate: 0.05,
    debt_tenor_years: 15,
    tax_rate: 0.25,
  };

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await getJSON<{ projects: ProjectRow[] }>("/api/v1/projects")).projects,
  });

  async function save() {
    setErr("");
    setMsg("");
    try {
      const r = await apiFetch("/api/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: projectName, inputs: baseInputs }),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j?.error?.message || j.detail || "Save failed");
      setProject(j.id, projectName);
      setCompare([{ scenario: "Base case", indicators: j.indicators }]);
      setMsg(`Project saved: ${projectName} (ID ${j.id.slice(0, 8)}…). Base-case scenario created.`);
      projectsQuery.refetch();
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }

  async function openProject(id: string, name: string) {
    setErr("");
    setMsg("");
    try {
      const comp = await getJSON<{ scenarios: CompareRow[] }>(`/api/projects/${id}/compare`);
      setProject(id, name);
      setCompare(comp.scenarios || []);
      setMsg(`Opened project "${name}" — comparison loaded below.`);
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }

  async function addScenario() {
    setErr("");
    setMsg("");
    if (!projectId) {
      setErr("Save the project first.");
      return;
    }
    const inp = { ...baseInputs };
    if (variant === "price") inp.electricity_price_usd_mwh *= 0.7;
    if (variant === "capex") inp.capex_usd_kw *= 1.2;
    if (variant === "carbon") {
      inp.carbon_price_usd_t = 50;
      inp.carbon_credits_t_per_year = Math.round(inp.capacity_kw * inp.capacity_factor * 8.76 * 0.23);
    }
    try {
      const r = await apiFetch(`/api/projects/${projectId}/scenarios`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: scenarioName, inputs: inp }),
      });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        throw new Error(j?.error?.message || "Scenario creation failed");
      }
      const comp = await getJSON<{ scenarios: CompareRow[] }>(`/api/projects/${projectId}/compare`);
      setCompare(comp.scenarios);
      setMsg(`Scenario "${scenarioName}" added — comparison refreshed below.`);
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }

  async function approve() {
    setErr("");
    setMsg("");
    if (!projectId) {
      setErr("Save a project first.");
      return;
    }
    try {
      const r = await apiFetch(`/api/projects/${projectId}/approve`, { method: "POST" });
      const j = await r.json().catch(() => ({}));
      if (!r.ok)
        throw new Error(
          r.status === 403
            ? `Approval requires the manager role. You are signed in as ${user?.username || "?"} (${role}). Sign in with a manager account (from the login page) to approve.`
            : j?.error?.message || "Approval failed",
        );
      setMsg(`Project approved by ${j.approved_by}. Status recorded in audit trail.`);
      projectsQuery.refetch();
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }

  return (
    <ModuleShell
      title="Scenario Manager, Batch & Approval Workflow"
      moduleCode="5.18 / 5.19"
      helpSlug="scenarios"
      purpose={`Create named scenarios from a shared base case for ${tech.label}, compare NPV/IRR/DSCR/CAPEX side-by-side, and run the analyst→reviewer→manager approval workflow. Signed in as ${user?.username || "…"} (${role}) — your role comes from your login token.`}
      standards={["EN 17463 scenarios (best / most-likely / worst)", "ISO/TS 14076 baselines of comparison"]}
    >
      <ErrorNotice msg={err} />
      <OkNotice msg={msg} />
      <KpiCard
        label="Saved project"
        value={projectId ? projectName : "none saved yet"}
        sub={projectId ? `ID ${projectId.slice(0, 8)}…` : "Click Save project"}
      />
      <div className="card mt-3">
        <div className="grid inputs">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="scenario-preset">Scenario preset</Label>
            <select id="scenario-preset" value={variant} onChange={(e) => setVariant(e.target.value)}>
              <option value="price">Power price −30%</option>
              <option value="capex">CAPEX +20%</option>
              <option value="carbon">Add carbon revenue @ 50 USD/t</option>
            </select>
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="scenario-name">Scenario name</Label>
            <Input id="scenario-name" value={scenarioName} onChange={(e) => setScenarioName(e.target.value)} />
          </div>
        </div>
        <div className="btnrow">
          <Button onClick={save}>Save project (+ base scenario)</Button>
          <Button variant="outline" onClick={addScenario}>
            Add scenario
          </Button>
          <Button variant="outline" onClick={approve}>
            Approve project (Manager only)
          </Button>
        </div>
        <p className="hint mt-2">
          Batch processing: save several projects (one per site/technology), open any row below to compare its scenarios; reports aggregate per project.
          Scheduled Prefect workflows are a registry extension — the same REST endpoints are callable from any scheduler/CLI.
        </p>
      </div>

      <h2>Saved projects</h2>
      {projectsQuery.isPending && <p role="status">Loading projects…</p>}
      {projectsQuery.isError && (
        <p className="notice error" role="alert">
          Could not load projects: {(projectsQuery.error as Error).message}
        </p>
      )}
      {projectsQuery.data && projectsQuery.data.length === 0 && <p className="hint">No projects saved yet — save the base project above.</p>}
      {projectsQuery.data && projectsQuery.data.length > 0 && (
        <>
          <DataTable caption="Saved projects (select a row action to open its scenario comparison)" columns={projectColumns} data={projectsQuery.data} />
          <div className="btnrow" aria-label="Open project">
            {projectsQuery.data.slice(0, 12).map((p) => (
              <Button key={p.id} variant={p.id === projectId ? "default" : "outline"} size="sm" onClick={() => openProject(p.id, p.name)}>
                Open: {p.name}
              </Button>
            ))}
          </div>
        </>
      )}

      {compare.length > 0 && (
        <>
          <h2>Scenario comparison</h2>
          <DataTable caption={`Side-by-side scenario comparison — ${projectName}`} columns={compareColumns} data={compare} />
        </>
      )}
    </ModuleShell>
  );
}
