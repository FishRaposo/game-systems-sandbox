import { afterEach, beforeEach, describe, it, expect, vi } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import PresetsPage from "@/app/presets/page";

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Presets page (demo mode)", () => {
  it("lists bundled presets when the backend is unreachable", async () => {
    render(<PresetsPage />);
    expect(screen.getByText("Preset Library")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("warrior_vs_rogue")).toBeInTheDocument();
    });
    expect(screen.getByText("balanced_economy")).toBeInTheDocument();
  });

  it("loads a preset into the editor when clicked", async () => {
    render(<PresetsPage />);
    await waitFor(() => expect(screen.getByText("warrior_vs_rogue")).toBeInTheDocument());
    fireEvent.click(screen.getByText("warrior_vs_rogue"));
    await waitFor(() => {
      expect(screen.getByLabelText("Config JSON editor")).toBeInTheDocument();
    });
    const editor = screen.getByLabelText("Config JSON editor") as HTMLTextAreaElement;
    expect(editor.value).toContain("warrior_vs_rogue");
  });

  it("shows a demo-not-persisted notice after saving in demo mode", async () => {
    render(<PresetsPage />);
    await waitFor(() => expect(screen.getByText("warrior_vs_rogue")).toBeInTheDocument());
    fireEvent.click(screen.getByText("warrior_vs_rogue"));
    await waitFor(() => expect(screen.getByLabelText("Config JSON editor")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /save/i }));
    await waitFor(() => {
      expect(screen.getByText(/not persisted/i)).toBeInTheDocument();
    });
  });
});
