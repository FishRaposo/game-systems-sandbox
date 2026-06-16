import { describe, it, expect } from "vitest";
import { simulateRound } from "../src/simulators/combat";
import { createRng } from "../src/simulators/rng";

describe("Combat Simulation", () => {
  it("computes damage output properly", () => {
    const f1 = { name: "Warrior", hp: 100, attack: 20, critRate: 0, dodgeRate: 0, defense: 10 };
    const f2 = { name: "Goblin", hp: 40, attack: 8, critRate: 0, dodgeRate: 0, defense: 4 };
    const beforeHp = f2.hp;
    const result = simulateRound(f1, f2, createRng(1));
    expect(f2.hp).toBeLessThan(beforeHp);
    expect(result.damage).toBeGreaterThan(0);
  });
});
