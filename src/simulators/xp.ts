export function calculateXpThreshold(level: number): number {
  return Math.round(100 * Math.pow(level, 1.5));
}
