// Shared recharts theming so every chart matches the dark sandbox palette.

export const CHART_COLORS = {
  grid: "#1e293b",
  axis: "#64748b",
  primary: "#6366f1",
  secondary: "#22d3ee",
  good: "#34d399",
  bad: "#fb7185",
  warn: "#fbbf24",
  gold: "#facc15",
  muted: "#475569",
};

// A categorical palette for loot items / multi-series charts.
export const SERIES_PALETTE = [
  "#6366f1",
  "#22d3ee",
  "#34d399",
  "#fbbf24",
  "#fb7185",
  "#a78bfa",
  "#f472b6",
  "#38bdf8",
];

export const tooltipStyle = {
  backgroundColor: "#0f172a",
  border: "1px solid #1e293b",
  borderRadius: "0.5rem",
  color: "#e2e8f0",
  fontSize: "12px",
};

export const axisStyle = {
  fontSize: 11,
  fill: CHART_COLORS.axis,
};
