"use client";

import { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, Minus } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "@/lib/api";
import { defaultBalance } from "@/lib/defaults";
import { useSimulation } from "@/lib/useSimulation";
import { FighterForm, NumberField, TextField } from "@/components/controls";
import { SimulatorShell } from "@/components/SimulatorShell";
import { Stat, StatGrid } from "@/components/Stat";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge } from "@/components/badges";
import { CHART_COLORS, tooltipStyle, axisStyle } from "@/lib/chartTheme";
import type { BalanceCompareRequest, BalanceComparison, BalanceSide } from "@/types";

export default function BalancePage() {
  const [req, setReq] = useState<BalanceCompareRequest>(defaultBalance);
  const sim = useSimulation<BalanceComparison>();

  const run = () => sim.run(() => apiClient.balanceCompare(req));
  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const setSide = (key: "a" | "b", patch: Partial<BalanceSide>) =>
    setReq({ ...req, [key]: { ...req[key], ...patch } });

  const controls = (
    <>
      <div className="rounded-xl border border-brand-800/40 bg-ink-900/40 p-3">
        <TextField label="Config A label" value={req.a.label} onChange={(label) => setSide("a", { label })} />
        <div className="mt-3 space-y-3">
          <FighterForm title="A · Fighter 1" fighter={req.a.f1} onChange={(f1) => setSide("a", { f1 })} />
          <FighterForm title="A · Fighter 2" fighter={req.a.f2} onChange={(f2) => setSide("a", { f2 })} accent="rose" />
        </div>
      </div>
      <div className="rounded-xl border border-cyan-800/40 bg-ink-900/40 p-3">
        <TextField label="Config B label" value={req.b.label} onChange={(label) => setSide("b", { label })} />
        <div className="mt-3 space-y-3">
          <FighterForm title="B · Fighter 1" fighter={req.b.f1} onChange={(f1) => setSide("b", { f1 })} />
          <FighterForm title="B · Fighter 2" fighter={req.b.f2} onChange={(f2) => setSide("b", { f2 })} accent="rose" />
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <NumberField label="Iterations" value={req.iterations} onChange={(iterations) => setReq({ ...req, iterations })} min={1} max={100000} step={100} />
        <NumberField label="Seed" value={req.seed ?? 0} onChange={(seed) => setReq({ ...req, seed })} />
      </div>
    </>
  );

  return (
    <SimulatorShell
      title="Balance Compare"
      description="Run the same Monte Carlo experiment for two configs under one shared seed, so the only variable is your change. Read the win-rate delta and a plain-language verdict."
      controls={controls}
      results={<Results sim={sim} req={req} />}
      onRun={run}
      onReset={() => {
        setReq(defaultBalance);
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
  sim: ReturnType<typeof useSimulation<BalanceComparison>>;
  req: BalanceCompareRequest;
}) {
  if (sim.loading) return <ChartSkeleton label="Comparing configs…" />;
  if (sim.error) return <ErrorState message={sim.error} onRetry={() => sim.run(() => apiClient.balanceCompare(req))} />;
  if (!sim.data) return <EmptyState title="No comparison yet" description="Adjust config B and run the compare." />;

  const r = sim.data;
  const delta = r.diff.winRateF1;
  const deltaPct = delta * 100;
  const DeltaIcon = Math.abs(delta) < 0.01 ? Minus : delta > 0 ? ArrowUp : ArrowDown;
  const deltaTone = Math.abs(delta) < 0.01 ? "text-ink-300" : delta > 0 ? "text-emerald-300" : "text-rose-300";

  const chartData = [
    {
      name: r.a.label,
      winRate: Number((r.a.result.winRateF1 * 100).toFixed(2)),
      avgRounds: Number(r.a.result.avgRounds.toFixed(2)),
      color: CHART_COLORS.primary,
    },
    {
      name: r.b.label,
      winRate: Number((r.b.result.winRateF1 * 100).toFixed(2)),
      avgRounds: Number(r.b.result.avgRounds.toFixed(2)),
      color: CHART_COLORS.secondary,
    },
  ];

  return (
    <>
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink-200">{r.iterations.toLocaleString()} iterations · seed {r.seed}</h3>
        {sim.demo && <DemoBadge />}
      </div>

      <div className="card">
        <div className="flex items-center gap-3">
          <DeltaIcon className={`h-8 w-8 ${deltaTone}`} />
          <div>
            <div className={`text-3xl font-bold ${deltaTone}`}>
              {deltaPct > 0 ? "+" : ""}
              {deltaPct.toFixed(2)}%
            </div>
            <div className="text-xs uppercase tracking-wide text-ink-500">f1 win-rate delta (B − A)</div>
          </div>
        </div>
        <p className="mt-3 text-sm text-ink-300">{r.verdict}</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <SideCard label={r.a.label} result={r.a.result} accent="brand" />
        <SideCard label={r.b.label} result={r.b.result} accent="cyan" />
      </div>

      <div className="card">
        <h3 className="mb-4 text-sm font-semibold text-ink-200">F1 win rate · A vs B</h3>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
            <XAxis dataKey="name" tick={axisStyle} axisLine={false} tickLine={false} />
            <YAxis tick={axisStyle} axisLine={false} tickLine={false} unit="%" />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "#1e293b55" }} formatter={(v: number) => `${v}%`} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="winRate" name="F1 win rate" radius={[4, 4, 0, 0]}>
              {chartData.map((d) => (
                <Cell key={d.name} fill={d.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <StatGrid>
        <Stat label="Δ f1 wins" value={fmtSigned(r.diff.f1Wins)} />
        <Stat label="Δ f2 wins" value={fmtSigned(r.diff.f2Wins)} />
        <Stat label="Δ draws" value={fmtSigned(r.diff.draws)} />
        <Stat label="Δ avg rounds" value={fmtSigned(r.diff.avgRounds)} />
      </StatGrid>
    </>
  );
}

function SideCard({
  label,
  result,
  accent,
}: {
  label: string;
  result: BalanceComparison["a"]["result"];
  accent: "brand" | "cyan";
}) {
  const ring = accent === "cyan" ? "border-cyan-800/50" : "border-brand-800/50";
  return (
    <div className={`rounded-xl border ${ring} bg-ink-900/50 p-5`}>
      <h4 className="mb-3 text-sm font-semibold text-ink-100">{label}</h4>
      <dl className="space-y-2 text-sm">
        <Row k="F1 win rate" v={`${(result.winRateF1 * 100).toFixed(1)}%`} />
        <Row k="F1 wins" v={result.f1Wins.toLocaleString()} />
        <Row k="F2 wins" v={result.f2Wins.toLocaleString()} />
        <Row k="Draws" v={result.draws.toLocaleString()} />
        <Row k="Avg rounds" v={result.avgRounds.toFixed(2)} />
      </dl>
    </div>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex items-center justify-between border-b border-ink-800/60 pb-1.5 last:border-0">
      <dt className="text-ink-400">{k}</dt>
      <dd className="font-mono text-ink-100">{v}</dd>
    </div>
  );
}

function fmtSigned(n: number): string {
  return `${n > 0 ? "+" : ""}${n.toLocaleString()}`;
}
