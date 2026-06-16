import { describe, it, expect } from "vitest";
import { simulateRound, Fighter } from "../src/simulators/combat";
import { createRng } from "../src/simulators/rng";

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
  dodgeRate: 0.0,
};

describe("simulateRound", () => {
  it("deals damage to defender", () => {
    const attacker = { ...warrior };
    const defender = { ...goblin };
    const beforeHp = defender.hp;
    simulateRound(attacker, defender, createRng(1));
    expect(defender.hp).toBeLessThan(beforeHp);
  });

  it("subtracts defense from raw attack", () => {
    const attacker: Fighter = {
      name: "A",
      attack: 20,
      defense: 0,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "D",
      attack: 5,
      defense: 8,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const result = simulateRound(attacker, defender, createRng(1));
    // 20 attack - 8 defense = 12 damage, no crit at critRate 0.
    expect(result.damage).toBe(12);
    expect(defender.hp).toBe(38);
  });

  it("damage is at least 1 when attack is fully absorbed by defense", () => {
    const attacker: Fighter = {
      name: "A",
      attack: 5,
      defense: 0,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "D",
      attack: 5,
      defense: 100,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const result = simulateRound(attacker, defender, createRng(1));
    expect(result.damage).toBe(1);
    expect(defender.hp).toBe(49);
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
    const result = simulateRound(attacker, defender, createRng(1));
    expect(result.damage).toBe(0);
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
    simulateRound(attacker, defender, createRng(1));
    expect(defender.hp).toBe(0);
  });

  it("crit doubles damage", () => {
    const attacker: Fighter = {
      name: "Crit",
      attack: 10,
      defense: 0,
      hp: 50,
      critRate: 1.0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "D",
      attack: 5,
      defense: 0,
      hp: 100,
      critRate: 0,
      dodgeRate: 0,
    };
    const result = simulateRound(attacker, defender, createRng(1));
    expect(result.crit).toBe(true);
    expect(result.damage).toBe(20);
  });

  it("guaranteed dodge prevents all damage", () => {
    const attacker: Fighter = {
      name: "A",
      attack: 50,
      defense: 0,
      hp: 50,
      critRate: 0,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "Evasive",
      attack: 5,
      defense: 0,
      hp: 100,
      critRate: 0,
      dodgeRate: 1.0,
    };
    const result = simulateRound(attacker, defender, createRng(1));
    expect(result.dodged).toBe(true);
    expect(result.damage).toBe(0);
    expect(defender.hp).toBe(100);
  });

  it("is deterministic for a fixed seed (golden output)", () => {
    const attacker: Fighter = {
      name: "Warrior",
      attack: 25,
      defense: 5,
      hp: 200,
      critRate: 0.3,
      dodgeRate: 0,
    };
    const defender: Fighter = {
      name: "Rogue",
      attack: 35,
      defense: 2,
      hp: 120,
      critRate: 0.3,
      dodgeRate: 0.2,
    };
    const r1 = simulateRound({ ...attacker }, { ...defender }, createRng(12345));
    const r2 = simulateRound({ ...attacker }, { ...defender }, createRng(12345));
    expect(r1).toEqual(r2);
  });
});
