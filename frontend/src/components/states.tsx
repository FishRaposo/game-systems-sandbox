import type { ReactNode } from "react";
import { AlertCircle, Inbox, Loader2 } from "lucide-react";

/** Animated skeleton block used while a simulation is running. */
export function ChartSkeleton({ label = "Running simulation…" }: { label?: string }) {
  return (
    <div className="card animate-pulse" role="status" aria-label={label}>
      <div className="mb-4 h-4 w-1/3 rounded bg-ink-800" />
      <div className="flex h-56 items-end gap-2">
        {Array.from({ length: 12 }).map((_, i) => (
          <div
            key={i}
            className="flex-1 rounded-t bg-ink-800"
            style={{ height: `${20 + ((i * 37) % 80)}%` }}
          />
        ))}
      </div>
      <p className="mt-4 flex items-center gap-2 text-xs text-ink-500">
        <Loader2 className="h-3 w-3 animate-spin" />
        {label}
      </p>
    </div>
  );
}

export function StatGridSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="stat animate-pulse">
          <div className="h-3 w-16 rounded bg-ink-800" />
          <div className="mt-2 h-7 w-20 rounded bg-ink-800" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  icon,
}: {
  title: string;
  description?: string;
  icon?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-ink-700 bg-ink-900/40 px-6 py-12 text-center">
      <div className="mb-3 text-ink-500">{icon ?? <Inbox className="h-8 w-8" />}</div>
      <h3 className="text-sm font-semibold text-ink-200">{title}</h3>
      {description && (
        <p className="mt-1 max-w-sm text-xs text-ink-500">{description}</p>
      )}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-start gap-3 rounded-xl border border-red-900/60 bg-red-950/40 p-5 text-left"
    >
      <div className="flex items-center gap-2 text-red-300">
        <AlertCircle className="h-5 w-5" />
        <span className="text-sm font-semibold">Request failed</span>
      </div>
      <p className="text-sm text-red-300/80">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="btn-secondary text-xs">
          Retry
        </button>
      )}
    </div>
  );
}
