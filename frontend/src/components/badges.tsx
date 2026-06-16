import { FlaskConical, Info } from "lucide-react";

/** Visible indicator that the data on screen came from the demo fallback. */
export function DemoBadge({ className = "" }: { className?: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border border-amber-700/60 bg-amber-950/50 px-2.5 py-1 text-xs font-medium text-amber-300 ${className}`}
      title="The backend was unreachable — showing bundled demo results."
    >
      <FlaskConical className="h-3.5 w-3.5" />
      Demo mode
    </span>
  );
}

/** Inline notice shown after a write action while in demo mode. */
export function DemoWriteNotice() {
  return (
    <div className="flex items-start gap-2 rounded-lg border border-amber-800/50 bg-amber-950/40 p-3 text-xs text-amber-300">
      <Info className="mt-0.5 h-4 w-4 shrink-0" />
      <span>
        Demo mode — this write was not persisted. Start the backend
        (<code className="rounded bg-ink-900 px-1">uvicorn src.main:app</code>) to
        save changes for real.
      </span>
    </div>
  );
}

/** Small pill that reflects whether the last result was live or demo. */
export function SourcePill({ demo }: { demo: boolean }) {
  if (demo) return <DemoBadge />;
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-800/60 bg-emerald-950/40 px-2.5 py-1 text-xs font-medium text-emerald-300">
      <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
      Live
    </span>
  );
}
