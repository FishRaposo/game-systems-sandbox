"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  Coins,
  Dices,
  GitCompareArrows,
  Library,
  Swords,
  TrendingUp,
} from "lucide-react";

const NAV = [
  { href: "/combat", label: "Combat", icon: Swords },
  { href: "/monte-carlo", label: "Monte Carlo", icon: BarChart3 },
  { href: "/loot", label: "Loot", icon: Dices },
  { href: "/xp", label: "XP", icon: TrendingUp },
  { href: "/economy", label: "Economy", icon: Coins },
  { href: "/balance", label: "Balance", icon: GitCompareArrows },
  { href: "/presets", label: "Presets", icon: Library },
];

export default function Nav() {
  const pathname = usePathname();
  return (
    <header className="sticky top-0 z-20 border-b border-ink-800 bg-ink-950/80 backdrop-blur">
      <nav className="mx-auto flex max-w-7xl items-center gap-2 px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2 pr-3">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-cyan-400 text-sm font-bold text-ink-950">
            GS
          </span>
          <span className="hidden text-sm font-semibold text-ink-100 sm:inline">
            Game Systems Sandbox
          </span>
        </Link>
        <div className="flex flex-1 items-center gap-1 overflow-x-auto">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-brand-600/20 text-brand-200"
                    : "text-ink-400 hover:bg-ink-800 hover:text-ink-100"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </div>
      </nav>
    </header>
  );
}
