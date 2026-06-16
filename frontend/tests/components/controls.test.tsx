import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { FighterForm, NumberField, Slider } from "@/components/controls";
import { warrior } from "@/lib/defaults";

describe("controls", () => {
  it("NumberField emits numeric changes", () => {
    const onChange = vi.fn();
    render(<NumberField label="HP" value={100} onChange={onChange} />);
    const input = screen.getByDisplayValue("100");
    fireEvent.change(input, { target: { value: "150" } });
    expect(onChange).toHaveBeenCalledWith(150);
  });

  it("Slider formats its value", () => {
    render(
      <Slider label="Crit" value={0.25} onChange={() => {}} min={0} max={1} format={(v) => `${v * 100}%`} />
    );
    expect(screen.getByText("25%")).toBeInTheDocument();
  });

  it("FighterForm edits a fighter field", () => {
    const onChange = vi.fn();
    render(<FighterForm title="Attacker" fighter={warrior} onChange={onChange} />);
    expect(screen.getByText("Attacker")).toBeInTheDocument();
    const name = screen.getByDisplayValue("Warrior");
    fireEvent.change(name, { target: { value: "Knight" } });
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ name: "Knight" }));
  });
});
