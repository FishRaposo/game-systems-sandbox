/**
 * XP progression math.
 *
 * Thresholds follow an exponential power curve: `base * level ^ exponent`.
 * The default `base=100, exponent=1.5` gives the classic RPG feel
 * (level 1 -> 100, level 10 -> 3162, level 50 -> 35355) where each level costs
 * progressively more but never explodes as fast as a pure geometric curve.
 */

export interface XpCurveConfig {
  base?: number;
  exponent?: number;
}

export function calculateXpThreshold(
  level: number,
  config: XpCurveConfig = {},
): number {
  const base = config.base ?? 100;
  const exponent = config.exponent ?? 1.5;
  return Math.round(base * Math.pow(level, exponent));
}

export interface XpCurvePoint {
  level: number;
  threshold: number;
  /** XP delta from the previous level (cost to go from level-1 to level). */
  delta: number;
}

/**
 * Build the full threshold curve for levels 1..maxLevel, including the per-level
 * XP cost (`delta`). This is what a designer plots to eyeball pacing.
 */
export function buildXpCurve(
  maxLevel: number,
  config: XpCurveConfig = {},
): XpCurvePoint[] {
  const curve: XpCurvePoint[] = [];
  let previous = 0;
  for (let level = 1; level <= maxLevel; level++) {
    const threshold = calculateXpThreshold(level, config);
    curve.push({ level, threshold, delta: threshold - previous });
    previous = threshold;
  }
  return curve;
}
