import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { CommandCenter } from "@/widgets/command-center/command-center";

describe("CommandCenter", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline in unit test")));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("runs simulated pipeline to Approval Gate, supports Approve, and shows honest offline diagnostics", async () => {
    render(
      <QueryProvider>
        <CommandCenter stepDelayMs={10} />
      </QueryProvider>,
    );

    expect(screen.getByText("DEMO MODE")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Command Center" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Run Demo Workflow/i }));

    await waitFor(() => {
      expect(screen.getByText(/Approval Gate Paused \(Simulation\)/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Approve \(Demo\)/i }));
    expect(screen.getByText(/Approved \(Demo\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Audit Log/i }));
    expect(screen.getByText("approval.simulated_approved")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText(/offline \(API unreachable\)/i)).toBeInTheDocument();
    });
  });

  it("supports Jump to Gate, Reject flow, node switching, and Reset", () => {
    render(
      <QueryProvider>
        <CommandCenter stepDelayMs={20} />
      </QueryProvider>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Jump to Gate/i }));
    expect(screen.getByText(/Approval Gate Paused \(Simulation\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Reject \(Demo\)/i }));
    expect(screen.getByText(/Rejected \(Demo\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Security & QA/i }));
    expect(screen.getByRole("heading", { name: /Inspector: Security & QA/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Guardrails/i }));
    expect(screen.getByText(/Metadata IP 169\.254\.169\.254 blocked/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Reset/i }));
    expect(screen.getByText("Idle")).toBeInTheDocument();
  });
});
