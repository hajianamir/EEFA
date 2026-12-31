"use client";
import { useEffect, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { GisResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES } from "@/lib/techMeta";
import { ErrorNotice, ModuleShell, NumField } from "@/components/ui";

export default function DataPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [lat, setLat] = useState(52.3702);
  const [lon, setLon] = useState(4.8952);
  const [name, setName] = useState("EEFA demo site — Amsterdam");
  const [r, setR] = useState<GisResult | null>(null);
  const [err, setErr] = useState("");
  const resource = technology.includes("wind")
    ? "wind"
    : technology.includes("solar") || technology === "csp"
      ? "solar"
      : technology === "hydro"
        ? "hydro"
        : "mixed";
  // Button-triggered regenerate: clearing the error synchronously in the
  // event handler is the sanctioned pattern (no effect involved).
  async function run() {
    setErr("");
    try {
      setR(await postJSON<GisResult>("/api/gis", { name, lat, lon, resource }));
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  // Fetch-on-coordinates/tech-change: error cleared during render when the
  // trigger key changes (render-phase adjustment); state set only in promise
  // continuations, stale responses dropped via `cancelled` (F10 restructure).
  const triggerKey = `${lat}|${lon}|${technology}`;
  const [prevTriggerKey, setPrevTriggerKey] = useState(triggerKey);
  if (prevTriggerKey !== triggerKey) {
    setPrevTriggerKey(triggerKey);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<GisResult>("/api/gis", { name, lat, lon, resource })
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- triggers are lat/lon/technology only; name/resource are read at fetch time (the button refetches on demand with current values)
  }, [lat, lon, technology]);
  const d = 0.08;
  const bbox = `${lon - d},${lat - d * 0.7},${lon + d},${lat + d * 0.7}`;
  return (
    <ModuleShell
      title="Real-Data Connectors & GIS"
      moduleCode="5.15 / 5.16"
      helpSlug="data"
      purpose={`Site-specific resource data for ${tech.label}: NASA POWER and PVGIS API endpoints for your coordinates, plus a GeoJSON site/resource-zone feature and a live OpenStreetMap preview. Use these irradiation/wind values in the technology parameters of each module.`}
      standards={["NASA POWER API", "PVGIS v5.2 API", "GeoJSON (RFC 7946)"]}
    >
      <ErrorNotice msg={err} />
      <div className="card">
        <div className="grid inputs">
          <label className="field">
            Site name
            <input value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <NumField label="Latitude" unit="°N" value={lat} onChange={setLat} step={0.0001} />
          <NumField label="Longitude" unit="°E" value={lon} onChange={setLon} step={0.0001} />
        </div>
        <div className="btnrow">
          <button onClick={run}>Regenerate connectors &amp; GeoJSON</button>
        </div>
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>Site map (OpenStreetMap)</h3>
        <iframe
          title={`Map centred on ${name} at latitude ${lat}, longitude ${lon}`}
          width="100%"
          height={340}
          style={{ border: "1px solid var(--line)", borderRadius: 10 }}
          src={`https://www.openstreetmap.org/export/embed.html?bbox=${encodeURIComponent(bbox)}&layer=mapnik&marker=${lat}%2C${lon}`}
          loading="lazy"
        />
        <p className="hint">Resource zone for {resource} is drawn in the GeoJSON below; import it into GIS tools (QGIS etc.) with transmission features.</p>
      </div>
      {r && (
        <div className="card" style={{ marginTop: 12 }}>
          <h3 style={{ marginTop: 0 }}>Connector endpoints</h3>
          <p className="hint">NASA POWER (irradiation, wind, temperature):</p>
          <p className="formula" tabIndex={0}>
            <a href={r.connectors.nasa_power} target="_blank" rel="noreferrer">
              {r.connectors.nasa_power}
            </a>
          </p>
          <p className="hint">PVGIS PV calculator (yield estimate for PV sites):</p>
          <p className="formula" tabIndex={0}>
            <a href={r.connectors.pvgis} target="_blank" rel="noreferrer">
              {r.connectors.pvgis}
            </a>
          </p>
          <details>
            <summary>GeoJSON feature ({resource} resource zone)</summary>
            <pre style={{ overflowX: "auto", fontSize: 12 }}>{JSON.stringify(r.geojson, null, 1)}</pre>
          </details>
          <p className="hint">
            Time-series management: fetch daily/hourly series from these APIs, version each pull (date-stamp the dataset), and record gaps filled — the
            Forecasting module accepts the cleaned series. No credentials are required for these public endpoints.
          </p>
        </div>
      )}
    </ModuleShell>
  );
}
