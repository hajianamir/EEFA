"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { errMsg, postJSON, getJSON } from "@/lib/api";
import type { CashflowIndicators, CashflowResult, HealthResult, LcoeResult } from "@/lib/types";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useStore } from "@/lib/store";
import { CARRIERS, TECHNOLOGIES, TECH_LIST, defaultsFor, fmtMoney, fmtPct, fmtX } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, TechParamFields } from "@/components/ui";

const MODULE_MAP = [
  { href: "/valuation/lcoe", title: "Core Valuation", desc: "LCOE · VALCOE · Firm LCOE · LCOS per OECD-NEA/EPRI & IEA" },
  { href: "/savings", title: "Carrier Savings", desc: "Water, electricity, gas, heat & cooling vs baseline" },
  { href: "/carbon", title: "Carbon & CBDC", desc: "ICVCM CCP credits, MRV workflow, Genesis-style settlement" },
  { href: "/finance", title: "Finance & Pro-Forma", desc: "NPV/IRR/DSCR/LLCR, sculpted debt, IS/CF/BS (EN 17463)" },
  { href: "/risk/monte-carlo", title: "Risk & Real Options", desc: "Tornado sensitivity, Monte Carlo, VaR/CVaR, ENPV trees" },
  { href: "/operations/dispatch", title: "System & Operations", desc: "Hourly dispatch, storage, DSM, forecasting" },
  { href: "/climate", title: "Climate & Supply Chain", desc: "IPCC SSP scenarios, adaptation CBA, delay risk" },
  { href: "/data", title: "Data, GIS & Library", desc: "NASA POWER / PVGIS connectors, maps, assumption registry" },
];

export default function Dashboard() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const dflt = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [params, setParams] = useState<Record<string, number>>(() => Object.fromEntries(tech.fields.map((f) => [f.key, f.def])));
  const [capKw, setCapKw] = useState(dflt.capacity_kw);
  const [price, setPrice] = useState(dflt.price_value);
  const [result, setResult] = useState<CashflowResult | null>(null);
  const [lcoeVal, setLcoeVal] = useState<number | null>(null);
  const [err, setErr] = useState("");
  const c = CARRIERS[carrier];

  // Reset form state when the selected technology changes (render-phase
  // adjustment per React docs; avoids set-state-in-effect and the stale
  // first-fetch closure the previous effect version had).
  const [prevTechnology, setPrevTechnology] = useState(technology);
  if (technology !== prevTechnology) {
    setPrevTechnology(technology);
    setParams(Object.fromEntries(tech.fields.map((f) => [f.key, f.def])));
    setCapKw(dflt.capacity_kw);
    setPrice(dflt.price_value);
  }
  // Reset the carrier price during render when the carrier changes
  // (render-phase adjustment per React docs; F10 restructure).
  const [prevCarrier, setPrevCarrier] = useState(carrier);
  if (carrier !== prevCarrier) {
    setPrevCarrier(carrier);
    setPrice(CARRIERS[carrier].defaultPrice);
  }

  function buildInputs(): Record<string, number | string | boolean> {
    const inputs: Record<string, number | string | boolean> = {
      technology,
      capacity_kw: capKw,
      capacity_factor: tech.cf,
      capex_usd_kw: tech.capex_kw,
      electricity_price_usd_mwh: carrier === "electricity" ? price : 80,
      discount_rate: 0.07,
      debt_fraction: 0.6,
      debt_rate: 0.05,
      debt_tenor_years: 15,
      tax_rate: 0.25,
      degradation: params["degradation"] ?? 0.005,
    };
    tech.fields.forEach((f) => {
      if (f.mapped) inputs[f.mapped] = params[f.key];
    });
    if (params["fuel_usd_mwh"] != null) inputs.fuel_usd_mwh = params["fuel_usd_mwh"];
    return inputs;
  }
  async function fetchAll() {
    const [cf, lc] = await Promise.all([
      postJSON<CashflowResult>("/api/cashflow", buildInputs()),
      postJSON<LcoeResult>("/api/lcoe", { technology, discount_rate: 0.07, degradation: params["degradation"] ?? 0 }),
    ]);
    return { cf, lc };
  }
  // Button-triggered recalculate: clearing the error synchronously in the
  // event handler is the sanctioned pattern (no effect involved).
  async function run() {
    setErr("");
    try {
      const { cf, lc } = await fetchAll();
      setResult(cf);
      setLcoeVal(lc.lcoe_usd_mwh);
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  // Fetch-on-selection-change: error cleared during render when technology/
  // carrier changes; state set only in continuations; stale dropped (F10).
  const selectionKey = `${technology}|${carrier}`;
  const [prevSelectionKey, setPrevSelectionKey] = useState(selectionKey);
  if (prevSelectionKey !== selectionKey) {
    setPrevSelectionKey(selectionKey);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    fetchAll()
      .then(({ cf, lc }) => {
        if (!cancelled) {
          setResult(cf);
          setLcoeVal(lc.lcoe_usd_mwh);
        }
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- triggers are technology/carrier only; parameter edits refetch via the button (previous behaviour)
  }, [technology, carrier]);
  const health = useQuery({ queryKey: ["health"], queryFn: () => getJSON<HealthResult>("/api/v1/health") });

  const ind = (result?.indicators ?? {}) as CashflowIndicators;
  return (
    <section aria-labelledby="dash-h">
      <p className="crumb">EEFA · Overview</p>
      <h1 id="dash-h">Modular energy-economics platform</h1>
      <p className="lead">
        Select a <strong>technology</strong> and an <strong>energy carrier</strong> in the top bar — every module below (forms, fields, units, defaults and
        guidance) adapts to your selection. Currently analysing:
        <strong> {tech.label}</strong> ({tech.source}) selling <strong>{c.label}</strong> at{" "}
        <strong>
          {c.defaultPrice} {c.priceUnit}
        </strong>
        .
      </p>
      <ErrorNotice msg={err} />
      {health.data && (
        <p
          role="status"
          className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 text-xs font-medium text-muted-foreground"
        >
          <ShieldCheck className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
          API v{health.data.version} · {health.data.database} · outbox pending: {health.data.outbox?.unpublished ?? 0}
          {health.data.outbox?.dead_letter ? ` · dead-letter: ${health.data.outbox.dead_letter}` : ""}
        </p>
      )}

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Quick indicators — {tech.label}</h2>
        <div className="grid kpis">
          <KpiCard label="LCOE (USD/MWh)" value={lcoeVal != null ? Number(lcoeVal).toFixed(1) : "—"} sub={tech.source} />
          <KpiCard label="NPV (USD)" value={fmtMoney(ind.npv_usd)} tone={Number(ind.npv_usd) >= 0 ? "pos" : "neg"} sub="EN 17463 criterion NPV > 0" />
          <KpiCard label="Project IRR" value={fmtPct(ind.irr)} sub={`WACC hurdle 7.0%`} />
          <KpiCard label="Min DSCR" value={fmtX(ind.min_dscr)} tone={ind.min_dscr && ind.min_dscr < 1.2 ? "neg" : "pos"} sub="Bankability ≥ 1.20x" />
          <KpiCard label="Capacity factor" value={fmtPct(tech.cf)} sub={`${tech.life}-year life`} />
          <KpiCard label="Primary carrier" value={c.label} sub={`${c.qtyUnit} · ${c.priceUnit}`} />
        </div>
        <div className="grid inputs" style={{ marginTop: 14 }}>
          <label className="field">
            Capacity (kW)
            <input type="number" value={capKw} min={1} onChange={(e) => setCapKw(+e.target.value)} />
          </label>
          <label className="field">
            {c.priceLabel} ({c.priceUnit})<input type="number" value={price} min={0} step="any" onChange={(e) => setPrice(+e.target.value)} />
            <span className="hint">Unit follows the selected carrier.</span>
          </label>
        </div>
        <TechParamFields fields={tech.fields} values={params} onChange={(k, v) => setParams((p) => ({ ...p, [k]: v }))} />
        <p className="hint" style={{ marginTop: 8 }}>
          {tech.notes}
        </p>
        <div className="btnrow">
          <Button onClick={run}>Recalculate with my parameters</Button>
          <Button variant="outline" asChild>
            <Link href="/finance">Open full Finance module →</Link>
          </Button>
        </div>
      </div>

      <h2>All modules</h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {MODULE_MAP.map((m) => (
          <Link key={m.href} href={m.href} className="card block transition-shadow hover:shadow-lg">
            <h3 className="mt-0">{m.title}</h3>
            <p className="text-sm text-muted-foreground">{m.desc}</p>
            <span className="font-bold text-primary">Open module →</span>
          </Link>
        ))}
      </div>
      <p className="hint" style={{ marginTop: 10 }}>
        14 technologies in the registry —{" "}
        {TECH_LIST.map((t) => t.label)
          .join(" · ")
          .replace(/^\s+/, "")}
        .
      </p>
    </section>
  );
}
