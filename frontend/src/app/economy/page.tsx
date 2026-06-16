"use client";

import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "@/lib/api";
import { defaultEconomy } from "@/lib/defaults";
import { useSimulation } from "@/lib/useSimulation";
import { NumberField, Slider } from "@/components/controls";
import { SimulatorShell } from "@/components/SimulatorShell";
import { Stat, StatGrid } from "@/components/Stat";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge } from "@/components/badges";
import { CHART_COLORS, tooltipStyle, axisStyle } from "@/lib/chartTheme";
import type { EconomyConfig, EconomyRequest, EconomyResult } from "@/types";

export default function EconomyPage() {
  const [req, setReq] = useState<EconomyRequest>(defaultEconomy);
  const sim = useSimulation<EconomyResult>();

  const run = () => sim.run(() => apiClient.economy(req));
  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const setCfg = (patch: Partial<EconomyConfig>) =>
    setReq({ ...req, config: { ...req.config, ...patch } });

  const controls = (
    <>
      <div className="grid grid-cols-2 gap-2">
        <NumberField label="Players" value={req.config.players} onChange={(players) => setCfg({ players })} min={1} />
        <NumberField label="Starting gold" value={req.config.startingGold} onChange={(startingGold) => setCfg({ startingGold })} min={0} />
      </div>
      <div className="grid grid-cols-2 gap-2">
        <NumberField label="Gold / round" value={req.config.goldPerRound} onChange={(goldPerRound) => setCfg({ goldPerRound })} min={0} />
        <NumberField label="Flat sink / round" value={req.config.flatSinkPerRound} onChange={(flatSinkPerRound) => setCfg({ flatSinkPerRound })} min={0} />
      </div>
      <Slider
        label="Tax rate (wealth sink)"
        value={req.config.taxRate}
        onChange={(taxRate) => setCfg({ taxRate })}
        min={0}
        max={0.2}
        step={0.005}
        format={(v) => `${(v * 100).toFixed(1)}%`}
      />
      <Slider
        label="Volatility"
        value={req.config.volatility ?? 0}
        onChange={(volatility) => setCfg({ volatility })}
        min={0}
        max={0.5}
        step={0.01}
        format={(v) => `${(v * 100).toFixed(0)}%`}
      />
      <div className="grid grid-cols-2 gap-2">
        <NumberField label="Goods supply" value={req.config.goodsSupply ?? 10000} onChange={(goodsSupply) => setCfg({ goodsSupply })} min={1} />
        <NumberField label="Rounds" value={req.rounds} onChange={(rounds) => setReq({ ...req, rounds })} min={1} max={10000} />
      </div>
      <NumberField label="Seed" value={req.seed ?? 0} onChange={(seed) => setReq({ ...req, seed })} />
    </>
  );

  return (
    <SimulatorShell
      title="Virtual Economy"
      description="Model gold sources vs. sinks across rounds. When minting outpaces sinks the money supply grows faster than goods and the price index inflates — the classic MMO mudflation problem."
      controls={controls}
      results={<Results sim={sim} req={req} />}
      onRun={run}
      onReset={() => {
        setReq(defaultEconomy);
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
  sim: ReturnType<typeof useSimulation<EconomyResult>>;
  req: EconomyRequest;
}) {
  if (sim.loading) return <ChartSkeleton label={`Simulating ${req.rounds} rounds…`} />;
  if (sim.error) return <ErrorState message={sim.error} onRetry={() => sim.run(() => apiClient.economy(req))} />;
  if (!sim.data) return <EmptyState title="No run yet" description="Tune the sources and sinks, then run." />;

  const r = sim.data;
  const inflating = r.totalInflation > 0.05;
  const flow = r.rounds.map((d) => ({ round: d.round, minted: d.minted, burned: d.burned }));

  return (
    <>
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink-200">{r.rounds.length} rounds · seed {r.seed}</h3>
        {sim.demo && <DemoBadge />}
      </div>

      <StatGrid>
        <Stat
          label="Total inflation"
          value={`${(r.totalInflation * 100).toFixed(1)}%`}
          tone={inflating ? "bad" : r.totalInflation < -0.05 ? "good" : "default"}
        />
        <Stat label="Final price index" value={r.finalPriceIndex.toFixed(3)} />
        <Stat label="Final money supply" value={r.finalMoneySupply.toLocaleString()} />
        <Stat
          label="Net flow"
          value={r.netFlow.toLocaleString()}
          tone={r.netFlow > 0 ? "warn" : "good"}
          hint={r.netFlow > 0 ? "inflationary" : "deflationary"}
        />
      </StatGrid>

      <div className="card">
        <h3 className="mb-4 text-sm font-semibold text-ink-200">Price index over time</h3>
        <ResponsiveContainer width="100%" height={260}>
          <AreaChart data={r.rounds}>
            <defs>
              <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={inflating ? CHART_COLORS.bad : CHART_COLORS.good} stopOpacity={0.4} />
                <stop offset="100%" stopColor={inflating ? CHART_COLORS.bad : CHART_COLORS.good} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
            <XAxis dataKey="round" tick={axisStyle} axisLine={false} tickLine={false} />
            <YAxis tick={axisStyle} axisLine={false} tickLine={false} width={48} />
            <Tooltip contentStyle={tooltipStyle} />
            <Area
              type="monotone"
              dataKey="priceIndex"
              stroke={inflating ? CHART_COLORS.bad : CHART_COLORS.good}
              strokeWidth={2}
              fill="url(#priceFill)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="card">
          <h3 className="mb-4 text-sm font-semibold text-ink-200">Average wealth per player</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={r.rounds}>
              <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
              <XAxis dataKey="round" tick={axisStyle} axisLine={false} tickLine={false} />
              <YAxis tick={axisStyle} axisLine={false} tickLine={false} width={48} />
              <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => v.toLocaleString()} />
              <Line type="monotone" dataKey="avgWealth" stroke={CHART_COLORS.gold} strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 className="mb-4 text-sm font-semibold text-ink-200">Minted vs. burned</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={flow}>
              <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} />
              <XAxis dataKey="round" tick={axisStyle} axisLine={false} tickLine={false} />
              <YAxis tick={axisStyle} axisLine={false} tickLine={false} width={48} />
              <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => v.toLocaleString()} />
              <Line type="monotone" dataKey="minted" name="Minted" stroke={CHART_COLORS.good} strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="burned" name="Burned" stroke={CHART_COLORS.bad} strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  );
}
