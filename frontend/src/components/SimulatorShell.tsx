"use client";

import type { ReactNode } from "react";
import { Play, RotateCcw } from "lucide-react";
import { SourcePill } from "@/components/badges";

/**
 * Two-column simulator layout: a controls panel on the left, results on the
 * right. Standardizes the run/reset buttons and the live/demo source pill so
 * every simulator page looks and behaves consistently.
 */
export function SimulatorShell({
  title,
  description,
  controls,
  results,
  onRun,
  onReset,
  loading,
  demo,
  ranOnce,
}: {
  title: string;
  description: string;
  controls: ReactNode;
  results: ReactNode;
  onRun: () => void;
  onReset?: () => void;
  loading: boolean;
  demo: boolean;
  ranOnce: boolean;
}) {
  return (
    <div className="mx-auto max-w-7xl px-6 py-8">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink-50">{title}</h1>
          <p className="mt-1 max-w-2xl text-sm text-ink-400">{description}</p>
        </div>
        {ranOnce && <SourcePill demo={demo} />}
      </header>

      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <aside className="card h-fit">
          <div className="space-y-4">{controls}</div>
          <div className="mt-6 flex gap-2">
            <button onClick={onRun} disabled={loading} className="btn-primary flex-1">
              <Play className="h-4 w-4" />
              {loading ? "Running…" : "Run simulation"}
            </button>
            {onReset && (
              <button onClick={onReset} className="btn-secondary" title="Reset to defaults">
                <RotateCcw className="h-4 w-4" />
              </button>
            )}
          </div>
        </aside>

        <section className="min-w-0 space-y-6">{results}</section>
      </div>
    </div>
  );
}
