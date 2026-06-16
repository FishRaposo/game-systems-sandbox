"use client";

import type { Fighter } from "@/types";

export function NumberField({
  label,
  value,
  onChange,
  min,
  max,
  step = 1,
  suffix,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
  step?: number;
  suffix?: string;
}) {
  return (
    <label className="block">
      <span className="field-label">
        {label}
        {suffix ? ` (${suffix})` : ""}
      </span>
      <input
        type="number"
        className="field-input"
        value={Number.isFinite(value) ? value : ""}
        min={min}
        max={max}
        step={step}
        onChange={(e) => onChange(e.target.value === "" ? 0 : Number(e.target.value))}
      />
    </label>
  );
}

export function Slider({
  label,
  value,
  onChange,
  min,
  max,
  step = 0.01,
  format = (v) => v.toFixed(2),
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  min: number;
  max: number;
  step?: number;
  format?: (v: number) => string;
}) {
  return (
    <label className="block">
      <div className="mb-1 flex items-center justify-between">
        <span className="field-label mb-0">{label}</span>
        <span className="font-mono text-xs text-brand-300">{format(value)}</span>
      </div>
      <input
        type="range"
        className="h-2 w-full cursor-pointer appearance-none rounded-full bg-ink-800 accent-brand-500"
        value={value}
        min={min}
        max={max}
        step={step}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </label>
  );
}

export function TextField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <label className="block">
      <span className="field-label">{label}</span>
      <input
        type="text"
        className="field-input"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}

/** Editor for a single fighter — reused by combat, monte-carlo, and balance. */
export function FighterForm({
  title,
  fighter,
  onChange,
  accent = "brand",
}: {
  title: string;
  fighter: Fighter;
  onChange: (f: Fighter) => void;
  accent?: "brand" | "rose";
}) {
  const set = <K extends keyof Fighter>(key: K, val: Fighter[K]) =>
    onChange({ ...fighter, [key]: val });

  const ring =
    accent === "rose" ? "border-rose-800/50" : "border-brand-800/40";

  return (
    <div className={`rounded-xl border ${ring} bg-ink-900/50 p-4`}>
      <h4 className="mb-3 text-sm font-semibold text-ink-100">{title}</h4>
      <div className="space-y-3">
        <TextField label="Name" value={fighter.name} onChange={(v) => set("name", v)} />
        <div className="grid grid-cols-3 gap-2">
          <NumberField label="HP" value={fighter.hp} onChange={(v) => set("hp", v)} min={1} />
          <NumberField label="Attack" value={fighter.attack} onChange={(v) => set("attack", v)} min={0} />
          <NumberField label="Defense" value={fighter.defense} onChange={(v) => set("defense", v)} min={0} />
        </div>
        <Slider
          label="Crit rate"
          value={fighter.critRate}
          onChange={(v) => set("critRate", v)}
          min={0}
          max={1}
          format={(v) => `${(v * 100).toFixed(0)}%`}
        />
        <Slider
          label="Dodge rate"
          value={fighter.dodgeRate}
          onChange={(v) => set("dodgeRate", v)}
          min={0}
          max={1}
          format={(v) => `${(v * 100).toFixed(0)}%`}
        />
      </div>
    </div>
  );
}
