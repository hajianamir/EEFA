"use client";
import { useEffect, useMemo, useState } from "react";
import { Chart } from "@/components/Chart";
import { errMsg, postJSON } from "@/lib/api";
import type { CashflowIndicators, CashflowInput, CashflowResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { CARRIERS, TECHNOLOGIES, defaultsFor, fmtMoney, fmtPct, fmtX, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell, NumField, TechParamFields } from "@/components/ui";

function financeDefaults(d: { capacity_kw: number; price_value: number; capex_usd_kw: number; capacity_factor: number }) {
  return {
    capacity_kw: d.capacity_kw,
    price: d.price_value,
    capex_kw: d.capex_usd_kw,
    cf: d.capacity_factor,
    discount: 0.07,
    tax: 0.25,
    debt_frac: 0.6,
    debt_rate: 0.05,
    tenor: 15,
    dep_method: "linear",
    dep_rate: 0.1,
    itc: 0,
    ptc: 0,
    sculpted: false,
    target_dscr: 1.3,
    rev_esc: 0.02,
    cost_esc: 0.02,
    wc_pct: 0.05,
    carbon_price: 25,
    carbon_t: 0,
    salvage: 0,
  };
}

type FinanceForm = ReturnType<typeof financeDefaults>;
type NumericFinanceKey = { [K in keyof FinanceForm]: FinanceForm[K] extends number ? K : never }[keyof FinanceForm];

export default function FinancePage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [f, setF] = useState<FinanceForm>(() => financeDefaults(d));
  const [params, setParams] = useState<Record<string, number>>(() => Object.fromEntries(tech.fields.map((x) => [x.key, x.def])));
  const [r, setR] = useState<CashflowResult | null>(null);
  const [err, setErr] = useState("");

  // Reset form state when technology/carrier selection changes (render-phase
  // adjustment per React docs; avoids set-state-in-effect cascades).
  const [prevTechnology, setPrevTechnology] = useState(technology);
  if (technology !== prevTechnology) {
    setPrevTechnology(technology);
    setF(financeDefaults(d));
    setParams(Object.fromEntries(tech.fields.map((x) => [x.key, x.def])));
  }
  const [prevCarrier, setPrevCarrier] = useState(carrier);
  if (carrier !== prevCarrier) {
    setPrevCarrier(carrier);
    setF((s: FinanceForm) => ({ ...s, price: CARRIERS[carrier].defaultPrice }));
  }

  const inputs = useMemo(() => {
    const inp: CashflowInput = {
      technology,
      capacity_kw: f.capacity_kw,
      capacity_factor: f.cf,
      capex_usd_kw: f.capex_kw,
      electricity_price_usd_mwh: carrier === "electricity" ? f.price : 80,
      discount_rate: f.discount,
      tax_rate: f.tax,
      debt_fraction: f.debt_frac,
      debt_rate: f.debt_rate,
      debt_tenor_years: f.tenor,
      depreciation_method: f.dep_method,
      depreciation_rate: f.dep_rate,
      itc_pct: f.itc,
      ptc_usd_mwh: f.ptc,
      debt_sculpted: f.sculpted,
      target_dscr: f.target_dscr,
      revenue_escalation: f.rev_esc,
      cost_escalation: f.cost_esc,
      working_capital_pct_revenue: f.wc_pct,
      carbon_price_usd_t: f.carbon_price,
      carbon_credits_t_per_year: f.carbon_t,
      salvage_pct_capex: f.salvage,
      degradation: params["degradation"] ?? 0.005,
      life_years: tech.life,
    };
    tech.fields.forEach((x) => {
      if (x.mapped) inp[x.mapped] = params[x.key];
    });
    if (params["fuel_usd_mwh"] != null) inp.fuel_usd_mwh = params["fuel_usd_mwh"];
    return inp;
  }, [f, technology, carrier, params]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional deps; tech derives from technology (already listed)

  // Clear the previous error during render when inputs change (render-phase
  // adjustment, React docs pattern) — replaces the synchronous setErr("")
  // that run() performed inside the fetch effect (F10 restructure).
  const [prevInputs, setPrevInputs] = useState(inputs);
  if (prevInputs !== inputs) {
    setPrevInputs(inputs);
    if (err) setErr("");
  }

  // Fetch-on-inputs-change: state is set only in promise continuations
  // (never synchronously in the effect); `cancelled` drops stale responses
  // so the last-requested inputs always win (F10 restructure).
  useEffect(() => {
    if (!inputs.capacity_kw) return;
    let cancelled = false;
    postJSON<CashflowResult>("/api/cashflow", inputs)
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
  }, [inputs]);

  const ind = (r?.indicators ?? {}) as CashflowIndicators;
  const chart = (r?.years || []).slice(0, 30).map((y) => ({ year: y.year, DSCR: y.dscr, CFADS_k: Math.round(y.cfads / 1000) }));
  const set = (k: NumericFinanceKey) => (v: number) => setF((s) => ({ ...s, [k]: v }) as FinanceForm);

  return (
    <ModuleShell
      title="Finance & Investment Appraisal"
      moduleCode="5.4 / 5.5"
      helpSlug="finance"
      purpose={`EN 17463 VALERI appraisal of ${tech.label}: NPV at the WACC-based calculation rate, IRR/MIRR, paybacks, B/C, ROIC — plus project-finance debt (annuity or DSCR-sculpted), DSCR profile and LLCR. Carrier price basis: ${CARRIERS[carrier].label} (${CARRIERS[carrier].priceUnit}).`}
      standards={["EN 17463:2021 VALERI", "Project-finance DSCR/LLCR practice"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard
          label="NPV (USD)"
          value={fmtMoney(ind.npv_usd)}
          tone={Number(ind.npv_usd) >= 0 ? "pos" : "neg"}
          sub={Number(ind.npv_usd) >= 0 ? "Creates value (NPV>0)" : "Destroys value (NPV<0)"}
        />
        <KpiCard label="Project IRR" value={fmtPct(ind.irr)} sub={`vs hurdle ${fmtPct(f.discount)}`} />
        <KpiCard label="Equity IRR" value={fmtPct(ind.equity_irr)} />
        <KpiCard label="MIRR" value={fmtPct(ind.mirr)} />
        <KpiCard
          label="Min DSCR"
          value={fmtX(ind.min_dscr)}
          tone={ind.min_dscr && ind.min_dscr < 1.2 ? "neg" : "pos"}
          sub={ind.min_dscr && ind.min_dscr < 1.2 ? "Below 1.20x bankability" : "Bankable range"}
        />
        <KpiCard label="LLCR at close" value={fmtX(ind.llcr_at_close)} />
        <KpiCard label="Discounted payback" value={ind.discounted_payback_years != null ? `${fmt2(ind.discounted_payback_years)} yrs` : "—"} />
        <KpiCard label="ROIC (avg)" value={fmtPct(ind.roic_avg)} />
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <div className="grid inputs">
          <NumField label="Capacity" unit="kW" value={f.capacity_kw ?? 0} onChange={set("capacity_kw")} />
          <NumField
            label={CARRIERS[carrier].priceLabel}
            unit={CARRIERS[carrier].priceUnit}
            value={f.price ?? 0}
            onChange={set("price")}
            hint={
              carrier !== "electricity"
                ? "Electricity revenue still priced at 80 USD/MWh in this build; carrier savings are monetised in the Savings module."
                : "USD/MWh electricity price (year 1)."
            }
          />
          <NumField label="CAPEX" unit="USD/kW" value={f.capex_kw ?? 0} onChange={set("capex_kw")} />
          <NumField label="Capacity factor" unit="0–1" value={f.cf ?? 0} onChange={set("cf")} min={0.01} max={1} />
          <NumField label="Discount rate (WACC)" unit="/yr" value={f.discount ?? 0.07} onChange={set("discount")} hint="EN 17463 calculation rate." />
          <NumField label="Tax rate" unit="/yr" value={f.tax ?? 0.25} onChange={set("tax")} min={0} max={1} />
          <NumField label="Debt fraction" unit="0–1" value={f.debt_frac ?? 0} onChange={set("debt_frac")} min={0} max={1} />
          <NumField label="Debt interest rate" unit="/yr" value={f.debt_rate ?? 0} onChange={set("debt_rate")} />
          <NumField label="Debt tenor" unit="years" value={f.tenor ?? 15} onChange={set("tenor")} />
          <label className="field">
            Depreciation method
            <select value={f.dep_method || "linear"} onChange={(e) => setF((s: FinanceForm) => ({ ...s, dep_method: e.target.value }))}>
              <option value="linear">Linear (straight-line)</option>
              <option value="declining">Declining balance</option>
            </select>
          </label>
          {f.dep_method === "declining" && <NumField label="Declining rate" unit="/yr" value={f.dep_rate ?? 0.1} onChange={set("dep_rate")} />}
          <NumField label="Investment tax credit (ITC)" unit="fraction of CAPEX" value={f.itc ?? 0} onChange={set("itc")} min={0} max={1} step={0.01} />
          <NumField label="Production credit (PTC, first 10 yrs)" unit="USD/MWh" value={f.ptc ?? 0} onChange={set("ptc")} />
          <label className="field">
            Debt structure
            <select value={String(!!f.sculpted)} onChange={(e) => setF((s: FinanceForm) => ({ ...s, sculpted: e.target.value === "true" }))}>
              <option value="false">Annuity (equal debt service)</option>
              <option value="true">Sculpted to target DSCR</option>
            </select>
            <span className="hint">Sculpted debt is sized so service = CFADS ÷ target DSCR exactly amortises.</span>
          </label>
          {f.sculpted && <NumField label="Target DSCR" unit="x" value={f.target_dscr ?? 1.3} onChange={set("target_dscr")} step={0.05} />}
          <NumField label="Revenue escalation" unit="/yr" value={f.rev_esc ?? 0.02} onChange={set("rev_esc")} step={0.005} />
          <NumField
            label="Cost escalation"
            unit="/yr"
            value={f.cost_esc ?? 0.02}
            onChange={set("cost_esc")}
            step={0.005}
            hint="Separate inflation for costs vs revenues (§5.4)."
          />
          <NumField label="Working capital" unit="fraction of revenue" value={f.wc_pct ?? 0.05} onChange={set("wc_pct")} step={0.01} />
          <NumField label="Carbon credits sold" unit="tCO₂e/yr" value={f.carbon_t ?? 0} onChange={set("carbon_t")} hint="From Carbon module net credits." />
          <NumField label="Carbon price" unit="USD/t" value={f.carbon_price ?? 25} onChange={set("carbon_price")} />
          <NumField label="Salvage value" unit="fraction of CAPEX" value={f.salvage ?? 0} onChange={set("salvage")} step={0.01} />
        </div>
        <TechParamFields fields={tech.fields} values={params} onChange={(k, v) => setParams((p) => ({ ...p, [k]: v }))} />
        <p className="formula" tabIndex={0} style={{ marginTop: 10 }}>
          NPV = Σ CF_t/(1+r)^t · WACC = w_d·r_d·(1−τ) + w_e·r_e · DSCR = CFADS ÷ debt service · LLCR = PV(CFADS, loan life) ÷ debt outstanding
        </p>
      </div>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(320px,1fr))", marginTop: 12 }}>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>CFADS (kUSD) by year</h3>
          <Chart
            ariaLabel="Bar chart of cash flow available for debt service (CFADS) by year, in thousands of USD. Exact values are in the debt schedule table."
            data={[{ x: chart.map((c) => c.year), y: chart.map((c) => c.CFADS_k), type: "bar", name: "CFADS kUSD", marker: { color: "#0b6e4f" } }]}
            layout={{ xaxis: { title: "Year" }, yaxis: { title: "CFADS (kUSD)" } }}
            height={240}
          />
        </div>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>DSCR profile</h3>
          <Chart
            ariaLabel="Line chart of annual DSCR with a dashed 1.20x bankability threshold. Values below 1.20 are flagged in the table."
            data={[{ x: chart.map((c) => c.year), y: chart.map((c) => c.DSCR), type: "scatter", mode: "lines", name: "DSCR", line: { color: "#b42318" } }]}
            layout={{
              xaxis: { title: "Year" },
              yaxis: { title: "DSCR (x)", rangemode: "tozero" },
              shapes: [{ type: "line", x0: 0, x1: 1, xref: "paper", y0: 1.2, y1: 1.2, line: { dash: "dash", color: "#b42318", width: 1 } }],
              annotations: [
                {
                  x: 1,
                  xref: "paper",
                  xanchor: "right",
                  y: 1.2,
                  yanchor: "bottom",
                  text: "1.20x bankability",
                  showarrow: false,
                  font: { size: 11, color: "#b42318" },
                },
              ],
            }}
            height={240}
          />
        </div>
      </div>
      <div className="tablewrap" tabIndex={0} role="region" aria-label={`Debt schedule and coverage for ${tech.label}`}>
        <table>
          <caption>Debt schedule &amp; coverage ({tech.label})</caption>
          <thead>
            <tr>
              <th scope="col">Year</th>
              <th scope="col">CFADS (USD)</th>
              <th scope="col">Debt service (USD)</th>
              <th scope="col">Principal (USD)</th>
              <th scope="col">Balance (USD)</th>
              <th scope="col">DSCR</th>
            </tr>
          </thead>
          <tbody>
            {(r?.years || []).slice(0, 30).map((y) => (
              <tr key={y.year}>
                <th scope="row">{y.year}</th>
                <td className="num">{fmtMoney(y.cfads)}</td>
                <td className="num">{fmtMoney(y.debt_service)}</td>
                <td className="num">{fmtMoney(y.principal)}</td>
                <td className="num">{fmtMoney(y.debt_balance)}</td>
                <td className={`num ${y.dscr != null && y.dscr < 1.2 ? "neg" : ""}`}>
                  {y.dscr != null ? `${fmt2(y.dscr)}x${y.dscr < 1.2 ? " (warning)" : ""}` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </ModuleShell>
  );
}
