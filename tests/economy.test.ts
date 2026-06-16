import { describe, it, expect } from "vitest";
import { simulateEconomy, EconomyConfig } from "../src/simulators/economy";
import { createRng } from "../src/simulators/rng";

const inflationary: EconomyConfig = {
  players: 100,
  startingGold: 500,
  goldPerRound: 120,
  flatSinkPerRound: 40,
  taxRate: 0.01,
  volatility: 0,
  goodsSupply: 10000,
};

const deflationary: EconomyConfig = {
  players: 100,
  startingGold: 500,
  goldPerRound: 20,
  flatSinkPerRound: 80,
  taxRate: 0.05,
  volatility: 0,
  goodsSupply: 10000,
};

describe("simulateEconomy", () => {
  it("returns one record per round", () => {
    const result = simulateEconomy(inflationary, 50, createRng(1));
    expect(result.rounds).toHaveLength(50);
    expect(result.rounds[0].round).toBe(1);
    expect(result.rounds[49].round).toBe(50);
  });

  it("inflates when sources outpace sinks (net positive flow)", () => {
    const result = simulateEconomy(inflationary, 50, createRng(1));
    expect(result.netFlow).toBeGreaterThan(0);
    expect(result.totalInflation).toBeGreaterThan(0);
    expect(result.finalPriceIndex).toBeGreaterThan(result.rounds[0].priceIndex);
  });

  it("deflates / contracts when sinks dominate", () => {
    const result = simulateEconomy(deflationary, 50, createRng(1));
    expect(result.netFlow).toBeLessThan(0);
    expect(result.totalInflation).toBeLessThan(0);
  });

  it("never lets the money supply go negative", () => {
    const result = simulateEconomy(deflationary, 200, createRng(1));
    for (const round of result.rounds) {
      expect(round.moneySupply).toBeGreaterThanOrEqual(0);
    }
    expect(result.finalMoneySupply).toBeGreaterThanOrEqual(0);
  });

  it("avg wealth equals money supply divided by players", () => {
    const result = simulateEconomy(inflationary, 10, createRng(1));
    const last = result.rounds[result.rounds.length - 1];
    expect(last.avgWealth).toBe(Math.round(last.moneySupply / 100));
  });

  it("is deterministic for a fixed seed (golden output)", () => {
    const a = simulateEconomy(
      { ...inflationary, volatility: 0.1 },
      30,
      createRng(2024),
    );
    const b = simulateEconomy(
      { ...inflationary, volatility: 0.1 },
      30,
      createRng(2024),
    );
    expect(a).toEqual(b);
  });

  it("handles zero rounds", () => {
    const result = simulateEconomy(inflationary, 0, createRng(1));
    expect(result.rounds).toHaveLength(0);
    expect(result.totalInflation).toBe(0);
  });
});
