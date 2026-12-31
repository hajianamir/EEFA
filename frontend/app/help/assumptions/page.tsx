"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { getJSON } from "@/lib/api";
import { ErrorNotice } from "@/components/ui";

interface Citation {
  standard?: string;
  edition?: string;
  locator?: string;
  retrieved?: string;
  verification_status?: string;
}

interface AssumptionsResponse {
  version?: string;
  technologies?: Record<string, { name?: string; source?: string; capex_kw?: number; cf?: number; life?: number; citation?: Citation }>;
}

/** Assumptions & citations registry (D29/D30): every technology default with
    its structured citation, served by GET /api/assumptions from the parity-
    tested ASSUMPTIONS registry (docs/STANDARDS.md, assumptions.yaml). */
export default function AssumptionsRegistryPage() {
  const [data, setData] = useState<AssumptionsResponse | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    getJSON("/api/assumptions")
      .then((d) => setData(d as AssumptionsResponse))
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : String(e)));
  }, []);
  const techs = Object.entries(data?.technologies ?? {}).sort(([a], [b]) => a.localeCompare(b));
  return (
    <section aria-labelledby="assump-h">
      <p className="crumb">
        EEFA · <Link href="/help">Help Center</Link>
      </p>
      <h1 id="assump-h">Assumptions &amp; citations registry</h1>
      <p className="lead">
        Every technology default used by the calculation engine, with the standard, edition, locator and retrieval date behind it. Registry version:{" "}
        <strong>{data?.version ?? "…"}</strong>. The same registry (docs/assumptions/assumptions.yaml) is parity-tested against the code on every gate run.
      </p>
      <ErrorNotice msg={err} />
      {data && (
        <div className="tablewrap" style={{ marginTop: 12 }} tabIndex={0} role="region" aria-label="Technology assumptions registry table">
          <table>
            <caption>EEFA assumptions registry — {techs.length} technologies</caption>
            <thead>
              <tr>
                <th scope="col">Technology</th>
                <th scope="col">CAPEX (USD/kW)</th>
                <th scope="col">Capacity factor</th>
                <th scope="col">Life (years)</th>
                <th scope="col">Citation</th>
              </tr>
            </thead>
            <tbody>
              {techs.map(([key, t]) => (
                <tr key={key}>
                  <th scope="row">
                    {t.name ?? key} <span className="hint">({key})</span>
                  </th>
                  <td className="num">{t.capex_kw}</td>
                  <td className="num">{t.cf}</td>
                  <td className="num">{t.life}</td>
                  <td>
                    {t.citation?.standard ? (
                      <>
                        <strong>{t.citation.standard}</strong> — {t.citation.edition} (retrieved {t.citation.retrieved}; status {t.citation.verification_status}
                        ). {t.citation.locator}
                      </>
                    ) : (
                      (t.source ?? "—")
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
