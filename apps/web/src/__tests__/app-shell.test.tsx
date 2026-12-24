import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "@/widgets/app-shell/app-shell";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
}));

describe("AppShell", () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.dataset.theme = "dark";
    document.documentElement.dataset.reducedMotion = "false";
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline in unit test")));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders DEMO MODE badge, active navigation, and honest offline API status", async () => {
    render(
      <AppShell>
        <div>Workspace Content</div>
      </AppShell>,
    );

    expect(screen.getByText("AgentForge")).toBeInTheDocument();
    expect(screen.getByText("DEMO MODE")).toBeInTheDocument();
    expect(screen.getByText("Workspace Content")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Command Center/i })).toHaveAttribute(
      "aria-current",
      "page",
    );

    await waitFor(() => {
      expect(screen.getByText(/API: offline/i)).toBeInTheDocument();
    });
  });

  it("toggles Dark/Light theme, Reduced Motion, and collapsible sidebar", async () => {
    render(
      <AppShell>
        <div>Workspace</div>
      </AppShell>,
    );

    const themeButton = screen.getByRole("button", { name: /Switch to light theme/i });
    fireEvent.click(themeButton);
    await waitFor(() => {
      expect(document.documentElement.dataset.theme).toBe("light");
    });

    const motionButton = screen.getByRole("button", { name: /Toggle reduced motion/i });
    fireEvent.click(motionButton);
    await waitFor(() => {
      expect(document.documentElement.dataset.reducedMotion).toBe("true");
    });

    const sidebarButton = screen.getByRole("button", { name: /Collapse sidebar/i });
    expect(sidebarButton).toHaveAttribute("aria-expanded", "true");
    fireEvent.click(sidebarButton);
    expect(screen.getByRole("button", { name: /Expand sidebar/i })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
  });
});
