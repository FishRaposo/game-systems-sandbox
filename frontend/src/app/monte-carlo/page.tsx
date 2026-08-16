"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  PieChart,
  Pie,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "@/lib/api";
import { defaultMonteCarlo } from "@/lib/defaults";
import { useSimulation } from "@/lib/useSimulation";
import { FighterForm, NumberField } from "@/components/controls";
import { SimulatorShell } from "@/components/SimulatorShell";
import { Stat, StatGrid } from "@/components/Stat";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge } from "@/components/badges";
import { CHART_COLORS, tooltipStyle, axisStyle } from "@/lib/chartTheme";
import type { MonteCarloRequest, MonteCarloResult } from "@/types";

export default function MonteCarloPage() {
  const [req, setReq] = useState<MonteCarloRequest>(defaultMonteCarlo);
  const sim = useSimulation<MonteCarloResult>();

  const run = () => sim.run(() => apiClient.monteCarlo(req));
  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const controls = (
    <>
      <FighterForm title="Fighter 1" fighter={req.f1} onChange={(f1) => setReq({ ...req, f1 })} />
      <FighterForm title="Fighter 2" fighter={req.f2} onChange={(f2) => setReq({ ...req, f2 })} accent="rose" />
      <div className="grid grid-cols-2 gap-2">
        <NumberField
          label="Iterations"
          value={req.iterations}
          onChange={(iterations) => setReq({ ...req, iterations })}
          min={1}
          max={100000}
          step={100}
        />
        <NumberField label="Seed" value={req.seed ?? 0} onChange={(seed) => setReq({ ...req, seed })} />
      </div>
    </>
  );

  return (
    <SimulatorShell
      title="Monte Carlo Battle"
      description="Run thousands of full fights between two fighters under one seed and read the aggregate win-rate, draw count, and average fight length. Demo mode executes at most 5,000 fights per request."
      controls={controls}
      results={<Results sim={sim} req={req} />}
      onRun={run}
      onReset={() => {
        setReq(defaultMonteCarlo);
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
  sim: ReturnType<typeof useSimulation<MonteCarloResult>>;
  req: MonteCarloRequest;
}) {
  if (sim.loading) return <ChartSkeleton label={`Running ${req.iterations.toLocaleString()} fights…`} />;
  if (sim.error)
    return <ErrorState message={sim.error} onRetry={() => sim.run(() => apiClient.monteCarlo(req))} />;
  if (!sim.data)
    return <EmptyState title="No simulation yet" description="Configure both fighters and run." />;

  const r = sim.data;
  const winRate = r.win_rate_f1 * 100;
  const outcomeData = [
    { name: req.f1.name || "Fighter 1", value: r.f1_wins, color: CHART_COLORS.primary },
    { name: req.f2.name || "Fighter 2", value: r.f2_wins, color: CHART_COLORS.bad },
    { name: "Draws", value: r.draws, color: CHART_COLORS.muted },
  ];

  return (
    <>
      <div className="card">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-ink-200">Win rate (decided fights)</h3>
          {sim.demo && <DemoBadge />}
        </div>
        <div className="mb-2 flex items-center justify-between text-xs text-ink-400">
          <span className="text-brand-300">{req.f1.name}</span>
          <span className="text-rose-300">{req.f2.name}</span>
        </div>
        <div className="flex h-6 overflow-hidden rounded-full bg-ink-800">
          <div
            className="flex items-center justify-end bg-brand-500 pr-2 text-[11px] font-semibold text-ink-950"
            style={{ width: `${winRate}%` }}
          >
            {winRate >= 12 ? `${winRate.toFixed(1)}%` : ""}
          </div>
          <div
            className="flex items-center bg-rose-500 pl-2 text-[11px] font-semibold text-ink-950"
            style={{ width: `${100 - winRate}%` }}
          >
            {100 - winRate >= 12 ? `${(100 - winRate).toFixed(1)}%` : ""}
          </div>
        </div>
      </div>

      <StatGrid>
        <Stat label={`${req.f1.name} wins`} value={r.f1_wins.toLocaleString()} tone="good" />
        <Stat label={`${req.f2.name} wins`} value={r.f2_wins.toLocaleString()} tone="bad" />
        <Stat label="Draws" value={r.draws.toLocaleString()} />
        <Stat label="Avg rounds" value={r.avg_rounds.toFixed(1)} />
      </StatGrid>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="card">
          <h3 className="mb-4 text-sm font-semibold text-ink-200">Outcome distribution</h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={outcomeData}>
              <XAxis dataKey="name" tick={axisStyle} axisLine={false} tickLine={false} />
              <YAxis tick={axisStyle} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "#1e293b55" }} />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {outcomeData.map((d) => (
                  <Cell key={d.name} fill={d.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 className="mb-4 text-sm font-semibold text-ink-200">Share of all fights</h3>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie
                data={outcomeData}
                dataKey="value"
                nameKey="name"
                innerRadius={50}
                outerRadius={85}
                paddingAngle={2}
              >
                {outcomeData.map((d) => (
                  <Cell key={d.name} fill={d.color} />
                ))}
              </Pie>
              <Tooltip contentStyle={tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
          <p className="mt-2 text-center text-xs text-ink-500">
            {r.iterations.toLocaleString()} fights · seed {r.seed}
          </p>
        </div>
      </div>
    </>
  );
}
