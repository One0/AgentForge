import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { DEFAULT_WORKFLOW_PAYLOAD } from "@/shared/lib/workflows-client";
import { LiveWorkflowsPanel } from "@/widgets/command-center/live-workflows-panel";

function renderPanel() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <LiveWorkflowsPanel />
    </QueryClientProvider>,
  );
}

describe("LiveWorkflowsPanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders a paused live run and submits an approval decision", async () => {
    let decided = false;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/workflows")) {
        return new Response(
          JSON.stringify({
            workflows: [
              {
                id: "wf-1",
                slug: DEFAULT_WORKFLOW_PAYLOAD.slug,
                name: DEFAULT_WORKFLOW_PAYLOAD.name,
                version: 1,
                graph: DEFAULT_WORKFLOW_PAYLOAD.graph,
                created_at: "2026-12-25T12:00:00Z",
              },
            ],
            allowed_action_types: ["patch:draft_review"],
            blocked_action_types: ["shell:exec"],
            correlation_id: "c-1",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.includes("/runs?limit=")) {
        return new Response(
          JSON.stringify({
            runs: [
              {
                id: "run-12345678",
                workflow_id: "wf-1",
                workflow_slug: DEFAULT_WORKFLOW_PAYLOAD.slug,
                idempotency_key: "cc-test-key",
                status: decided ? "succeeded" : "paused",
                checkpoint_json: { summary: "Paused at live gate." },
                started_at: "2026-12-25T12:01:00Z",
                finished_at: decided ? "2026-12-25T12:02:00Z" : null,
                latest_approval: null,
              },
            ],
            correlation_id: "c-2",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/api/v1/workflow-runs/run-12345678")) {
        return new Response(
          JSON.stringify({
            run: {
              id: "run-12345678",
              workflow_id: "wf-1",
              workflow_slug: DEFAULT_WORKFLOW_PAYLOAD.slug,
              idempotency_key: "cc-test-key",
              status: decided ? "succeeded" : "paused",
              checkpoint_json: { summary: "Paused at live gate." },
              started_at: "2026-12-25T12:01:00Z",
              finished_at: decided ? "2026-12-25T12:02:00Z" : null,
              latest_approval: null,
            },
            approvals: [
              {
                id: "app-1",
                workflow_run_id: "run-12345678",
                action_type: "patch:draft_review",
                risk_level: "low",
                status: decided ? "approved" : "pending",
                decided_by: decided ? "owner" : null,
                decision_note: decided ? "LGTM" : null,
                created_at: "2026-12-25T12:01:00Z",
                decided_at: decided ? "2026-12-25T12:02:00Z" : null,
              },
            ],
            audit_events: [
              {
                id: "aud-1",
                event_type: decided
                  ? "workflow.approval_approved"
                  : "workflow.run_paused_for_approval",
                actor_type: decided ? "human" : "system",
                actor_id: decided ? "owner" : "workflow-engine",
                resource_type: decided ? "approval" : "workflow_run",
                resource_id: decided ? "app-1" : "run-12345678",
                outcome: decided ? "approved" : "pending",
                correlation_id: "c-2",
                details_json: {},
                created_at: "2026-12-25T12:01:00Z",
              },
            ],
            correlation_id: "c-3",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/api/v1/approvals/app-1/decide") && init?.method === "POST") {
        decided = true;
        return new Response(
          JSON.stringify({
            approval: {
              id: "app-1",
              workflow_run_id: "run-12345678",
              action_type: "patch:draft_review",
              risk_level: "low",
              status: "approved",
              decided_by: "owner",
              decision_note: "LGTM",
              created_at: "2026-12-25T12:01:00Z",
              decided_at: "2026-12-25T12:02:00Z",
            },
            run: {
              id: "run-12345678",
              workflow_id: "wf-1",
              workflow_slug: DEFAULT_WORKFLOW_PAYLOAD.slug,
              idempotency_key: "cc-test-key",
              status: "succeeded",
              checkpoint_json: { summary: "Approved by owner." },
              started_at: "2026-12-25T12:01:00Z",
              finished_at: "2026-12-25T12:02:00Z",
              latest_approval: null,
            },
            audit_persisted: true,
            correlation_id: "c-4",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return new Response("Not found", { status: 404 });
    });

    renderPanel();
    await screen.findByText(/Pending Gate: patch:draft_review/i);
    fireEvent.change(screen.getByPlaceholderText(/Verified scope/i), {
      target: { value: "LGTM" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Approve \(MySQL\)/i }));

    await waitFor(() => {
      expect(screen.getByText(/Decision 'approved' persisted/i)).toBeInTheDocument();
    });
  });
});
