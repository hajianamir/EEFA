"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { ModuleShell, KpiCard, ErrorNotice, OkNotice } from "@/components/ui";
import { fmtMoney, fmt2 } from "@/lib/techMeta";
import { apiFetch } from "@/lib/api";

type Field = {
  key: string;
  label: string;
  unit: string;
  section: string;
  default: any;
  min?: number;
  max?: number;
  step?: number;
  hint?: string;
  source?: string;
};
type Schema = {
  carrier_id: string;
  display_name: string;
  icon: string;
  group: string;
  description: string;
  unit_canonical: string;
  unit_alternatives: { unit: string; label: string; factor_to_canonical: number }[];
  standards: string[];
  fields: Field[];
};
type CarrierMeta = { carrier_id: string; display_name: string; icon: string; group: string; description: string; unit_canonical: string; standards: string[] };
type Result = any;

const SECTION_ORDER = ["baseline", "project", "technical", "regulatory", "financial"];
const SECTION_LABEL: Record<string, string> = {
  baseline: "Baseline",
  project: "Project",
  technical: "Technical",
  regulatory: "Tariff & Regulatory",
  financial: "Financial",
};

async function fetchJSON(url: string, init?: RequestInit) {
  const r = await apiFetch(url, init);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) {
    const e: any = (j as any)?.error;
    throw new Error(
      e?.message
        ? `${e.message}${(e.field_errors || []).length ? ` (${(e.field_errors || []).map((f: any) => `${f.loc}: ${f.msg}`).join("; ")})` : ""}`
        : `Request failed (${r.status})`,
    );
  }
  return j;
}
const post = (url: string, body: any) => fetchJSON(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

const HELP_SLUG: Record<string, string> = {
  electricity: "carrier-electricity",
  gas_natural: "carrier-gas",
  air_compressed: "carrier-air",
  hydrogen: "carrier-hydrogen",
  heat: "carrier-heat",
  cooling: "carrier-cooling",
};
function helpSlugFor(id: string) {
  if (HELP_SLUG[id]) return HELP_SLUG[id];
  if (id.startsWith("water_")) return "carrier-water";
  if (id.startsWith("fuel_")) return "carrier-fuels";
  return "savings";
}

export default function SavingsPage() {
  const [metas, setMetas] = useState<CarrierMeta[]>([]);
  const [schemas, setSchemas] = useState<Record<string, Schema>>({});
  const [selected, setSelected] = useState<string[]>(["electricity", "water_seawater"]);
  const [values, setValues] = useState<Record<string, Record<string, any>>>({});
  const [preview, setPreview] = useState<Record<string, Result>>({});
  const [previewErr, setPreviewErr] = useState<Record<string, string>>({});
  const [agg, setAgg] = useState<any>(null);
  const [err, setErr] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState("");
  const [carbonPrice, setCarbonPrice] = useState(50);
  const [scenarioName, setScenarioName] = useState("Multi-carrier savings scenario");
  const [unitSel, setUnitSel] = useState<Record<string, string>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Load carrier registry (dynamic enumeration — Addendum A1/A6)
  useEffect(() => {
    fetchJSON("/api/v1/carriers")
      .then((d) => setMetas(d.carriers))
      .catch((e) => setErr(String(e.message || e)));
  }, []);

  const loadSchema = useCallback(
    async (id: string) => {
      if (schemas[id]) return schemas[id];
      const s = await fetchJSON(`/api/v1/carriers/${id}/schema`);
      setSchemas((prev) => ({ ...prev, [id]: s }));
      setValues((prev) => (prev[id] ? prev : { ...prev, [id]: Object.fromEntries(s.fields.map((f: Field) => [f.key, f.default ?? 0])) }));
      return s;
    },
    [schemas],
  );

  useEffect(() => {
    selected.forEach((id) => {
      loadSchema(id).catch(() => {});
    });
  }, [selected]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional trigger deps; effect reads latest state via closure

  const items = useMemo(() => selected.filter((id) => values[id]).map((id) => ({ carrier_id: id, values: values[id] })), [selected, values]);

  // Debounced live preview (A6)
  useEffect(() => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      if (!items.length) return;
      setBusy("Live preview…");
      const next: Record<string, Result> = {},
        errs: Record<string, string> = {};
      await Promise.all(
        items.map(async (it) => {
          try {
            next[it.carrier_id] = await post(`/api/v1/carriers/${it.carrier_id}/preview`, { values: it.values });
          } catch (e: any) {
            errs[it.carrier_id] = String(e.message || e);
          }
        }),
      );
      setPreview(next);
      setPreviewErr(errs);
      setBusy("");
    }, 600);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [items]);

  function toggle(id: string) {
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
    setAgg(null);
  }
  function setVal(id: string, key: string, v: any) {
    setValues((prev) => ({ ...prev, [id]: { ...(prev[id] || {}), [key]: v } }));
    setAgg(null);
  }

  async function runProfessional() {
    setErr("");
    setOk("");
    setBusy("Running professional calculation…");
    try {
      const res = await post("/api/v1/savings/aggregate", { items, carbon_price_usd_t: carbonPrice });
      setAgg(res);
      setOk(
        `Professional calculation complete for ${res.carriers.length} carrier(s). Year-1 saving ${fmtMoney(res.totals.year1_savings_usd)} USD; PV ${fmtMoney(res.totals.pv_savings_usd)} USD; ${fmt2(res.totals.co2e_avoided_t_per_year)} tCO2e/yr avoided.`,
      );
    } catch (e: any) {
      setErr(String(e.message || e));
    }
    setBusy("");
  }

  async function saveScenario() {
    setErr("");
    setOk("");
    setBusy("Saving scenario…");
    try {
      const res = await post("/api/v1/savings/save-as-scenario", { name: scenarioName, items, carbon_price_usd_t: carbonPrice });
      setOk(
        `Scenario saved (id ${res.scenario_id}). It now flows into Finance NPV/IRR/DSCR via finance_ready_carrier_savings and into the Carbon module via carbon_coupling.`,
      );
    } catch (e: any) {
      setErr(String(e.message || e));
    }
    setBusy("");
  }

  async function exportFile(fmt: string) {
    setErr("");
    setBusy(`Preparing ${fmt.toUpperCase()} export…`);
    try {
      const r = await apiFetch("/api/v1/savings/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items, carbon_price_usd_t: carbonPrice, format: fmt }),
      });
      if (!r.ok) throw new Error(`Export failed (${r.status})`);
      const blob = await r.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `eefa-carrier-savings.${fmt}`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e: any) {
      setErr(String(e.message || e));
    }
    setBusy("");
  }

  const groups = useMemo(() => {
    const g: Record<string, CarrierMeta[]> = {};
    metas.forEach((m) => {
      (g[m.group] = g[m.group] || []).push(m);
    });
    return g;
  }, [metas]);

  const tornado = useMemo(() => {
    const src = agg?.carriers || Object.values(preview);
    return (src as any[])
      .map((r: any) => ({ name: r.display_name, swing: Math.abs(r.pv_savings_usd) * 0.2, pv: r.pv_savings_usd }))
      .sort((a, b) => b.swing - a.swing);
  }, [agg, preview]);
  const tMax = Math.max(1, ...tornado.map((t) => t.swing));

  function renderField(id: string, sch: Schema, f: Field) {
    const val = (values[id] || {})[f.key] ?? f.default ?? 0;
    const isCons = f.key === "baseline_consumption_value" || f.key === "project_consumption_value";
    const dispUnit = unitSel[id] || sch.unit_canonical;
    const alt = sch.unit_alternatives.find((u) => u.unit === dispUnit);
    let shown = val,
      setShown = (v: number) => setVal(id, f.key, v);
    if (isCons && alt && alt.unit !== sch.unit_canonical) {
      shown = typeof val === "number" ? val / alt.factor_to_canonical : val;
      setShown = (v: number) => setVal(id, f.key, v * alt.factor_to_canonical);
    }
    const numErr =
      typeof val === "number" && ((f.min !== undefined && val < f.min) || (f.max !== undefined && val > f.max))
        ? `Outside allowed range [${f.min ?? "—"}, ${f.max ?? "—"}].`
        : "";
    const idAttr = `sv-${id}-${f.key}`;
    const input =
      f.unit === "text" ? (
        <input id={idAttr} type="text" value={String(val)} onChange={(e) => setVal(id, f.key, e.target.value)} />
      ) : f.unit === "select" ? (
        <select id={idAttr} value={String(val)} onChange={(e) => setVal(id, f.key, e.target.value)}>
          <option value="green">Green (electrolysis)</option>
          <option value="blue">Blue (SMR + CCS)</option>
          <option value="grey">Grey (SMR)</option>
        </select>
      ) : (
        <input
          id={idAttr}
          type="number"
          step={f.step ?? "any"}
          min={f.min}
          max={f.max}
          value={Number.isFinite(Number(shown)) ? shown : 0}
          aria-invalid={!!numErr}
          onChange={(e) => setShown(parseFloat(e.target.value))}
        />
      );
    return (
      <div key={f.key}>
        <label className="field" htmlFor={idAttr}>
          {f.label} ({isCons ? dispUnit : f.unit}){input}
        </label>
        {f.hint && <span className="hint">{f.hint}</span>}
        {f.source && <span className="hint"> Source: {f.source}.</span>}
        {numErr && (
          <span className="hint neg" role="alert">
            {numErr}
          </span>
        )}
        {id === "hydrogen" && f.key === "pathway" && <span className="hint"> Pathway presets efficiency/EF — adjust in Technical fields.</span>}
      </div>
    );
  }

  function renderCarrierPanel(id: string) {
    const sch = schemas[id];
    const meta = metas.find((m) => m.carrier_id === id);
    const r = preview[id];
    if (!sch) return <p className="hint">Loading schema…</p>;
    const bySection: Record<string, Field[]> = {};
    sch.fields.forEach((f) => {
      (bySection[f.section] = bySection[f.section] || []).push(f);
    });
    return (
      <div>
        <p className="lead">{sch.description}</p>
        <p className="badges" aria-label="Standards">
          {sch.standards.map((s) => (
            <span key={s} className="badge">
              {s}
            </span>
          ))}
        </p>
        {sch.unit_alternatives.length > 1 && (
          <label className="field inline">
            Display unit for consumption
            <select
              aria-label={`Consumption display unit for ${sch.display_name}`}
              value={unitSel[id] || sch.unit_canonical}
              onChange={(e) => setUnitSel((p) => ({ ...p, [id]: e.target.value }))}
            >
              {sch.unit_alternatives.map((u) => (
                <option key={u.unit} value={u.unit}>
                  {u.label}
                </option>
              ))}
            </select>
          </label>
        )}
        {SECTION_ORDER.filter((s) => bySection[s]?.length).map((sec) => (
          <fieldset key={sec} className="card" style={{ marginTop: 10 }}>
            <legend>
              <strong>{SECTION_LABEL[sec] || sec}</strong>
            </legend>
            <div className="grid inputs">{bySection[sec].map((f) => renderField(id, sch, f))}</div>
          </fieldset>
        ))}
        <Link href={`/help/${helpSlugFor(id)}`}>Help for {meta?.display_name || sch.display_name} — method, formulas, worked example →</Link>
        {previewErr[id] && <ErrorNotice msg={`${sch.display_name}: ${previewErr[id]}`} />}
        {r && (
          <div role="status" aria-live="polite" style={{ marginTop: 10 }}>
            <div className="grid kpis">
              <KpiCard label={`Net saved (${r.unit_canonical}/yr)`} value={fmt2(r.net_savings)} tone="pos" sub={`${sch.display_name}`} />
              <KpiCard
                label="Year-1 saving (USD)"
                value={fmtMoney(r.year1_savings_usd)}
                tone="pos"
                sub={r.tiered_tariff_used ? "tiered tariff" : "flat tariff"}
              />
              <KpiCard label="CO₂e avoided (t/yr)" value={fmt2(r.co2e_avoided_t)} tone="pos" sub={`EF ${fmt2(r.emission_factor_kg_per_unit)} kg/unit`} />
              <KpiCard
                label="Simple payback (yrs)"
                value={r.simple_payback_years != null ? fmt2(r.simple_payback_years) : "—"}
                sub={`NPV(measure) ${fmtMoney(r.npv_measure_usd)}`}
              />
            </div>
            {!!r.warnings?.length && (
              <div className="notice" role="note">
                ⚠{" "}
                {r.warnings.map((w: string, i: number) => (
                  <div key={i}>{w}</div>
                ))}
              </div>
            )}
            {!!Object.keys(r.extras || {}).length && (
              <details>
                <summary>
                  <strong>Carrier-specific detail</strong> (SEC/brine, pumping head, leakage, boil-off, COP…)
                </summary>
                <pre className="formula" tabIndex={0} style={{ whiteSpace: "pre-wrap" }}>
                  {JSON.stringify(r.extras, null, 1)}
                </pre>
              </details>
            )}
            <details>
              <summary>
                <strong>Calculation trace</strong> — formulas &amp; parameter citations
              </summary>
              <pre className="formula" tabIndex={0} style={{ whiteSpace: "pre-wrap" }}>
                {JSON.stringify({ formulas: r.trace?.formulas, citations: r.citations }, null, 1)}
              </pre>
            </details>
          </div>
        )}
      </div>
    );
  }

  const shownTotals = agg?.totals;
  return (
    <ModuleShell
      title="Multi-Carrier Energy & Resource Savings"
      moduleCode="5.2 + Addendum A"
      helpSlug="savings"
      purpose="Professional savings for every energy carrier — electricity, water (seawater, wastewater, well, river…), natural gas, compressed air, diesel/gasoline/kerosene/LPG/HFO/coal/petcoke/biofuels, hydrogen (grey/blue/green), heat and cooling. Select one or more carriers; inputs, units, defaults and notes change per carrier. Live preview recalculates as you type; 'Run Professional Calculation' publishes savings.completed to the Outbox and feeds Finance (NPV/IRR/DSCR), VALCOE and Carbon. Carriers are always reported separately — never conflated."
      standards={[
        "ISO 24510–24513 water services",
        "ISO 6976 / AGA-8 gas",
        "ISO 11011 compressed air",
        "IPCC 2006/EFDB fuels",
        "IEA hydrogen",
        "ISO 52000 / ASHRAE heating & cooling",
        "ISO 80000 units",
      ]}
    >
      <ErrorNotice msg={err} />
      <OkNotice msg={ok} />
      {busy && (
        <p role="status" aria-live="polite">
          ⏳ {busy}
        </p>
      )}

      <h2>1 · Select carriers</h2>
      <p className="hint">
        Water source type is mandatory: choose the specific source (seawater / wastewater / well / river / brackish / rain). Generic “water” is blocked by
        design.
      </p>
      {Object.entries(groups).map(([g, list]) => (
        <fieldset key={g} className="card" style={{ marginTop: 10 }}>
          <legend>
            <strong>{g}</strong>
          </legend>
          <div className="grid kpis">
            {list.map((m) => {
              const on = selected.includes(m.carrier_id);
              return (
                <label key={m.carrier_id} className="card" style={{ cursor: "pointer", outline: on ? "2px solid var(--brand)" : undefined }}>
                  <input type="checkbox" checked={on} onChange={() => toggle(m.carrier_id)} aria-label={`Include ${m.display_name}`} />
                  <span aria-hidden="true" style={{ fontSize: 20 }}>
                    {" "}
                    {m.icon}
                  </span>{" "}
                  <strong>{m.display_name}</strong>
                  <div className="hint">unit: {m.unit_canonical}</div>
                </label>
              );
            })}
          </div>
        </fieldset>
      ))}

      <h2>2 · Carrier inputs (schema-driven)</h2>
      {selected.length === 0 && <p className="notice">No carrier selected — tick at least one carrier card above.</p>}
      {selected.map((id) => (
        <section key={id} aria-label={metas.find((m) => m.carrier_id === id)?.display_name} className="card" style={{ marginTop: 12 }}>
          <h3 style={{ marginTop: 0 }}>
            {metas.find((m) => m.carrier_id === id)?.icon} {metas.find((m) => m.carrier_id === id)?.display_name || id}
          </h3>
          {renderCarrierPanel(id)}
        </section>
      ))}

      <h2>3 · Scenario comparison &amp; sensitivity</h2>
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
        <table>
          <caption>Baseline vs project by carrier — live preview (USD, canonical units)</caption>
          <thead>
            <tr>
              <th scope="col">Carrier</th>
              <th scope="col">Baseline/yr</th>
              <th scope="col">Project/yr</th>
              <th scope="col">Net saved/yr</th>
              <th scope="col">Year-1 USD</th>
              <th scope="col">PV USD</th>
              <th scope="col">tCO₂e/yr</th>
            </tr>
          </thead>
          <tbody>
            {selected.map((id) => {
              const r = preview[id];
              const sch = schemas[id];
              return (
                <tr key={id}>
                  <th scope="row">
                    {sch?.display_name || id} ({sch?.unit_canonical || ""})
                  </th>
                  <td className="num">{r ? fmt2(r.baseline_consumption) : "—"}</td>
                  <td className="num">{r ? fmt2(r.project_consumption) : "—"}</td>
                  <td className="num">{r ? fmt2(r.net_savings) : "—"}</td>
                  <td className="num">{r ? fmtMoney(r.year1_savings_usd) : "—"}</td>
                  <td className="num">{r ? fmtMoney(r.pv_savings_usd) : "—"}</td>
                  <td className="num">{r ? fmt2(r.co2e_avoided_t) : "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {tornado.length > 0 && (
        <div
          className="card"
          style={{ marginTop: 12 }}
          role="img"
          aria-label={`Tornado sensitivity: ${tornado.map((t) => `${t.name} swing ${fmtMoney(t.swing)}`).join(", ")}`}
        >
          <strong>Sensitivity tornado — PV swing for ±20% tariff (USD)</strong>
          {tornado.map((t) => (
            <div key={t.name} style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 6 }}>
              <span style={{ minWidth: 220 }}>
                {t.name} (PV {fmtMoney(t.pv)})
              </span>
              <span style={{ flex: 1, background: "var(--bg)", border: "1px solid var(--line)", borderRadius: 6, height: 16, position: "relative" }}>
                <span style={{ position: "absolute", left: "50%", top: 0, bottom: 0, width: 2, background: "var(--muted)" }} />
                <span
                  style={{
                    position: "absolute",
                    left: `${50 - (t.swing / tMax) * 50}%`,
                    width: `${(t.swing / tMax) * 100}%`,
                    top: 2,
                    bottom: 2,
                    background: "var(--brand)",
                    borderRadius: 4,
                  }}
                />
              </span>
              <span className="num">±{fmtMoney(t.swing)}</span>
            </div>
          ))}
        </div>
      )}

      <h2>4 · Calculate, save &amp; export</h2>
      <div className="card">
        <div className="flex">
          <label className="field inline">
            Carbon price (USD/tCO₂e)
            <input type="number" step="any" min={0} value={carbonPrice} onChange={(e) => setCarbonPrice(parseFloat(e.target.value))} />
          </label>
          <label className="field inline">
            Scenario name
            <input type="text" value={scenarioName} onChange={(e) => setScenarioName(e.target.value)} />
          </label>
        </div>
        <div className="btnrow">
          <button type="button" className="btn primary" onClick={runProfessional} disabled={!items.length || !!busy}>
            ▶ Run Professional Calculation
          </button>
          <button type="button" className="btn" onClick={saveScenario} disabled={!items.length || !!busy}>
            Save as Scenario
          </button>
          <button type="button" className="btn" onClick={() => exportFile("xlsx")} disabled={!items.length || !!busy}>
            Export XLSX
          </button>
          <button type="button" className="btn" onClick={() => exportFile("pdf")} disabled={!items.length || !!busy}>
            Export PDF
          </button>
        </div>
        {shownTotals && (
          <div className="grid kpis" style={{ marginTop: 12 }} role="status">
            <KpiCard
              label="Total year-1 saving (USD)"
              value={fmtMoney(shownTotals.year1_savings_usd)}
              tone="pos"
              sub="All selected carriers, shown separately above"
            />
            <KpiCard
              label="PV of savings (USD)"
              value={fmtMoney(shownTotals.pv_savings_usd)}
              tone="pos"
              sub={`CAPEX measures ${fmtMoney(shownTotals.capex_measure_usd)}`}
            />
            <KpiCard label="NPV of measures (USD)" value={fmtMoney(shownTotals.npv_measures_usd)} />
            <KpiCard
              label="CO₂e avoided (t/yr)"
              value={fmt2(shownTotals.co2e_avoided_t_per_year)}
              tone="pos"
              sub={`Carbon value ${fmtMoney(agg?.carbon_coupling?.carbon_revenue_usd_per_year)} USD/yr`}
            />
          </div>
        )}
        {!!agg?.warnings?.length && (
          <div className="notice" role="note">
            ⚠ Out-of-range warnings (recorded in the report assumptions appendix):{" "}
            {agg.warnings.map((w: string, i: number) => (
              <div key={i}>{w}</div>
            ))}
          </div>
        )}
        <p className="hint">
          Finance integration: the aggregate’s <code>finance_ready_carrier_savings</code> is consumed directly by Finance cash flow (NPV/IRR/DSCR/LLCR). Carbon
          coupling adds avoided tCO₂e to the Carbon module. VALCOE coupling: electricity-carrier savings reduce net demand; pumping/compressor kWh savings
          monetise through the electricity tariff.
        </p>
      </div>
    </ModuleShell>
  );
}
