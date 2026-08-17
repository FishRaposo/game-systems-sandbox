import { test, expect } from "@playwright/test";

// Smoke tests over the demo-mode UI. These run with NO backend: the dashboard
// falls back to bundled demo data and shows a "Demo mode" indicator. Running is
// best-effort (requires a dev server); authoring is the deliverable.

test("home page lists the simulators", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Game Systems Sandbox/i);
  await expect(page.getByRole("heading", { name: "Game Systems Sandbox" })).toBeVisible();
  await expect(page.getByText("Monte Carlo").first()).toBeVisible();
});

test("monte carlo page runs in demo mode and shows results", async ({ page }) => {
  await page.goto("/monte-carlo");
  await expect(page.getByRole("heading", { name: "Monte Carlo Battle" })).toBeVisible();
  // Auto-runs on mount; in demo mode the win-rate panel and demo badge appear.
  await expect(page.getByText("Win rate (decided fights)")).toBeVisible();
  await expect(page.getByText("Demo mode").first()).toBeVisible();
});

test("preset library is explorable offline", async ({ page }) => {
  await page.goto("/presets");
  await expect(page.getByRole("heading", { name: "Preset Library" })).toBeVisible();
  await expect(page.getByText("warrior_vs_rogue")).toBeVisible();
  await page.getByText("warrior_vs_rogue").click();
  await expect(page.getByLabel("Config JSON editor")).toBeVisible();
});

test("can navigate between simulators", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Economy", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Virtual Economy" })).toBeVisible();
  await expect(page.getByText("Price index over time")).toBeVisible();
});
