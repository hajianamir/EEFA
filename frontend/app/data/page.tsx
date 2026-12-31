"use client";
import { useEffect, useState } from "react";
import { postJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES } from "@/lib/techMeta";
import { ErrorNotice, ModuleShell, NumField } from "@/components/ui";

export default function DataPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [lat, setLat] = useState(52.3702);
  const [lon, setLon] = useState(4.8952);
  const [name, setName] = useState("EEFA demo site — Amsterdam");
  const [r, setR] = useState<any>(null);
  const [err, setErr] = useState("");
  const resource = technology.includes("wind")
    ? "wind"
    : technology.includes("solar") || technology === "csp"
      ? "solar"
      : technology === "hydro"
        ? "hydro"
        : "mixed";
  async function run() {
    setErr("");
    try {
      setR(await postJSON("/api/gis", { name, lat, lon, resource }));
    } catch (e: any) {
      setErr(String(e.message || e));
    }
  }
  /* eslint-disable react-hooks/set-state-in-effect, react-hooks/exhaustive-deps -- fetch-on-trigger effect: run() is re-created each render and reads latest state via closure; synchronous err/busy reset before fetch is intentional (bounded trigger deps) */
  useEffect(() => {
    run();
  }, [lat, lon, technology]);
  /* eslint-enable react-hooks/set-state-in-effect, react-hooks/exhaustive-deps */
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
