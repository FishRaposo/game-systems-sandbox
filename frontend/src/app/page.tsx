import Link from "next/link";
import {
  BarChart3,
  Coins,
  Dices,
  GitCompareArrows,
  Library,
  Swords,
  TrendingUp,
} from "lucide-react";

const SIMULATORS = [
  {
    href: "/combat",
    title: "Combat",
    icon: Swords,
    blurb: "Resolve a single attack round — dodge, crit, and damage math.",
    endpoint: "POST /simulate/combat",
  },
  {
    href: "/monte-carlo",
    title: "Monte Carlo",
    icon: BarChart3,
    blurb: "Run thousands of fights to read win-rate and fight-length distributions.",
    endpoint: "POST /simulate/monte-carlo",
  },
  {
    href: "/loot",
    title: "Loot",
    icon: Dices,
    blurb: "Roll a weighted drop table and verify empirical vs. intended rates.",
    endpoint: "POST /simulate/loot",
  },
  {
    href: "/xp",
    title: "XP Curve",
    icon: TrendingUp,
    blurb: "Plot the level-up cost curve from a base × level^exponent formula.",
    endpoint: "POST /simulate/xp",
  },
  {
    href: "/economy",
    title: "Economy",
    icon: Coins,
    blurb: "Model gold sources vs. sinks and watch the price index inflate.",
    endpoint: "POST /simulate/economy",
  },
  {
    href: "/balance",
    title: "Balance Compare",
    icon: GitCompareArrows,
    blurb: "A/B two configs under one seed and read the win-rate delta.",
    endpoint: "POST /balance/compare",
  },
  {
    href: "/presets",
    title: "Preset Library",
    icon: Library,
    blurb: "Load, save, import, and export shareable JSON simulation configs.",
    endpoint: "GET/POST /presets",
  },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-6 py-14">
      <section className="mb-12 text-center">
        <span className="mb-4 inline-flex items-center gap-2 rounded-full border border-ink-800 bg-ink-900 px-3 py-1 text-xs font-medium text-brand-300">
          Game balance, made measurable
        </span>
        <h1 className="mb-4 text-balance text-4xl font-bold tracking-tight text-ink-50 sm:text-5xl">
          Game Systems Sandbox
        </h1>
        <p className="mx-auto max-w-2xl text-lg text-ink-400">
          Interactive simulators for combat, loot, XP, and virtual economies.
          Tune the knobs, run the math, and read the charts — every view works
          live against the API or fully offline in demo mode.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Link href="/monte-carlo" className="btn-primary">
            Start simulating
          </Link>
          <Link href="/presets" className="btn-secondary">
            Browse presets
          </Link>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {SIMULATORS.map(({ href, title, icon: Icon, blurb, endpoint }) => (
          <Link
            key={href}
            href={href}
            className="group rounded-xl border border-ink-800 bg-ink-900/50 p-5 transition-colors hover:border-brand-600/60 hover:bg-ink-900"
          >
            <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-brand-600/15 text-brand-300 transition-colors group-hover:bg-brand-600/25">
              <Icon className="h-5 w-5" />
            </div>
            <h3 className="mb-1 font-semibold text-ink-100">{title}</h3>
            <p className="mb-3 text-sm text-ink-400">{blurb}</p>
            <code className="text-[11px] text-ink-600">{endpoint}</code>
          </Link>
        ))}
      </section>
    </div>
  );
}
