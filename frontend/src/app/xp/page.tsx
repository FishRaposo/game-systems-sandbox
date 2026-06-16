"use client";

import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "@/lib/api";
import { defaultXp } from "@/lib/defaults";
import { useSimulation } from "@/lib/useSimulation";
import { NumberField, Slider } from "@/components/controls";
import { SimulatorShell } from "@/components/SimulatorShell";
import { Stat, StatGrid } from "@/components/Stat";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge } from "@/components/badges";
import { CHART_COLORS, tooltipStyle, axisStyle } from "@/lib/chartTheme";
import type { XpRequest, XpResult } from "@/types";

export default function XpPage() {
  const [req, setReq] = useState<XpRequest>(defaultXp);
  const sim = useSimulation<XpResult>();

  const run = () => sim.run(() => apiClient.xp(req));
  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const controls = (
    <>
      <NumberField label="Level (single lookup)" value={req.level} onChange={(level) => setReq({ ...req, level })} min={1} />
      <Slider
        label="Base XP"
        value={req.base ?? 100}
        onChange={(base) => setReq({ ...req, base })}
        min={10}
        max={500}
        step={10}
        format={(v) => v.toFixed(0)}
      />
      <Slider
        label="Exponent"
        value={req.exponent ?? 1.5}
        onChange={(exponent) => setReq({ ...req, exponent })}
        min={1}
        max={3}
        step={0.05}
        format={(v) => v.toFixed(2)}
      />
      <NumberField
        label="Max level (curve)"
        value={req.max_level ?? 50}
        onChange={(max_level) => setReq({ ...req, max_level })}
        min={2}
        max={1000}
      />
    </>
  );

  return (
    <SimulatorShell
      title="XP Progression Curve"
      description="Threshold XP follows base × level^exponent. Plot the full curve to eyeball pacing — the per-level delta is the cost to climb each level."
      controls={controls}
      results={<Results sim={sim} req={req} />}
      onRun={run}
      onReset={() => {
        setReq(defaultXp);
        sim.reset();
      }}
      loading={sim.loading}
      demo={sim.demo}
      ranOnce={sim.ranOnce}
    />
  );
}

function Results({
  sim,
  req,
}: {
  sim: ReturnType<typeof useSimulation<XpResult>>;
  req: XpRequest;
}) {
  if (sim.loading) return <ChartSkeleton label="Building curve…" />;
  if (sim.error) return <ErrorState message={sim.error} onRetry={() => sim.run(() => apiClient.xp(req))} />;
  if (!sim.data) return <EmptyState title="No curve yet" description="Set a base, exponent, and max level." />;

  const r = sim.data;
  const curve = r.curve ?? [];
  const totalXp = curve.reduce((s, p) => s + p.delta, 0);
  const maxPoint = curve[curve.length - 1];

  return (
    <>
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink-200">
          {req.base ?? 100} × level^{req.exponent ?? 1.5}
        </h3>
        {sim.demo && <DemoBadge />}
      </div>

      <StatGrid>
        <Stat label={`Level ${r.level} threshold`} value={r.threshold.toLocaleString()} />
        <Stat label={`Level ${maxPoint?.level ?? "—"} threshold`} value={maxPoint ? maxPoint.threshold.toLocaleString() : "—"} />
        <Stat label="Total XP to max" value={totalXp.toLocaleString()} hint="sum of all deltas" />
        <Stat label="Levels charted" value={curve.length} />
      </StatGrid>

      {curve.length === 0 ? (
        <EmptyState title="No curve returned" description="Provide a max level to render the curve chart." />
      ) : (
        <>
          <div className="card">
            <h3 className="mb-4 text-sm font-semibold text-ink-200">Cumulative XP threshold</h3>
            <ResponsiveContainer width="100%" height={280}>
              <AreaChart data={curve}>
                <defs>
                  <linearGradient id="xpFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={CHART_COLORS.primary} stopOpacity={0.4} />
                    <stop offset="100%" stopColor={CHART_COLORS.primary} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
                <XAxis dataKey="level" tick={axisStyle} axisLine={false} tickLine={false} />
                <YAxis tick={axisStyle} axisLine={false} tickLine={false} width={56} />
                <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => v.toLocaleString()} />
                <Area
                  type="monotone"
                  dataKey="threshold"
                  stroke={CHART_COLORS.primary}
                  strokeWidth={2}
                  fill="url(#xpFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="card">
            <h3 className="mb-4 text-sm font-semibold text-ink-200">Per-level cost (delta)</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={curve}>
                <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
                <XAxis dataKey="level" tick={axisStyle} axisLine={false} tickLine={false} />
                <YAxis tick={axisStyle} axisLine={false} tickLine={false} width={56} />
                <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => v.toLocaleString()} />
                <Bar dataKey="delta" fill={CHART_COLORS.secondary} radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </>
  );
}
