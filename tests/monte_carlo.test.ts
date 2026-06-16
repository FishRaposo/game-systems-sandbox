import { describe, it, expect } from "vitest";
import { runBattleSimulation, Fighter } from "../src/simulators/monte_carlo";
import { createRng } from "../src/simulators/rng";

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
  it("returns results with the expected keys", () => {
    const results = runBattleSimulation(fighter1, fighter2, 10, createRng(1));
    expect(results).toHaveProperty("f1Wins");
    expect(results).toHaveProperty("f2Wins");
    expect(results).toHaveProperty("draws");
    expect(results).toHaveProperty("winRateF1");
    expect(results).toHaveProperty("avgRounds");
  });

  it("total outcomes equal iterations", () => {
    const iterations = 200;
    const results = runBattleSimulation(
      fighter1,
      fighter2,
      iterations,
      createRng(1),
    );
    expect(results.f1Wins + results.f2Wins + results.draws).toBe(iterations);
  });

  it("stronger fighter wins more often", () => {
    const results = runBattleSimulation(fighter1, fighter2, 200, createRng(1));
    expect(results.f1Wins).toBeGreaterThan(results.f2Wins);
    expect(results.winRateF1).toBeGreaterThan(0.5);
  });

  it("handles single iteration", () => {
    const results = runBattleSimulation(fighter1, fighter2, 1, createRng(1));
    expect(results.f1Wins + results.f2Wins + results.draws).toBe(1);
  });

  it("handles zero iterations", () => {
    const results = runBattleSimulation(fighter1, fighter2, 0, createRng(1));
    expect(results.f1Wins).toBe(0);
    expect(results.f2Wins).toBe(0);
    expect(results.draws).toBe(0);
    expect(results.winRateF1).toBe(0);
  });

  it("records a draw when neither fighter can kill the other", () => {
    // Two zero-attack fighters can never deal damage -> capped -> draw.
    const pacifistA: Fighter = {
      name: "A",
      attack: 0,
      defense: 0,
      hp: 100,
      critRate: 0,
      dodgeRate: 0,
    };
    const pacifistB: Fighter = {
      name: "B",
      attack: 0,
      defense: 0,
      hp: 100,
      critRate: 0,
      dodgeRate: 0,
    };
    const results = runBattleSimulation(pacifistA, pacifistB, 5, createRng(1));
    expect(results.draws).toBe(5);
    expect(results.f1Wins).toBe(0);
    expect(results.f2Wins).toBe(0);
  });

  it("is deterministic for a fixed seed (golden output)", () => {
    const a = runBattleSimulation(fighter1, fighter2, 500, createRng(2024));
    const b = runBattleSimulation(fighter1, fighter2, 500, createRng(2024));
    expect(a).toEqual(b);
  });
});
