import { Fighter, runBattleSimulation } from "../src/simulators/monte_carlo";
import { calculateXpThreshold } from "../src/simulators/xp";

const warrior: Fighter = { name: "Warrior", hp: 100, attack: 15, critRate: 0.15, dodgeRate: 0.05 };
const goblin: Fighter = { name: "Goblin", hp: 60, attack: 8, critRate: 0.05, dodgeRate: 0.20 };

console.log("--- RPG Sandbox Systems Simulation ---");
const results = runBattleSimulation(warrior, goblin, 1000);
console.log(`Battle Simulation (1000 rounds):`);
console.log(` Warrior Wins: ${results.f1Wins}`);
console.log(` Goblin Wins: ${results.f2Wins}`);

console.log(`\nXP Thresholds:`);
for (let lvl = 1; lvl <= 5; lvl++) {
  console.log(` Level ${lvl} Requirement: ${calculateXpThreshold(lvl)} XP`);
}
