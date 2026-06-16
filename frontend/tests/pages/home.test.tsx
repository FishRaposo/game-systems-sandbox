import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import HomePage from "@/app/page";

describe("Home page", () => {
  it("renders the hero and all simulator cards", () => {
    render(<HomePage />);
    expect(
      screen.getByRole("heading", { name: "Game Systems Sandbox" })
    ).toBeInTheDocument();
    for (const label of ["Combat", "Monte Carlo", "Loot", "Economy", "Balance Compare", "Preset Library"]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
  });

  it("documents each endpoint consumed", () => {
    render(<HomePage />);
    expect(screen.getByText("POST /simulate/combat")).toBeInTheDocument();
    expect(screen.getByText("POST /balance/compare")).toBeInTheDocument();
  });
});
