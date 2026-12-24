import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CommandPalette } from "@/features/command-palette/command-palette";

describe("CommandPalette", () => {
  it("filters allowlisted commands and executes via keyboard", () => {
    const onClose = vi.fn();
    const onNavigate = vi.fn();
    const onToggleTheme = vi.fn();
    const onToggleReducedMotion = vi.fn();

    render(
      <CommandPalette
        theme="dark"
        reducedMotion={false}
        onClose={onClose}
        onNavigate={onNavigate}
        onToggleTheme={onToggleTheme}
        onToggleReducedMotion={onToggleReducedMotion}
      />,
    );

    const input = screen.getByRole("textbox", { name: /Search commands/i });
    fireEvent.change(input, { target: { value: "light" } });

    expect(screen.getByText(/Switch to Light Theme/i)).toBeInTheDocument();
    fireEvent.keyDown(input, { key: "Enter" });

    expect(onToggleTheme).toHaveBeenCalledTimes(1);
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("closes on Escape and shows empty state for unmatched queries", () => {
    const onClose = vi.fn();

    render(
      <CommandPalette
        theme="dark"
        reducedMotion={false}
        onClose={onClose}
        onNavigate={vi.fn()}
        onToggleTheme={vi.fn()}
        onToggleReducedMotion={vi.fn()}
      />,
    );

    const input = screen.getByRole("textbox", { name: /Search commands/i });
    fireEvent.change(input, { target: { value: "nonexistent-command" } });
    expect(screen.getByText(/No matching commands found/i)).toBeInTheDocument();

    fireEvent.keyDown(input, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
