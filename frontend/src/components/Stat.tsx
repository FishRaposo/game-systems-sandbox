import type { ReactNode } from "react";

export function Stat({
  label,
  value,
  hint,
  tone = "default",
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: "default" | "good" | "bad" | "warn";
}) {
  const valueTone = {
    default: "text-ink-50",
    good: "text-emerald-300",
    bad: "text-rose-300",
    warn: "text-amber-300",
  }[tone];
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className={`mt-1 text-2xl font-semibold ${valueTone}`}>{value}</div>
      {hint && <div className="mt-1 text-xs text-ink-500">{hint}</div>}
    </div>
  );
}

export function StatGrid({ children }: { children: ReactNode }) {
  return <div className="grid grid-cols-2 gap-3 md:grid-cols-4">{children}</div>;
}
