import { calculateXpThreshold, buildXpCurve, XpCurveConfig } from "./xp";

const input = JSON.parse(process.argv[2] || "{}");
const level: number = input.level;
const config: XpCurveConfig = {
  base: input.base,
  exponent: input.exponent,
};
const result = calculateXpThreshold(level, config);

// When a maxLevel is supplied, also return the full curve for charting.
const payload: Record<string, unknown> = { level, threshold: result };
if (typeof input.maxLevel === "number") {
  payload.curve = buildXpCurve(input.maxLevel, config);
}
console.log(JSON.stringify(payload));
