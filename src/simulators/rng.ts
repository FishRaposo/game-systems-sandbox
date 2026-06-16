/**
 * Deterministic pseudo-random number generator.
 *
 * The whole point of a balancing sandbox is *reproducibility*: given the same
 * config and the same seed you must get the same numbers, otherwise A/B balance
 * comparisons and golden-output tests are meaningless. We use the small,
 * well-known `mulberry32` PRNG (32-bit state, fast, good distribution for
 * simulation work) so every run is replayable without a heavy dependency.
 *
 * When no seed is supplied we fall back to a time-derived seed so ad-hoc runs
 * still feel random, but every simulator accepts an explicit seed for testing.
 */

export interface Rng {
  /** Next float in [0, 1). */
  next(): number;
  /** Integer in [min, max] inclusive. */
  int(min: number, max: number): number;
  /** The seed this generator was created with (for echoing back to callers). */
  readonly seed: number;
}

/** mulberry32 — a compact, deterministic 32-bit PRNG. */
export function createRng(seed?: number): Rng {
  const resolvedSeed =
    seed === undefined || seed === null || Number.isNaN(seed)
      ? (Date.now() ^ Math.floor(Math.random() * 0x7fffffff)) >>> 0
      : Math.floor(seed) >>> 0;

  let state = resolvedSeed;

  const next = (): number => {
    state |= 0;
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  const int = (min: number, max: number): number => {
    if (max < min) [min, max] = [max, min];
    return min + Math.floor(next() * (max - min + 1));
  };

  return { next, int, seed: resolvedSeed };
}
