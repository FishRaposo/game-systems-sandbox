import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ChartSkeleton, EmptyState, ErrorState } from "@/components/states";
import { DemoBadge, DemoWriteNotice, SourcePill } from "@/components/badges";

describe("states", () => {
  it("ChartSkeleton renders an animated placeholder", () => {
    const { container } = render(<ChartSkeleton />);
    expect(container.querySelector(".animate-pulse")).toBeInTheDocument();
  });

  it("EmptyState shows title and description", () => {
    render(<EmptyState title="Nothing here" description="Run something" />);
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
    expect(screen.getByText("Run something")).toBeInTheDocument();
  });

  it("ErrorState renders the message and fires onRetry", () => {
    const onRetry = vi.fn();
    render(<ErrorState message="boom" onRetry={onRetry} />);
    expect(screen.getByText("boom")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Retry"));
    expect(onRetry).toHaveBeenCalledOnce();
  });
});

describe("badges", () => {
  it("DemoBadge labels demo mode", () => {
    render(<DemoBadge />);
    expect(screen.getByText("Demo mode")).toBeInTheDocument();
  });

  it("DemoWriteNotice explains writes are not persisted", () => {
    render(<DemoWriteNotice />);
    expect(screen.getByText(/not persisted/i)).toBeInTheDocument();
  });

  it("SourcePill switches between Live and Demo mode", () => {
    const { rerender } = render(<SourcePill demo={false} />);
    expect(screen.getByText("Live")).toBeInTheDocument();
    rerender(<SourcePill demo={true} />);
    expect(screen.getByText("Demo mode")).toBeInTheDocument();
  });
});
