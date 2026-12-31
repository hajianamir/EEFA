"use client";
import dynamic from "next/dynamic";
import type { CSSProperties, ComponentType } from "react";

/** Plotly chart wrapper (Phase C, D23: Plotly replaces Recharts).
    Loaded client-only (Plotly accesses window). Every chart carries a
    text alternative via role="img" + aria-label (WCAG 1.1.1), and layout
    text describes axes/units so the chart is understandable without color. */
interface PlotProps {
  data: unknown[];
  layout?: Record<string, unknown>;
  config?: Record<string, unknown>;
  useResizeHandler?: boolean;
  style?: CSSProperties;
}

const Plot = dynamic(() => import("react-plotly.js"), { ssr: false }) as unknown as ComponentType<PlotProps>;

export interface ChartProps {
  data: unknown[];
  layout?: Record<string, unknown>;
  ariaLabel: string;
  height?: number;
  className?: string;
}

export function Chart({ data, layout = {}, ariaLabel, height = 260, className }: ChartProps) {
  return (
    <div role="img" aria-label={ariaLabel} className={className}>
      <Plot
        data={data}
        layout={{
          autosize: true,
          height,
          margin: { l: 56, r: 16, t: 28, b: 44 },
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          font: { size: 12 },
          hovermode: "closest",
          ...layout,
        }}
        config={{ displaylogo: false, responsive: true, scrollZoom: false, staticPlot: true }}
        useResizeHandler
        style={{ width: "100%" }}
      />
    </div>
  );
}
