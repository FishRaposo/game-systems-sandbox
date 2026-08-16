"use client";

import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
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
import { defaultLoot } from "@/lib/defaults";
import { useSimulation } from "@/lib/useSimulation";
import { NumberField } from "@/components/controls";
import { SimulatorShell } from "@/components/SimulatorShell";
import { Stat, StatGrid } from "@/components/Stat";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge } from "@/components/badges";
import { CHART_COLORS, SERIES_PALETTE, tooltipStyle, axisStyle } from "@/lib/chartTheme";
import type { LootItem, LootRequest, LootResult } from "@/types";

export default function LootPage() {
  const [req, setReq] = useState<LootRequest>(defaultLoot);
  const sim = useSimulation<LootResult>();

  const run = () => sim.run(() => apiClient.loot(req));
  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const totalChance = req.table.reduce((s, i) => s + (i.chance || 0), 0);

  const setItem = (idx: number, patch: Partial<LootItem>) =>
    setReq({
      ...req,
      table: req.table.map((it, i) => (i === idx ? { ...it, ...patch } : it)),
    });

  const controls = (
    <>
      <div className="space-y-2">
        <span className="field-label">Drop table</span>
        {req.table.map((item, idx) => (
          <div key={idx} className="flex items-center gap-2">
            <input
              className="field-input flex-1"
              value={item.id}
              onChange={(e) => setItem(idx, { id: e.target.value })}
              aria-label={`Item ${idx + 1} id`}
            />
            <input
              type="number"
              className="field-input w-24"
              value={item.chance}
              min={0}
              max={1}
              step={0.01}
              onChange={(e) => setItem(idx, { chance: Number(e.target.value) })}
              aria-label={`Item ${idx + 1} chance`}
            />
            <button
              className="rounded-lg border border-ink-700 p-2 text-ink-400 hover:bg-ink-800 hover:text-rose-400"
              onClick={() => setReq({ ...req, table: req.table.filter((_, i) => i !== idx) })}
              aria-label={`Remove item ${idx + 1}`}
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        ))}
        <button
          className="btn-secondary w-full text-xs"
          onClick={() => setReq({ ...req, table: [...req.table, { id: `item_${req.table.length + 1}`, chance: 0.05 }] })}
        >
          <Plus className="h-4 w-4" /> Add item
        </button>
        <p
          className={`text-xs ${totalChance > 1 ? "text-rose-400" : "text-ink-500"}`}
        >
          Total chance: {(totalChance * 100).toFixed(1)}%
          {totalChance < 1 && ` · ${((1 - totalChance) * 100).toFixed(1)}% no-drop gap`}
          {totalChance > 1 && " · exceeds 100% (later items unreachable)"}
        </p>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <NumberField
          label="Rolls"
          value={req.rolls}
          onChange={(rolls) => setReq({ ...req, rolls })}
          min={1}
          max={1000000}
          step={100}
        />
        <NumberField label="Seed" value={req.seed ?? 0} onChange={(seed) => setReq({ ...req, seed })} />
      </div>
    </>
  );

  return (
    <SimulatorShell
      title="Loot Table"
      description="Roll a weighted drop table thousands of times and compare the observed empirical rate against each item's intended chance. The __none__ bucket captures the no-drop gap. Demo mode executes at most 200,000 rolls per request."
      controls={controls}
      results={<Results sim={sim} req={req} />}
      onRun={run}
      onReset={() => {
        setReq(defaultLoot);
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
  sim: ReturnType<typeof useSimulation<LootResult>>;
  req: LootRequest;
}) {
  if (sim.loading) return <ChartSkeleton label={`Rolling ${req.rolls.toLocaleString()} times…`} />;
  if (sim.error)
    return <ErrorState message={sim.error} onRetry={() => sim.run(() => apiClient.loot(req))} />;
  if (!sim.data?.distribution)
    return <EmptyState title="No rolls yet" description="Build a table and run the simulation." />;

  const dist = sim.data.distribution;
  const intended: Record<string, number> = {};
  for (const it of req.table) intended[it.id] = it.chance;

  const rows = Object.entries(dist.rates)
    .map(([id, observed]) => ({
      id: id === "__none__" ? "(no drop)" : id,
      observed: Number((observed * 100).toFixed(2)),
      intended:
        id === "__none__"
          ? Number(((1 - Object.values(intended).reduce((s, v) => s + v, 0)) * 100).toFixed(2))
          : Number(((intended[id] ?? 0) * 100).toFixed(2)),
      count: dist.counts[id] ?? 0,
    }))
    .sort((a, b) => b.observed - a.observed);

  const topItem = rows.find((r) => r.id !== "(no drop)");
  const noDrop = rows.find((r) => r.id === "(no drop)");

  return (
    <>
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink-200">
          {dist.rolls.toLocaleString()} rolls · seed {dist.seed}
        </h3>
        {sim.demo && <DemoBadge />}
      </div>

      <StatGrid>
        <Stat label="Distinct drops" value={Object.keys(dist.counts).filter((k) => k !== "__none__").length} />
        <Stat label="Most common" value={topItem?.id ?? "—"} />
        <Stat label="No-drop rate" value={`${(noDrop?.observed ?? 0).toFixed(1)}%`} tone="warn" />
        <Stat label="Total rolls" value={dist.rolls.toLocaleString()} />
      </StatGrid>

      <div className="card">
        <h3 className="mb-4 text-sm font-semibold text-ink-200">Observed vs. intended drop rate</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={rows} layout="vertical" margin={{ left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
            <XAxis type="number" tick={axisStyle} axisLine={false} tickLine={false} unit="%" />
            <YAxis dataKey="id" type="category" tick={axisStyle} axisLine={false} tickLine={false} width={90} />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "#1e293b55" }} formatter={(v: number) => `${v}%`} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="intended" name="Intended" fill={CHART_COLORS.muted} radius={[0, 3, 3, 0]} />
            <Bar dataKey="observed" name="Observed" radius={[0, 3, 3, 0]}>
              {rows.map((row, i) => (
                <Cell key={row.id} fill={SERIES_PALETTE[i % SERIES_PALETTE.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card overflow-hidden">
        <h3 className="mb-3 text-sm font-semibold text-ink-200">Raw counts</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-ink-800 text-left text-xs uppercase text-ink-500">
              <th className="pb-2">Item</th>
              <th className="pb-2 text-right">Count</th>
              <th className="pb-2 text-right">Observed</th>
              <th className="pb-2 text-right">Intended</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-b border-ink-900 last:border-0">
                <td className="py-2 font-mono text-ink-200">{row.id}</td>
                <td className="py-2 text-right text-ink-300">{row.count.toLocaleString()}</td>
                <td className="py-2 text-right text-brand-300">{row.observed}%</td>
                <td className="py-2 text-right text-ink-500">{row.intended}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
