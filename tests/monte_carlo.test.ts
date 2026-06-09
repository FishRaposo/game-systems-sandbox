import { describe, it, expect } from "vitest";
import { runBattleSimulation, Fighter } from "../src/simulators/monte_carlo";

const fighter1: Fighter = {
  name: "Warrior",
  attack: 20,
  defense: 10,
  hp: 100,
  critRate: 0.1,
  dodgeRate: 0.0,
};

const fighter2: Fighter = {
  name: "Goblin",
  attack: 8,
  defense: 4,
  hp: 40,
  critRate: 0.05,
  dodgeRate: 0.1,
};

describe("runBattleSimulation", () => {
  it("returns results with correct keys", () => {
    const results = runBattleSimulation(fighter1, fighter2, 10);
    expect(results).toHaveProperty("f1Wins");
    expect(results).toHaveProperty("f2Wins");
  });

  it("total wins equals iterations", () => {
    const iterations = 100;
    const results = runBattleSimulation(fighter1, fighter2, iterations);
    expect(results.f1Wins + results.f2Wins).toBe(iterations);
  });

  it("stronger fighter wins more often", () => {
    const results = runBattleSimulation(fighter1, fighter2, 200);
    expect(results.f1Wins).toBeGreaterThan(results.f2Wins);
  });

  it("handles single iteration", () => {
    const results = runBattleSimulation(fighter1, fighter2, 1);
    expect(results.f1Wins + results.f2Wins).toBe(1);
  });

  it("handles zero iterations", () => {
    const results = runBattleSimulation(fighter1, fighter2, 0);
    expect(results.f1Wins).toBe(0);
    expect(results.f2Wins).toBe(0);
  });
});
