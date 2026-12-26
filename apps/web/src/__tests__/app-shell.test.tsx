import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { AppShell } from "@/widgets/app-shell/app-shell";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: pushMock }),
}));

function renderShell() {
  return render(
    <QueryProvider>
      <AppShell>
        <div>Workspace Content</div>
      </AppShell>
    </QueryProvider>,
  );
}

describe("AppShell", () => {
  beforeEach(() => {
    pushMock.mockClear();
    window.localStorage.clear();
    document.documentElement.dataset.theme = "dark";
    document.documentElement.dataset.reducedMotion = "false";
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline in unit test")));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders DEMO MODE badge, active navigation, Level 6 progress, and honest offline API status", async () => {
    renderShell();

    expect(screen.getByText("AgentForge")).toBeInTheDocument();
    expect(screen.getByText("DEMO MODE")).toBeInTheDocument();
    expect(screen.getByText("Workspace Content")).toBeInTheDocument();
    expect(screen.getByText(/Level 16 • 3600 XP/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Command Center/i })).toHaveAttribute(
      "aria-current",
      "page",
    );

    await waitFor(() => {
      expect(screen.getByText(/API: offline/i)).toBeInTheDocument();
    });
  });

  it("toggles Dark/Light theme, Reduced Motion, sidebar, and opens Command Palette with Cmd+K", async () => {
    renderShell();

    fireEvent.click(screen.getByRole("button", { name: /Switch to light theme/i }));
    await waitFor(() => {
      expect(document.documentElement.dataset.theme).toBe("light");
    });

    fireEvent.click(screen.getByRole("button", { name: /Toggle reduced motion/i }));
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

    fireEvent.keyDown(window, { key: "k", metaKey: true });
    expect(screen.getByRole("dialog", { name: /Command Palette/i })).toBeInTheDocument();
    fireEvent.keyDown(screen.getByRole("textbox", { name: /Search commands/i }), {
      key: "Escape",
    });
    expect(screen.queryByRole("dialog", { name: /Command Palette/i })).not.toBeInTheDocument();
  });
});
