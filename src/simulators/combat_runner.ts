import { simulateRound, Fighter } from "./combat";

const input = JSON.parse(process.argv[2] || "{}");
const attacker: Fighter = input.attacker;
const defender: Fighter = input.defender;
const result = simulateRound(attacker, defender);
console.log(JSON.stringify({ result, defenderHp: defender.hp }));
