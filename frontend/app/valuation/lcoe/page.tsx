"use client";
import { useEffect, useMemo, useState } from "react";
import { useForm, type FieldError } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { errMsg, postJSON } from "@/lib/api";
import type { LcoeResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, TECH_LIST, fmt2 } from "@/lib/techMeta";
import { Chart } from "@/components/Chart";
import { ErrorNotice, KpiCard, ModuleShell, TechParamFields } from "@/components/ui";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

/** LCOE form schema (Phase C, D23): mirrors the backend FinanceInput ranges —
    invalid values are caught client-side with field-level English errors and
    never silently coerced. */
const lcoeSchema = z.object({
  capex_kw: z.number({ message: "CAPEX is required." }).positive("CAPEX must be greater than 0 USD/kW."),
  cf: z
    .number({ message: "Capacity factor is required." })
    .min(0.01, "Capacity factor must be at least 0.01 (1%).")
    .max(1, "Capacity factor cannot exceed 1 (100%)."),
  discount: z
    .number({ message: "Discount rate is required." })
    .min(0, "Discount rate cannot be negative.")
    .max(0.3, "Discount rate above 30%/yr is outside the supported range — check the value."),
  carbonPrice: z.number({ message: "Carbon price is required." }).min(0, "Carbon price cannot be negative."),
});
type LcoeForm = z.infer<typeof lcoeSchema>;

function RhfNumField({
  id,
  label,
  unit,
  hint,
  error,
  ...inputProps
}: {
  id: string;
  label: string;
  unit?: string;
  hint?: string;
  error?: string;
} & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{unit ? `${label} (${unit})` : label}</Label>
      <Input
        id={id}
        type="number"
        step="any"
        aria-invalid={!!error}
        aria-describedby={[hint ? `${id}-hint` : null, error ? `${id}-error` : null].filter(Boolean).join(" ") || undefined}
        {...inputProps}
      />
      {hint && !error && (
        <span id={`${id}-hint`} className="hint">
          {hint}
        </span>
      )}
      {error && (
        <span id={`${id}-error`} role="alert" className="text-sm text-destructive">
          {error}
        </span>
      )}
    </div>
  );
}

export default function LcoePage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [params, setParams] = useState<Record<string, number>>({});
  const [result, setResult] = useState<LcoeResult | null>(null);
  const [all, setAll] = useState<{ tech: string; lcoe: number }[]>([]);
  const [err, setErr] = useState("");

  const form = useForm<LcoeForm>({
    resolver: zodResolver(lcoeSchema),
    mode: "onChange",
    defaultValues: { capex_kw: tech.capex_kw, cf: tech.cf, discount: 0.07, carbonPrice: 50 },
  });
  // eslint-disable-next-line react-hooks/incompatible-library -- RHF watch() is the subscription API; React Compiler is not enabled
  const watched = form.watch();
  const { capex_kw: capex, cf, discount, carbonPrice } = watched;

  useEffect(() => {
    setParams(Object.fromEntries(tech.fields.map((f) => [f.key, f.def])));
    form.reset({ capex_kw: tech.capex_kw, cf: tech.cf, discount: 0.07, carbonPrice: 50 });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- intentional reset trigger on technology change; form.reset reads latest tech via closure
  }, [technology]);

  const payload = useMemo(() => {
    const p: Record<string, number | string> = { technology, discount_rate: discount, carbon_price_t: carbonPrice, capex_kw: capex, cf };
    tech.fields.forEach((f) => {
      if (f.mapped) p[f.mapped] = params[f.key];
      if (f.key === "degradation") p.degradation = params[f.key];
    });
    if (params["fuel_usd_mwh"] != null) p.fuel_mwh = params["fuel_usd_mwh"];
    return p;
    // eslint-disable-next-line react-hooks/exhaustive-deps -- intentional deps; payload reads params/tech fields via closure
  }, [technology, discount, carbonPrice, capex, cf, params]);

  async function run() {
    if (!form.formState.isValid) {
      const first = Object.values(form.formState.errors)[0] as FieldError | undefined;
      setErr(first?.message ? `Please fix the form: ${first.message}` : "Please fix the highlighted fields.");
      return;
    }
    setErr("");
    try {
      setResult(await postJSON<LcoeResult>("/api/lcoe", payload));
      const rows = await Promise.all(
        TECH_LIST.map(async (t) => {
          const r = await postJSON<LcoeResult>("/api/lcoe", { technology: t.key, discount_rate: discount, carbon_price_t: carbonPrice }).catch(() => null);
          return { tech: t.label.replace(/^Wind — /, ""), lcoe: r?.lcoe_usd_mwh ?? 0 };
        }),
      );
      setAll(rows.sort((a, b) => a.lcoe - b.lcoe));
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  useEffect(() => {
    run();
  }, [payload]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional trigger deps; run() reads latest state via closure (re-created each render)

  const errs = form.formState.errors;
  return (
    <ModuleShell
      title="LCOE — Levelised Cost of Electricity"
      moduleCode="5.1"
      helpSlug="lcoe"
      purpose={`Discounted lifetime cost divided by discounted generation for ${tech.label} (source: ${tech.source}). Change technology or carrier in the top bar — fields, units and defaults update. Carrier: ${carrier}.`}
      standards={["OECD-NEA/EPRI 2025", "IRENA RPGC 2024", "NREL ATB 2024"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="LCOE (USD/MWh)" value={result ? fmt2(result.lcoe_usd_mwh) : "—"} sub={tech.label} tone="pos" />
        <KpiCard label="CAPEX (USD/kW)" value={capex != null && isFinite(capex) ? String(capex) : "—"} sub={tech.source} />
        <KpiCard label="Capacity factor" value={cf != null && isFinite(cf) ? `${(cf * 100).toFixed(1)}%` : "—"} sub={`${tech.life}-yr life`} />
        <KpiCard
          label="Carbon price (USD/t)"
          value={carbonPrice != null && isFinite(carbonPrice) ? String(carbonPrice) : "—"}
          sub="NEA/EPRI illustrative: 50"
        />
      </div>
      <form className="card mt-3" onSubmit={(e) => e.preventDefault()} noValidate aria-label="LCOE inputs">
        <div className="grid inputs">
          <RhfNumField
            id="lcoe-capex"
            label="CAPEX"
            unit="USD/kW"
            hint="Overnight capital cost incl. grid connection."
            error={errs.capex_kw?.message}
            {...form.register("capex_kw", { valueAsNumber: true })}
          />
          <RhfNumField
            id="lcoe-cf"
            label="Capacity factor"
            unit="0–1"
            hint="Annual generation ÷ (capacity × 8760 h)."
            error={errs.cf?.message}
            {...form.register("cf", { valueAsNumber: true })}
          />
          <RhfNumField
            id="lcoe-discount"
            label="Discount rate"
            unit="/yr"
            hint="NEA/EPRI 2025: 5% real; IEA 2020: 7%."
            error={errs.discount?.message}
            {...form.register("discount", { valueAsNumber: true })}
          />
          <RhfNumField
            id="lcoe-carbon"
            label="Carbon price"
            unit="USD/tCO₂"
            hint="Applied to the technology emission factor."
            error={errs.carbonPrice?.message}
            {...form.register("carbonPrice", { valueAsNumber: true })}
          />
        </div>
        <TechParamFields fields={tech.fields} values={params} onChange={(k, v) => setParams((p) => ({ ...p, [k]: v }))} />
        <p className="formula mt-3">LCOE = Σ_t (CAPEX_t + FOM_t + VOM_t + Fuel_t + CO₂_t)/(1+r)^t ÷ Σ_t Generation_t/(1+r)^t</p>
        <p className="hint">{tech.notes}</p>
      </form>
      <div className="card mt-3">
        <h3 style={{ marginTop: 0 }}>
          All technologies at {discount != null && isFinite(discount) ? Math.round(discount * 100) : "—"}% discount, {carbonPrice} USD/t CO₂ (USD/MWh)
        </h3>
        <Chart
          ariaLabel="Bar chart comparing LCOE of all technologies in USD per MWh, sorted ascending, cheapest first. Exact values are in the table below."
          data={[{ x: all.map((r) => r.tech), y: all.map((r) => r.lcoe), type: "bar", name: "LCOE USD/MWh", marker: { color: "#0b6e4f" } }]}
          layout={{ xaxis: { title: "Technology (sorted cheapest first)", tickangle: -30 }, yaxis: { title: "LCOE (USD/MWh)" } }}
          height={320}
        />
        <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
          <table>
            <caption>LCOE by technology (USD/MWh)</caption>
            <thead>
              <tr>
                <th scope="col">Technology</th>
                <th scope="col">LCOE</th>
              </tr>
            </thead>
            <tbody>
              {all.map((r) => (
                <tr key={r.tech}>
                  <th scope="row">{r.tech}</th>
                  <td className="num">{fmt2(r.lcoe)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </ModuleShell>
  );
}
