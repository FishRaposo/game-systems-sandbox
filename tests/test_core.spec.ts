import { describe, it, expect } from "vitest";
import { simulateRound } from "../src/simulators/combat";

describe("Combat Simulation", () => {
  it("computes damage output properly", () => {
    const f1 = { name: "Warrior", hp: 100, attack: 20, critRate: 0, dodgeRate: 0, defense: 10 };
    const f2 = { name: "Goblin", hp: 40, attack: 8, critRate: 0, dodgeRate: 0, defense: 4 };
    const beforeHp = f2.hp;
    simulateRound(f1, f2);
    expect(f2.hp).toBeLessThan(beforeHp);
  });
});
