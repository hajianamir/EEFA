"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ModuleShell, KpiCard, ErrorNotice, OkNotice } from "@/components/ui";
import { useStore } from "@/lib/store";
import { fmtMoney, fmt2 } from "@/lib/techMeta";
import { apiFetch, errMsg, getRaw, postRaw } from "@/lib/api";
import type { LevelizedChainResult, LevelizedResult, LevelizedSaveResult } from "@/lib/types";

type Field = {
  key: string;
  label: string;
  unit: string;
  section: string;
  default: string | number;
  min?: number;
  max?: number;
  step?: number;
  hint?: string;
  source?: string;
  options?: string[];
  alt_units?: { unit: string; label: string; factor_to_canonical: number }[];
};
type Schema = {
  metric_id: string;
  display_name: string;
  icon: string;
  output_unit: string;
  boundary: string;
  description: string;
  standards: string[];
  selector_key: string;
  fields: Field[];
  presets: Record<string, Record<string, string | number>>;
  formulas: string[];
};
type MetricMeta = {
  metric_id: string;
  display_name: string;
  icon: string;
  output_unit: string;
  description: string;
  standards: string[];
  selector_key: string;
};

const SECTION_ORDER = ["baseline", "project", "technical", "regulatory", "financial"];
const SECTION_LABEL: Record<string, string> = {
  baseline: "Basis & Capacity",
  project: "Project / Plant",
  technical: "Technical",
  regulatory: "Prices & Regulatory",
  financial: "Financial",
};

const selectorLabel = (k: string) =>
  ({ technology: "Heat technology", pathway: "Pathway", source_type: "Water source type", output_type: "Output form" })[k] || k;

export default function LevelizedPage() {
  const { technology } = useStore();
  const [metas, setMetas] = useState<MetricMeta[]>([]);
  const [active, setActive] = useState("lcoh_heat");
  const [schemas, setSchemas] = useState<Record<string, Schema>>({});
  const [values, setValues] = useState<Record<string, Record<string, string | number>>>({});
  const [preview, setPreview] = useState<Record<string, LevelizedResult>>({});
  const [compare, setCompare] = useState<string[]>(["lcoh_heat", "lcoh_h2"]);
  const [err, setErr] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState("");
  const [scenarioName, setScenarioName] = useState("Levelized-cost scenario");
  const [productPrice, setProductPrice] = useState("");
  const [upstreamId, setUpstreamId] = useState("");
  const [unitSel, setUnitSel] = useState<Record<string, string>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    getRaw<{ metrics: MetricMeta[] }>("/api/v1/levelized")
      .then((d) => setMetas(d.metrics))
      .catch((e: unknown) => setErr(errMsg(e)));
  }, []);

  const fetchSchema = useCallback(async (id: string): Promise<Schema> => getRaw<Schema>(`/api/v1/levelized/${id}/schema`), []);
  const applySchema = useCallback((id: string, s: Schema) => {
    setSchemas((prev) => ({ ...prev, [id]: s }));
    setValues((prev) => {
      if (prev[id]) return prev;
      const init: Record<string, string | number> = Object.fromEntries(s.fields.map((f) => [f.key, f.default ?? 0]));
      const sel = init[s.selector_key];
      if (typeof sel === "string" && s.presets?.[sel]) Object.assign(init, s.presets[sel]);
      return { ...prev, [id]: init };
    });
  }, []);
  const loadSchema = useCallback(
    async (id: string) => {
      if (schemas[id]) return schemas[id];
      const s = await fetchSchema(id);
      applySchema(id, s);
      return s;
    },
    [schemas, fetchSchema, applySchema],
  );

  // Fetch-on-metric-change: state set only in promise continuations; stale
  // responses dropped via `cancelled` (F10 restructure).
  useEffect(() => {
    if (schemas[active]) return;
    let cancelled = false;
    fetchSchema(active)
      .then((s) => {
        if (!cancelled) applySchema(active, s);
      })
      .catch(() => {
        /* schema load errors surface via preview/run actions */
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- trigger is the active metric only; cached-schema check reads latest state at fetch time
  }, [active]);
  useEffect(() => {
    compare.forEach((id) => {
      loadSchema(id).catch(() => {});
    });
  }, [compare]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional trigger deps; effect reads latest state via closure

  const doPreview = useCallback(
    async (id: string) => {
      const vals = values[id];
      const sch = schemas[id];
      if (!vals || !sch) return;
      try {
        const r = await postRaw<LevelizedResult>(`/api/v1/levelized/${id}/preview`, { values: vals });
        setPreview((p) => ({ ...p, [id]: r }));
      } catch {
        /* error shown for active metric via runProfessional; preview errors silently ignored for compare */
      }
    },
    [values, schemas],
  );

  // Debounced live preview for the active metric
  useEffect(() => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      setBusy("Live preview…");
      doPreview(active).finally(() => setBusy(""));
    }, 600);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [active, values[active]]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional trigger deps; debounced preview reads latest state via closure

  // Refresh compare previews when toggled on
  useEffect(() => {
    compare.forEach((id) => {
      if (schemas[id] && values[id]) doPreview(id);
    });
  }, [compare]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional trigger deps; effect reads latest state via closure

  function setVal(id: string, key: string, v: string | number) {
    setValues((prev) => ({ ...prev, [id]: { ...(prev[id] || {}), [key]: v } }));
  }
  function onSelector(id: string, sel: string) {
    const sch = schemas[id];
    setValues((prev) => {
      const next = { ...(prev[id] || {}), [sch.selector_key]: sel };
      if (sch.presets?.[sel]) Object.assign(next, sch.presets[sel]);
      return { ...prev, [id]: next };
    });
  }

  async function runProfessional() {
    setErr("");
    setOk("");
    setBusy("Running professional calculation…");
    try {
      const r = await postRaw<LevelizedResult>(`/api/v1/levelized/${active}/calculate`, { values: values[active] });
      setPreview((p) => ({ ...p, [active]: r }));
      setOk(`${r.display_name}: ${fmt2(r.value)} ${r.unit} — levelized.completed published to the Outbox (feeds Finance/Carbon/Reports).`);
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
    setBusy("");
  }

  async function saveScenario() {
    setErr("");
    setOk("");
    setBusy("Saving scenario…");
    try {
      const body: {
        name: string;
        metric_id: string;
        values: Record<string, string | number> | undefined;
        base_inputs: { technology: string; capacity_kw: number };
        product_price_usd_per_unit?: number;
      } = {
        name: scenarioName,
        metric_id: active,
        values: values[active],
        base_inputs: { technology, capacity_kw: 1000 },
      };
      if (productPrice !== "") body.product_price_usd_per_unit = parseFloat(productPrice);
      const r = await postRaw<LevelizedSaveResult>("/api/v1/levelized/save-as-scenario", body);
      setOk(`Scenario saved (id ${r.scenario_id}) for ${r.result.display_name}: ${fmt2(r.result.value)} ${r.result.unit}. ${r.finance_integration}`);
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
    setBusy("");
  }

  async function chainUpstream() {
    setErr("");
    setOk("");
    setBusy("Chaining LCOEx from upstream scenario…");
    try {
      const r = await postRaw<LevelizedChainResult>("/api/v1/levelized/lcoex/from-upstream", { scenario_id: upstreamId, values: values["lcoex"] || {} });
      setPreview((p) => ({ ...p, lcoex: r }));
      setOk(`LCOEx chained: ${fmt2(r.value)} USD/kWh_ex (${r.chained_from}).`);
      if (active !== "lcoex") setActive("lcoex");
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
    setBusy("");
  }

  async function exportFile(fmt: string) {
    setErr("");
    setBusy(`Preparing ${fmt.toUpperCase()} export…`);
    try {
      const r = await apiFetch("/api/v1/levelized/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ metric_id: active, values: values[active], format: fmt }),
      });
      if (!r.ok) throw new Error(`Export failed (${r.status})`);
      const blob = await r.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `eefa-${active}.${fmt}`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
    setBusy("");
  }

  function renderField(metricId: string, sch: Schema, f: Field) {
    const vals = values[metricId] || {};
    const val = vals[f.key] ?? f.default ?? 0;
    const idAttr = `lv-${metricId}-${f.key}`;
    const unitKey = `${metricId}:${f.key}`;
    const dispUnit = unitSel[unitKey] || f.unit;
    const alt = f.alt_units?.find((u) => u.unit === dispUnit);
    let shown = val,
      setShown = (x: number) => setVal(metricId, f.key, x);
    if (alt) {
      shown = typeof val === "number" ? val / alt.factor_to_canonical : val;
      setShown = (x: number) => setVal(metricId, f.key, x * alt.factor_to_canonical);
    }
    const numErr =
      typeof val === "number" && ((f.min !== undefined && val < f.min) || (f.max !== undefined && val > f.max))
        ? `Outside allowed range [${f.min ?? "—"}, ${f.max ?? "—"}].`
        : "";
    let input: React.ReactNode;
    if (f.unit === "select" && f.options) {
      input = (
        <select
          id={idAttr}
          value={String(val)}
          onChange={(e) => {
            if (f.key === sch.selector_key) onSelector(metricId, e.target.value);
            else setVal(metricId, f.key, e.target.value);
          }}
        >
          {f.options.map((o) => (
            <option key={o} value={o}>
              {o.replaceAll("_", " ")}
            </option>
          ))}
        </select>
      );
    } else if (f.unit === "text") {
      input = <input id={idAttr} type="text" value={String(val)} onChange={(e) => setVal(metricId, f.key, e.target.value)} />;
    } else {
      input = (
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
    }
    return (
      <div key={f.key}>
        <label className="field" htmlFor={idAttr}>
          {f.label} ({dispUnit})
          {f.alt_units?.length ? (
            <select aria-label={`Unit for ${f.label}`} value={dispUnit} onChange={(e) => setUnitSel((p) => ({ ...p, [unitKey]: e.target.value }))}>
              <option value={f.unit}>{f.unit} (canonical)</option>
              {f.alt_units.map((u) => (
                <option key={u.unit} value={u.unit}>
                  {u.label}
                </option>
              ))}
            </select>
          ) : null}
          {input}
        </label>
        {f.hint && <span className="hint">{f.hint}</span>}
        {f.source && <span className="hint"> Source: {f.source}.</span>}
        {numErr && (
          <span className="hint neg" role="alert">
            {numErr}
          </span>
        )}
      </div>
    );
  }

  const sch = schemas[active];
  const meta = metas.find((m) => m.metric_id === active);
  const r = preview[active];
  const bySection: Record<string, Field[]> = {};
  sch?.fields.forEach((f) => {
    (bySection[f.section] = bySection[f.section] || []).push(f);
  });
  const compareRows = compare.map((id) => ({ id, meta: metas.find((m) => m.metric_id === id), res: preview[id] })).filter((x) => x.meta);
  const exMax = Math.max(0.0001, ...compareRows.map((x) => x.res?.lcoex_usd_per_kwh_ex ?? 0));

  return (
    <ModuleShell
      title="Levelized Costs"
      moduleCode="Addendum B"
      helpSlug="levelized-guide"
      purpose="Product-specific levelized cost metrics — LCOH (heat), LCOH (hydrogen), LCOF (fuels), LCOW (water), LCOA (ammonia) and LCOEx (exergy) — each with its own technology/pathway selector, units, defaults (cited) and formulas. LCOEx is the unifying layer: it chains any upstream metric and makes all outputs thermodynamically comparable. Results feed Finance, Carbon and Reports via levelized.completed events."
      standards={[
        "IEA SHC Task 54 / Task 71",
        "IEA Global Hydrogen Review",
        "NREL WaterTAP3 LCOW",
        "IRENA/AEA Renewable Ammonia",
        "Kocher et al. EES 2026 (LCOEx)",
        "Szargut et al. 1988",
        "ISO/TS 14076 · EN 17463",
      ]}
    >
      <ErrorNotice msg={err} />
      <OkNotice msg={ok} />
      {busy && (
        <p role="status" aria-live="polite">
          ⏳ {busy}
        </p>
      )}

      <h2>1 · Metric selector</h2>
      <div className="grid kpis" role="radiogroup" aria-label="Levelized metric">
        {metas.map((m) => {
          const on = active === m.metric_id;
          return (
            <button
              key={m.metric_id}
              type="button"
              role="radio"
              aria-checked={on}
              className="card"
              onClick={() => setActive(m.metric_id)}
              style={{
                textAlign: "left",
                cursor: "pointer",
                outline: on ? "2px solid var(--brand)" : undefined,
                background: "var(--surface)",
                color: "var(--ink)",
                border: "1px solid var(--line)",
              }}
            >
              <span aria-hidden="true" style={{ fontSize: 20 }}>
                {m.icon}
              </span>{" "}
              <strong>{m.display_name}</strong>
              <div className="hint">{m.output_unit}</div>
              <div className="hint">{m.description.split("—")[0]}</div>
            </button>
          );
        })}
      </div>

      {sch && meta && (
        <>
          <h2>2 · {meta.display_name} inputs</h2>
          <p className="lead">{sch.description}</p>
          <p className="badges" aria-label="Standards">
            {sch.standards.map((s) => (
              <span key={s} className="badge">
                {s}
              </span>
            ))}
          </p>
          <p className="hint">Boundary: {sch.boundary}</p>
          {SECTION_ORDER.filter((s) => bySection[s]?.length).map((sec) => (
            <fieldset key={sec} className="card" style={{ marginTop: 10 }}>
              <legend>
                <strong>{SECTION_LABEL[sec] || sec}</strong> <span className="hint">({selectorLabel(sec)} where applicable)</span>
              </legend>
              <div className="grid inputs">{bySection[sec].map((f) => renderField(active, sch, f))}</div>
            </fieldset>
          ))}
          <p style={{ marginTop: 8 }}>
            <Link href={`/help/levelized-${active}`}>Help for {meta.display_name} — formulas, worked examples, limitations →</Link>
          </p>

          <h2>3 · Live preview</h2>
          {r ? (
            <div role="status" aria-live="polite">
              <div className="grid kpis">
                <KpiCard
                  label={`${r.display_name} (levelized)`}
                  value={`${fmt2(r.value)} ${r.unit}`}
                  tone="pos"
                  sub={r.selector ? JSON.stringify(r.selector) : ""}
                />
                <KpiCard
                  label="Exergy factor fₑ"
                  value={r.exergy_factor != null ? fmt2(r.exergy_factor) : "—"}
                  sub={active === "lcoex" ? `T₀=${r.trace?.t0_k} K · p₀=${r.trace?.p0_bar} bar` : "see trace"}
                />
                <KpiCard
                  label="Carbon intensity"
                  value={
                    r.carbon_ready?.emission_intensity_kg_per_kg_h2 != null
                      ? `${fmt2(r.carbon_ready.emission_intensity_kg_per_kg_h2)} kg/kg`
                      : r.carbon_ready?.emission_intensity_kg_per_t_nh3 != null
                        ? `${fmt2(r.carbon_ready.emission_intensity_kg_per_t_nh3)} kg/t`
                        : r.carbon_ready?.emission_intensity_kg_per_m3 != null
                          ? `${fmt2(r.carbon_ready.emission_intensity_kg_per_m3)} kg/m³`
                          : r.carbon_ready?.emission_intensity_kg_per_kwh_th != null
                            ? `${fmt2(r.carbon_ready.emission_intensity_kg_per_kwh_th)} kg/kWh`
                            : "—"
                  }
                  sub={r.carbon_ready?.annual_tco2e ? `${fmt2(r.carbon_ready.annual_tco2e)} t/yr` : ""}
                />
                <KpiCard
                  label="Annual output"
                  value={r.finance_ready?.annual_output ? fmt2(r.finance_ready.annual_output) : "—"}
                  sub={r.finance_ready?.output_unit || ""}
                />
              </div>
              <p className="hint">Boundary: {r.boundary}</p>
              {!!r.warnings?.length && (
                <div className="notice" role="note">
                  ⚠{" "}
                  {r.warnings.map((w, i) => (
                    <div key={i}>{w}</div>
                  ))}
                </div>
              )}
              {active === "lcoex" && r.trace && (
                <div className="notice" role="note">
                  <strong>Exergy context (always shown):</strong> fₑ = {fmt2(r.trace.exergy_factor)} · reference environment T₀ = {r.trace.t0_k} K, p₀ ={" "}
                  {r.trace.p0_bar} bar · η_ex = {fmt2(r.trace.eta_ex)} · basis: {r.trace.exergy_basis}
                </div>
              )}
              <details>
                <summary>
                  <strong>Breakdown / trace</strong> — CAPEX, OPEX, CRF, denominator, citations
                </summary>
                <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
                  <table>
                    <caption>Calculation intermediates for {r.display_name}</caption>
                    <thead>
                      <tr>
                        <th scope="col">Intermediate</th>
                        <th scope="col">Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(r.trace || {})
                        .filter(([, v]) => v !== null && v !== undefined)
                        .map(([k, v]) => (
                          <tr key={k}>
                            <th scope="row">{k}</th>
                            <td className="num">{typeof v === "object" ? JSON.stringify(v) : String(v)}</td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
                <p className="hint">Formulas: {(r.formulas || []).join(" · ")}</p>
                <p className="hint">
                  Citations:{" "}
                  {Object.entries(r.citations || {})
                    .slice(0, 8)
                    .map(([k, v]) => `${k}: ${v}`)
                    .join("; ")}
                </p>
              </details>
            </div>
          ) : (
            <p className="hint">Enter inputs — the live preview appears here (updates as you type).</p>
          )}

          <h2>4 · Cross-metric comparison (LCOEx column)</h2>
          <fieldset className="card">
            <legend>
              <strong>Include in comparison</strong>
            </legend>
            <div className="flex" role="group" aria-label="Metrics to compare">
              {metas.map((m) => (
                <label key={m.metric_id} className="field inline">
                  <input
                    type="checkbox"
                    checked={compare.includes(m.metric_id)}
                    onChange={() => setCompare((c) => (c.includes(m.metric_id) ? c.filter((x) => x !== m.metric_id) : [...c, m.metric_id]))}
                  />{" "}
                  {m.display_name}
                </label>
              ))}
            </div>
          </fieldset>
          <div className="tablewrap" style={{ marginTop: 10 }} tabIndex={0} role="region" aria-label="Scrollable table region">
            <table>
              <caption>Cross-metric comparison — LCOEx is the thermodynamically comparable column (USD/kWh_ex); never compare raw units across metrics</caption>
              <thead>
                <tr>
                  <th scope="col">Metric</th>
                  <th scope="col">Value</th>
                  <th scope="col">Unit</th>
                  <th scope="col">LCOEx (USD/kWh_ex)</th>
                  <th scope="col">Exergy factor</th>
                </tr>
              </thead>
              <tbody>
                {compareRows.map((x) => (
                  <tr key={x.id}>
                    <th scope="row">{x.meta!.display_name}</th>
                    <td className="num">{x.res ? fmt2(x.res.value) : "—"}</td>
                    <td>{x.res?.unit || x.meta!.output_unit}</td>
                    <td className="num">{x.res?.lcoex_usd_per_kwh_ex != null ? fmt2(x.res.lcoex_usd_per_kwh_ex) : "—"}</td>
                    <td className="num">{x.res?.exergy_factor != null ? fmt2(x.res.exergy_factor) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {compareRows.some((x) => x.res?.lcoex_usd_per_kwh_ex != null) && (
            <div className="card" style={{ marginTop: 12 }} role="img" aria-label="LCOEx comparison chart">
              <strong>LCOEx comparison (USD/kWh_ex)</strong>
              {compareRows
                .filter((x) => x.res?.lcoex_usd_per_kwh_ex != null)
                .map((x) => (
                  <div key={x.id} style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 6 }}>
                    <span style={{ minWidth: 200 }}>{x.meta!.display_name}</span>
                    <span style={{ flex: 1, background: "var(--bg)", border: "1px solid var(--line)", borderRadius: 6, height: 16, position: "relative" }}>
                      <span
                        style={{
                          position: "absolute",
                          left: 0,
                          top: 2,
                          bottom: 2,
                          width: `${Math.max(2, (Number(x.res.lcoex_usd_per_kwh_ex) / exMax) * 100)}%`,
                          background: "var(--brand)",
                          borderRadius: 4,
                        }}
                      />
                    </span>
                    <span className="num">{fmtMoney(x.res.lcoex_usd_per_kwh_ex)}/kWh_ex</span>
                  </div>
                ))}
            </div>
          )}

          <h2>5 · Calculate, chain, save &amp; export</h2>
          <div className="card">
            <div className="flex">
              <label className="field inline">
                Scenario name
                <input type="text" value={scenarioName} onChange={(e) => setScenarioName(e.target.value)} />
              </label>
              <label className="field inline">
                Product price (USD/unit, optional — Finance margin)
                <input
                  type="number"
                  step="any"
                  min={0}
                  value={productPrice}
                  onChange={(e) => setProductPrice(e.target.value)}
                  placeholder="e.g. heat sale price"
                />
              </label>
            </div>
            <div className="btnrow">
              <button type="button" onClick={runProfessional} disabled={!!busy}>
                ▶ Run Professional Calculation
              </button>
              <button type="button" className="btn secondary" onClick={saveScenario} disabled={!!busy}>
                Save as Scenario
              </button>
              <button type="button" className="btn secondary" onClick={() => exportFile("xlsx")} disabled={!!busy}>
                Export XLSX
              </button>
              <button type="button" className="btn secondary" onClick={() => exportFile("pdf")} disabled={!!busy}>
                Export PDF
              </button>
            </div>
            <fieldset style={{ marginTop: 14 }}>
              <legend>
                <strong>Chain LCOEx from an upstream saved scenario</strong>
              </legend>
              <p className="hint">
                Paste a scenario id saved from any levelized metric (e.g. an LCOH-Heat scenario) — its value ÷ exergy factor becomes LCOEx_in (B2.6 chaining).
              </p>
              <div className="flex">
                <label className="field inline">
                  Upstream scenario id
                  <input type="text" value={upstreamId} onChange={(e) => setUpstreamId(e.target.value)} placeholder="uuid from Save as Scenario" />
                </label>
                <button type="button" className="btn secondary" onClick={chainUpstream} disabled={!!busy || !upstreamId}>
                  ⛓ Chain into LCOEx
                </button>
              </div>
            </fieldset>
          </div>
        </>
      )}
    </ModuleShell>
  );
}
