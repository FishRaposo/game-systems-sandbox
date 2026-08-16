import { afterEach, describe, it, expect, vi } from "vitest";
import { apiClient, ApiError } from "@/lib/api";
import { defaultMonteCarlo } from "@/lib/defaults";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("apiClient demo fallback", () => {
  it("falls back to demo data on a connection error and flags demo:true", async () => {
    // Simulate the backend being unreachable (fetch rejects with a TypeError).
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Failed to fetch"))
    );
    const { data, demo } = await apiClient.monteCarlo({
      ...defaultMonteCarlo,
      iterations: 100,
    });
    expect(demo).toBe(true);
    expect(data.f1_wins + data.f2_wins + data.draws).toBe(100);
  });

  it("returns live data with demo:false on a 200 response", async () => {
    const payload = {
      f1_wins: 60,
      f2_wins: 40,
      draws: 0,
      win_rate_f1: 0.6,
      iterations: 100,
      avg_rounds: 5,
      seed: 42,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => payload,
      } as Response)
    );
    const { data, demo } = await apiClient.monteCarlo({
      ...defaultMonteCarlo,
      iterations: 100,
    });
    expect(demo).toBe(false);
    expect(data.win_rate_f1).toBe(0.6);
  });

  it("surfaces a real HTTP error (4xx/5xx) instead of masking it", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        statusText: "Unprocessable Entity",
        json: async () => ({ detail: "iterations must be > 0" }),
      } as Response)
    );
    await expect(
      apiClient.monteCarlo({ ...defaultMonteCarlo, iterations: 0 })
    ).rejects.toBeInstanceOf(ApiError);
  });

  it("surfaces malformed JSON from a successful response", async () => {
    const malformed = new SyntaxError("Unexpected token in JSON");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => {
          throw malformed;
        },
      } as unknown as Response)
    );

    await expect(
      apiClient.monteCarlo({ ...defaultMonteCarlo, iterations: 100 })
    ).rejects.toBe(malformed);
  });

  it("surfaces unexpected client errors instead of switching to demo data", async () => {
    const unexpected = new Error("unexpected client failure");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(unexpected));

    await expect(
      apiClient.monteCarlo({ ...defaultMonteCarlo, iterations: 100 })
    ).rejects.toBe(unexpected);
  });

  it("surfaces aborted requests instead of switching to demo data", async () => {
    const aborted = new DOMException("The operation was aborted", "AbortError");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(aborted));

    await expect(
      apiClient.monteCarlo({ ...defaultMonteCarlo, iterations: 100 })
    ).rejects.toBe(aborted);
  });
});
