"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { HELP_FULL } from "@/lib/helpFull";

export default function HelpArticlePage() {
  const params = useParams();
  const slug = String(params.slug || "");
  const a = HELP_FULL.find((h) => h.slug === slug);
  if (!a)
    return (
      <section>
        <h1>Article not found</h1>
        <p>No help article for “{slug}”.</p>
        <Link href="/help">← Back to Help Center</Link>
      </section>
    );
  return (
    <article aria-labelledby="h-title">
      <p className="crumb">
        <Link href="/help">Help Center</Link> · {a.module}
      </p>
      <h1 id="h-title">{a.title}</h1>
      <h2>Purpose and scope</h2>
      <p className="lead">{a.purpose}</p>

      <h2>Inputs and required parameters</h2>
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
        <table>
          <caption>{a.title}: inputs, units and defaults</caption>
          <thead>
            <tr>
              <th scope="col">Parameter</th>
              <th scope="col">Unit</th>
              <th scope="col">Default</th>
              <th scope="col">Required</th>
              <th scope="col">Meaning</th>
            </tr>
          </thead>
          <tbody>
            {a.inputs.map((i) => (
              <tr key={i.name}>
                <th scope="row">{i.name}</th>
                <td className="num">{i.unit}</td>
                <td className="num">{i.def}</td>
                <td>{i.required ? "Yes" : "Optional"}</td>
                <td style={{ textAlign: "left" }}>{i.desc}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Calculation methodology — all formulas</h2>
      {a.formulas.map((f, i) => (
        <p key={i} className="formula" tabIndex={0}>
          {f}
        </p>
      ))}

      <h2>International standards applied</h2>
      <ul>
        {a.standards.map((s) => (
          <li key={s.name}>
            <a href={s.url} target="_blank" rel="noreferrer">
              <strong>{s.name}</strong>
            </a>{" "}
            — {s.note}
          </li>
        ))}
      </ul>

      <h2>Worked example</h2>
      <p>
        <strong>Setup:</strong> {a.example.setup}
      </p>
      <ol>
        {a.example.steps.map((s, i) => (
          <li key={i}>{s}</li>
        ))}
      </ol>
      <p className="notice" role="status">
        <strong>Result:</strong> {a.example.result}
      </p>

      <h2>Interpretation guidance</h2>
      <ul>
        {a.interpretation.map((s, i) => (
          <li key={i}>{s}</li>
        ))}
      </ul>

      <h2>Known limitations and assumptions</h2>
      <ul>
        {a.limitations.map((s, i) => (
          <li key={i}>{s}</li>
        ))}
      </ul>

      <p style={{ marginTop: 18 }}>
        <Link href="/help">← All help articles</Link>
      </p>
    </article>
  );
}
