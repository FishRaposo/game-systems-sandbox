import { calculateXpThreshold } from "./xp";

const input = JSON.parse(process.argv[2] || "{}");
const level: number = input.level;
const result = calculateXpThreshold(level);
console.log(JSON.stringify({ level, threshold: result }));
