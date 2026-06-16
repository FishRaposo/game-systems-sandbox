"use client";

import { useEffect, useState } from "react";
import { Sparkles, Shield, Zap } from "lucide-react";
import { apiClient } from "@/lib/api";
import { defaultCombat } from "@/lib/defaults";
import { useSimulation } from "@/lib/useSimulation";
import { FighterForm, NumberField } from "@/components/controls";
import { SimulatorShell } from "@/components/SimulatorShell";
import { Stat, StatGrid } from "@/components/Stat";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge } from "@/components/badges";
import type { CombatRequest, CombatResult } from "@/types";

export default function CombatPage() {
  const [req, setReq] = useState<CombatRequest>(defaultCombat);
  const sim = useSimulation<CombatResult>();

  const run = () => sim.run(() => apiClient.combat(req));
  // Run once on mount so the page is never empty on first visit.
  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const controls = (
    <>
      <FighterForm
        title="Attacker"
        fighter={req.attacker}
        onChange={(attacker) => setReq({ ...req, attacker })}
      />
      <FighterForm
        title="Defender"
        fighter={req.defender}
        onChange={(defender) => setReq({ ...req, defender })}
        accent="rose"
      />
      <NumberField
        label="Seed"
        value={req.seed ?? 0}
        onChange={(seed) => setReq({ ...req, seed })}
      />
    </>
  );

  return (
    <SimulatorShell
      title="Combat Round"
      description="Resolve a single attack from attacker → defender. Dodge is checked first, then a crit roll, then damage = max(1, attack − defense), doubled on a crit."
      controls={controls}
      results={<Results sim={sim} req={req} />}
      onRun={run}
      onReset={() => {
        setReq(defaultCombat);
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
  sim: ReturnType<typeof useSimulation<CombatResult>>;
  req: CombatRequest;
}) {
  if (sim.loading) return <ChartSkeleton label="Resolving round…" />;
  if (sim.error) return <ErrorState message={sim.error} onRetry={() => sim.run(() => apiClient.combat(req))} />;
  if (!sim.data)
    return (
      <EmptyState
        title="No round resolved yet"
        description="Tune the fighters and press Run simulation."
      />
    );

  const d = sim.data.detail;
  const dmgPct =
    req.defender.hp > 0
      ? Math.min(100, (d.damage / req.defender.hp) * 100)
      : 0;

  return (
    <>
      <div className="card">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-ink-200">Outcome</h3>
          {sim.demo && <DemoBadge />}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {d.dodged ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-800/60 bg-cyan-950/40 px-3 py-1 text-sm font-medium text-cyan-300">
              <Shield className="h-4 w-4" /> Dodged
            </span>
          ) : d.crit ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-700/60 bg-amber-950/40 px-3 py-1 text-sm font-medium text-amber-300">
              <Sparkles className="h-4 w-4" /> Critical hit
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-brand-700/60 bg-brand-950/40 px-3 py-1 text-sm font-medium text-brand-200">
              <Zap className="h-4 w-4" /> Hit
            </span>
          )}
        </div>
        <p className="mt-3 font-mono text-sm text-ink-300">{sim.data.result}</p>
      </div>

      <StatGrid>
        <Stat label="Damage" value={d.damage} tone={d.damage > 0 ? "bad" : "default"} />
        <Stat label="Defender HP left" value={d.defenderHp} />
        <Stat label="Crit" value={d.crit ? "Yes" : "No"} tone={d.crit ? "warn" : "default"} />
        <Stat label="Seed" value={sim.data.seed} />
      </StatGrid>

      <div className="card">
        <h3 className="mb-3 text-sm font-semibold text-ink-200">
          {d.defender} health bar
        </h3>
        <div className="h-5 w-full overflow-hidden rounded-full bg-ink-800">
          <div
            className="h-full rounded-full bg-gradient-to-r from-rose-500 to-rose-400 transition-all"
            style={{
              width: `${req.defender.hp > 0 ? Math.max(0, (d.defenderHp / req.defender.hp) * 100) : 0}%`,
            }}
          />
        </div>
        <p className="mt-2 text-xs text-ink-500">
          This single hit removed {dmgPct.toFixed(1)}% of {d.defender}&apos;s starting HP.
        </p>
      </div>
    </>
  );
}
