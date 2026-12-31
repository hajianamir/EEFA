"use client";
import Link from "next/link";
import { useId, useState } from "react";
import { CircleHelp } from "lucide-react";
import type { ParamField } from "@/lib/techMeta";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";

/** Module page shell: title, purpose, standards badges, contextual Help link (WCAG 3.2.6). */
export function ModuleShell({
  title,
  moduleCode,
  helpSlug,
  purpose,
  standards,
  children,
}: {
  title: string;
  moduleCode: string;
  helpSlug: string;
  purpose: string;
  standards: string[];
  children: React.ReactNode;
}) {
  return (
    <section aria-labelledby="mod-title">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="crumb">EEFA · Module {moduleCode}</p>
          <h1 id="mod-title">{title}</h1>
        </div>
        <Link className="helpq" href={`/help/${helpSlug}`} aria-label={`Open Help for ${title}`}>
          <CircleHelp className="h-5 w-5" aria-hidden="true" />
        </Link>
      </div>
      <p className="lead">{purpose}</p>
      <p className="badges" aria-label="Standards applied">
        {standards.map((s) => (
          <span key={s} className="badge">
            {s}
          </span>
        ))}
      </p>
      {children}
    </section>
  );
}

export function KpiCard({ label, value, sub, tone }: { label: string; value: string; sub?: string; tone?: "pos" | "neg" }) {
  return (
    <div className="card">
      <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className={cn("kpi-value num", tone === "pos" && "pos", tone === "neg" && "neg")}>{value}</div>
      {sub && <div className="hint">{sub}</div>}
    </div>
  );
}

/** Labelled numeric input (shadcn Input + Radix Label) with hint wired via
    aria-describedby and a stable htmlFor association (WCAG 1.3.1, 3.3.2, 4.1.2).
    D24: optional `error` renders a role="alert" message, sets aria-invalid and
    joins aria-describedby. D25: while editing, the raw text is kept locally so
    clearing/invalid entry propagates 0 (never NaN) with aria-invalid until a
    valid number is entered; blur resyncs to the controlled value. */
export function NumField({
  label,
  unit,
  hint,
  error,
  value,
  onChange,
  min,
  max,
  step,
}: {
  label: string;
  unit?: string;
  hint?: string;
  error?: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
  step?: number;
}) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  const showError = error !== undefined && error !== "";
  const errorId = showError ? `${id}-error` : undefined;
  const [raw, setRaw] = useState<string | null>(null);
  const [invalid, setInvalid] = useState(false);
  const describedBy = [hintId, errorId].filter(Boolean).join(" ") || undefined;
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{unit ? `${label} (${unit})` : label}</Label>
      <Input
        id={id}
        type="number"
        value={raw ?? (Number.isFinite(value) ? String(value) : "0")}
        min={min}
        max={max}
        step={step ?? "any"}
        aria-invalid={showError || invalid ? true : undefined}
        aria-describedby={describedBy}
        onChange={(e) => {
          const t = e.target.value;
          setRaw(t);
          const parsed = t.trim() === "" ? NaN : Number(t);
          if (Number.isFinite(parsed)) {
            setInvalid(false);
            onChange(parsed);
          } else {
            setInvalid(true);
            onChange(0);
          }
        }}
        onBlur={() => {
          setRaw(null);
          setInvalid(false);
        }}
      />
      {hint && (
        <span id={hintId} className="hint">
          {hint}
        </span>
      )}
      {showError && (
        <span id={errorId} role="alert" className="hint" style={{ color: "var(--destructive)" }}>
          {error}
        </span>
      )}
    </div>
  );
}

/** Renders the technology-specific parameter fields (dynamic sub-menu per dropdown selection). */
export function TechParamFields({
  fields,
  values,
  onChange,
}: {
  fields: ParamField[];
  values: Record<string, number>;
  onChange: (key: string, v: number) => void;
}) {
  if (!fields.length) return null;
  return (
    <fieldset className="card" style={{ marginTop: 12 }}>
      <legend>
        <strong>Technology-specific parameters</strong> <span className="hint">(fields, units and defaults change with the selected technology)</span>
      </legend>
      <div className="grid inputs">
        {fields.map((f) => (
          <NumField
            key={f.key}
            label={f.label}
            unit={f.unit}
            hint={f.hint}
            min={f.min}
            max={f.max}
            step={f.step}
            value={values[f.key] ?? f.def}
            onChange={(v) => onChange(f.key, v)}
          />
        ))}
      </div>
    </fieldset>
  );
}

export function ResultTable({ caption, head, rows }: { caption: string; head: string[]; rows: (string | number)[][] }) {
  return (
    <div className="tablewrap" style={{ marginTop: 12 }} tabIndex={0} role="region" aria-label={caption}>
      <table>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {head.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={Math.max(head.length, 1)}>No data</td>
            </tr>
          ) : (
            rows.map((r, i) => (
              <tr key={i}>
                {r.map((c, j) =>
                  j === 0 ? (
                    <th key={j} scope="row">
                      {c}
                    </th>
                  ) : (
                    <td key={j} className="num">
                      {c}
                    </td>
                  ),
                )}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

export function ErrorNotice({ msg }: { msg: string }) {
  return msg ? (
    <p className="notice error" role="alert">
      ⚠ {msg}
    </p>
  ) : null;
}
export function OkNotice({ msg }: { msg: string }) {
  return msg ? (
    <p className="notice" role="status">
      ✓ {msg}
    </p>
  ) : null;
}
