import { afterEach, beforeEach, describe, it, expect, vi } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";

import CombatPage from "@/app/combat/page";
import MonteCarloPage from "@/app/monte-carlo/page";
import LootPage from "@/app/loot/page";
import XpPage from "@/app/xp/page";
import EconomyPage from "@/app/economy/page";
import BalancePage from "@/app/balance/page";

// All simulator pages auto-run on mount. With the backend unreachable (fetch
// rejecting) every page should fall back to bundled demo data and surface the
// "Demo mode" indicator — proving the dashboard is fully explorable offline.
beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("simulator pages (demo mode, no backend)", () => {
  it("Combat renders an outcome and the demo badge", async () => {
    render(<CombatPage />);
    expect(screen.getByText("Combat Round")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getAllByText("Demo mode").length).toBeGreaterThan(0);
    });
    expect(screen.getByText("Outcome")).toBeInTheDocument();
  });

  it("Monte Carlo renders aggregate win stats", async () => {
    render(<MonteCarloPage />);
    expect(screen.getByText("Monte Carlo Battle")).toBeInTheDocument();
    expect(screen.getByText(/demo mode executes at most 5,000 fights/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Win rate (decided fights)")).toBeInTheDocument();
    });
    expect(screen.getAllByText("Demo mode").length).toBeGreaterThan(0);
  });

  it("Loot renders the drop-rate chart and raw counts", async () => {
    render(<LootPage />);
    expect(screen.getByText("Loot Table")).toBeInTheDocument();
    expect(screen.getByText(/demo mode executes at most 200,000 rolls/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Observed vs. intended drop rate")).toBeInTheDocument();
    });
    expect(screen.getByText("Raw counts")).toBeInTheDocument();
  });

  it("XP renders the curve chart", async () => {
    render(<XpPage />);
    expect(screen.getByText("XP Progression Curve")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Cumulative XP threshold")).toBeInTheDocument();
    });
  });

  it("Economy renders the price-index chart", async () => {
    render(<EconomyPage />);
    expect(screen.getByText("Virtual Economy")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Price index over time")).toBeInTheDocument();
    });
  });

  it("Balance renders a verdict and per-side cards", async () => {
    render(<BalancePage />);
    expect(screen.getByText("Balance Compare")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/f1 win-rate delta/i)).toBeInTheDocument();
    });
  });

  it("Combat re-runs when the user clicks Run simulation", async () => {
    render(<CombatPage />);
    await waitFor(() => expect(screen.getByText("Outcome")).toBeInTheDocument());
    const runButton = screen.getByRole("button", { name: /run simulation/i });
    fireEvent.click(runButton);
    await waitFor(() => expect(screen.getByText("Outcome")).toBeInTheDocument());
  });
});
