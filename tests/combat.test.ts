import { describe, it, expect } from "vitest";
import { simulateRound, Fighter } from "../src/simulators/combat";

const warrior: Fighter = {
  name: "Warrior",
  attack: 20,
  defense: 10,
  hp: 100,
  critRate: 0.1,
  dodgeRate: 0.0,
};

const goblin: Fighter = {
  name: "Goblin",
  attack: 8,
  defense: 4,
  hp: 40,
  critRate: 0.05,
  dodgeRate: 0.1,
};

describe("simulateRound", () => {
  it("deals damage to defender", () => {
    const attacker = { ...warrior };
    const defender = { ...goblin };
    const beforeHp = defender.hp;
    simulateRound(attacker, defender);
    expect(defender.hp).toBeLessThan(beforeHp);
  });

  it("damage is at least 1 when attack exceeds defense", () => {
    const attacker: Fighter = {
      name: "A",
      attack: 100,
      defense: 0,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "D",
      attack: 5,
      defense: 0,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    simulateRound(attacker, defender);
    expect(defender.hp).toBeLessThan(50);
  });

  it("zero attack deals no damage", () => {
    const attacker: Fighter = {
      name: "A",
      attack: 0,
      defense: 0,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "D",
      attack: 5,
      defense: 10,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    simulateRound(attacker, defender);
    expect(defender.hp).toBe(50);
  });

  it("does not reduce hp below zero", () => {
    const attacker: Fighter = {
      name: "A",
      attack: 200,
      defense: 0,
      hp: 100,
      critRate: 0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "D",
      attack: 5,
      defense: 0,
      hp: 10,
      critRate: 0,
      dodgeRate: 0,
    };
    simulateRound(attacker, defender);
    expect(defender.hp).toBeGreaterThanOrEqual(0);
  });
});
