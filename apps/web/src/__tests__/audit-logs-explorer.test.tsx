import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AuditLogsExplorer } from "@/widgets/audit-logs/audit-logs-explorer";

function renderExplorer() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <AuditLogsExplorer />
    </QueryClientProvider>,
  );
}

describe("AuditLogsExplorer", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders events, escapes details_json safely, filters, drills down by correlation_id, and paginates", async () => {
    const requestedUrls: string[] = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      requestedUrls.push(url);

      const isDeniedFilter = url.includes("outcome=denied");
      const isSecondPage = url.includes("offset=25");

      const items = isDeniedFilter
        ? [
            {
              id: "aud-denied",
              event_type: "model_gateway.provider_tested",
              actor_type: "user",
              actor_id: "local-owner",
              resource_type: "provider",
              resource_id: "openai",
              outcome: "denied",
              correlation_id: "corr-denied-1",
              details_json: { reason: "cloud_egress_denied" },
              created_at: "2026-12-25T17:10:00Z",
            },
          ]
        : isSecondPage
          ? [
              {
                id: "aud-page2",
                event_type: "agent.created",
                actor_type: "user",
                actor_id: "local-owner",
                resource_type: "agent",
                resource_id: "reviewer",
                outcome: "ok",
                correlation_id: "corr-page2",
                details_json: { slug: "reviewer" },
                created_at: "2026-12-25T16:50:00Z",
              },
            ]
          : [
              {
                id: "aud-1",
                event_type: "workflow.approval_approved",
                actor_type: "human",
                actor_id: "owner",
                resource_type: "approval",
                resource_id: "app-1",
                outcome: "approved",
                correlation_id: "corr-wf-1",
                details_json: { note_preview: "<script>alert(1)</script>" },
                created_at: "2026-12-25T17:20:00Z",
              },
            ];

      return new Response(
        JSON.stringify({
          items,
          total: isDeniedFilter ? 1 : 26,
          limit: 25,
          offset: isSecondPage ? 25 : 0,
          has_more: !isDeniedFilter && !isSecondPage,
          facets: {
            event_types: [
              "agent.created",
              "model_gateway.provider_tested",
              "workflow.approval_approved",
            ],
            outcomes: ["approved", "denied", "ok"],
            resource_types: ["agent", "approval", "provider"],
          },
          correlation_id: "req-1",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    });

    const { container } = renderExplorer();

    await screen.findByText(/corr:corr-wf-1/i);
    expect(container.querySelector("script")).toBeNull();
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Next$/i }));
    await waitFor(() => {
      expect(requestedUrls.some((u) => u.includes("offset=25"))).toBe(true);
    });
    await screen.findByText(/corr:corr-page2/i);

    fireEvent.change(screen.getByRole("combobox", { name: /Filter by outcome/i }), {
      target: { value: "denied" },
    });
    await waitFor(() => {
      expect(requestedUrls.some((u) => u.includes("outcome=denied"))).toBe(true);
    });
    await screen.findByText(/corr:corr-denied-1/i);

    fireEvent.click(screen.getByRole("button", { name: /corr:corr-denied-1/i }));
    await waitFor(() => {
      expect(
        requestedUrls.some((u) => u.includes("correlation_id=corr-denied-1")),
      ).toBe(true);
    });
  });

  it("shows honest alert when API is offline", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new TypeError("network down"));

    renderExplorer();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/Audit logs API is unreachable/i);
  });
});
