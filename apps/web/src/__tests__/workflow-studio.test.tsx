import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  DEFAULT_WORKFLOW_PAYLOAD,
  DEFAULT_WORKFLOW_SLUG,
  type WorkflowItem,
} from "@/shared/lib/workflows-client";
import { WorkflowStudio } from "@/widgets/workflow-studio/workflow-studio";

function renderStudio() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <WorkflowStudio />
    </QueryClientProvider>,
  );
}

describe("WorkflowStudio", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("creates a custom DAG template, starts a run, cancels it, and deletes a template with confirmation", async () => {
    const workflows: WorkflowItem[] = [
      {
        id: "wf-1",
        slug: DEFAULT_WORKFLOW_PAYLOAD.slug,
        name: DEFAULT_WORKFLOW_PAYLOAD.name,
        version: 1,
        graph: DEFAULT_WORKFLOW_PAYLOAD.graph,
        created_at: "2026-12-26T00:00:00Z",
      },
    ];
    let runStatus: "paused" | "cancelled" = "paused";
    let hasRun = false;

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      const method = init?.method ?? "GET";

      if (url.endsWith("/api/v1/workflows") && method === "GET") {
        return new Response(
          JSON.stringify({
            workflows,
            allowed_action_types: ["docs:draft_review", "patch:draft_review"],
            blocked_action_types: ["shell:exec", "git:push"],
            correlation_id: "c-list",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }

      if (url.endsWith("/api/v1/workflows") && method === "POST") {
        const body = JSON.parse(String(init?.body)) as {
          slug: string;
          name: string;
          graph: WorkflowItem["graph"];
        };
        const created: WorkflowItem = {
          id: "wf-2",
          slug: body.slug,
          name: body.name,
          version: 1,
          graph: body.graph,
          created_at: "2026-12-26T00:10:00Z",
        };
        workflows.push(created);
        return new Response(JSON.stringify(created), { status: 201 });
      }

      if (url.endsWith("/api/v1/workflows/release-dag") && method === "DELETE") {
        const idx = workflows.findIndex((w) => w.slug === "release-dag");
        if (idx >= 0) {
          workflows.splice(idx, 1);
        }
        return new Response(
          JSON.stringify({ deleted: true, slug: "release-dag", correlation_id: "c-del" }),
          { status: 200 },
        );
      }

      if (url.includes("/runs?limit=") && method === "GET") {
        const list =
          hasRun && url.includes("/release-dag/")
            ? [
                {
                  id: "run-99998888",
                  workflow_id: "wf-2",
                  workflow_slug: "release-dag",
                  idempotency_key: "rel-key-1",
                  status: runStatus,
                  checkpoint_json: { summary: `Run is ${runStatus}.` },
                  started_at: "2026-12-26T00:11:00Z",
                  finished_at: runStatus === "cancelled" ? "2026-12-26T00:12:00Z" : null,
                  latest_approval: null,
                },
              ]
            : [];
        return new Response(
          JSON.stringify({ runs: list, correlation_id: "c-runs" }),
          { status: 200 },
        );
      }

      if (url.endsWith("/api/v1/workflows/release-dag/runs") && method === "POST") {
        hasRun = true;
        runStatus = "paused";
        return new Response(
          JSON.stringify({
            run: {
              id: "run-99998888",
              workflow_id: "wf-2",
              workflow_slug: "release-dag",
              idempotency_key: "rel-key-1",
              status: "paused",
              checkpoint_json: { summary: "Paused at approval_gate." },
              started_at: "2026-12-26T00:11:00Z",
              finished_at: null,
              latest_approval: null,
              idempotent_replay: false,
            },
            approvals: [],
            audit_events: [],
            correlation_id: "c-start",
          }),
          { status: 201 },
        );
      }

      if (url.endsWith("/api/v1/workflow-runs/run-99998888") && method === "GET") {
        return new Response(
          JSON.stringify({
            run: {
              id: "run-99998888",
              workflow_id: "wf-2",
              workflow_slug: "release-dag",
              idempotency_key: "rel-key-1",
              status: runStatus,
              checkpoint_json: { summary: `Run is ${runStatus}.` },
              started_at: "2026-12-26T00:11:00Z",
              finished_at: runStatus === "cancelled" ? "2026-12-26T00:12:00Z" : null,
              latest_approval: null,
            },
            approvals: [],
            audit_events: [
              {
                id: "aud-1",
                event_type: "workflow.run_paused_for_approval",
                actor_type: "system",
                actor_id: "workflow-engine",
                resource_type: "workflow_run",
                resource_id: "run-99998888",
                outcome: "pending",
                correlation_id: "c-start",
                details_json: {},
                created_at: "2026-12-26T00:11:00Z",
              },
            ],
            correlation_id: "c-detail",
          }),
          { status: 200 },
        );
      }

      if (url.endsWith("/api/v1/workflow-runs/run-99998888/cancel") && method === "POST") {
        runStatus = "cancelled";
        return new Response(
          JSON.stringify({
            run: {
              id: "run-99998888",
              workflow_id: "wf-2",
              workflow_slug: "release-dag",
              idempotency_key: "rel-key-1",
              status: "cancelled",
              checkpoint_json: { summary: "Run is cancelled." },
              started_at: "2026-12-26T00:11:00Z",
              finished_at: "2026-12-26T00:12:00Z",
              latest_approval: null,
            },
            approvals: [],
            audit_events: [],
            correlation_id: "c-cancel",
          }),
          { status: 200 },
        );
      }

      if (url.includes("/api/v1/approvals")) {
        return new Response(
          JSON.stringify({ approvals: [], correlation_id: "c-app" }),
          { status: 200 },
        );
      }

      return new Response("Not found", { status: 404 });
    });

    renderStudio();

    await screen.findByText("shell:exec");
    fireEvent.click(screen.getByRole("button", { name: /New Template/i }));

    fireEvent.change(screen.getByLabelText(/^Slug$/i), { target: { value: "release-dag" } });
    fireEvent.change(screen.getByLabelText(/Template Name/i), {
      target: { value: "Release DAG" },
    });
    fireEvent.change(screen.getByLabelText(/Gate action type/i), {
      target: { value: "docs:draft_review" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Create Template/i }));

    await screen.findByText(/Created workflow template 'release-dag'/i);

    fireEvent.change(screen.getByLabelText(/Idempotency Key/i), {
      target: { value: "rel-key-1" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Start Run/i }));
    await screen.findByText(/Started run 'run-9999'/i);

    fireEvent.click(screen.getByRole("button", { name: /Cancel run run-9999/i }));
    await screen.findByText(/Cancelled run 'run-9999'/i);

    fireEvent.click(screen.getByRole("button", { name: /Delete release-dag/i }));
    fireEvent.click(screen.getByRole("button", { name: /Confirm Delete/i }));
    await waitFor(() => {
      expect(screen.getByText(/Deleted workflow template 'release-dag'/i)).toBeInTheDocument();
    });
  });

  it("filters approvals history, approves a pending gate, and surfaces RBAC 403 error hints", async () => {
    const requestedUrls: string[] = [];
    let approvalStatus: "pending" | "approved" = "pending";

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      const method = init?.method ?? "GET";
      requestedUrls.push(url);

      if (url.endsWith("/api/v1/workflows") && method === "GET") {
        return new Response(
          JSON.stringify({
            workflows: [],
            allowed_action_types: ["patch:draft_review"],
            blocked_action_types: ["shell:exec"],
            correlation_id: "c-w",
          }),
          { status: 200 },
        );
      }

      if (url.includes("/api/v1/approvals?") && method === "GET") {
        return new Response(
          JSON.stringify({
            approvals: [
              {
                id: "app-12345678",
                workflow_run_id: "run-abcd1234",
                action_type: "patch:draft_review",
                risk_level: "low",
                status: approvalStatus,
                decided_by: approvalStatus === "approved" ? "owner" : null,
                decision_note: approvalStatus === "approved" ? "Ship it" : null,
                created_at: "2026-12-26T00:05:00Z",
                decided_at: approvalStatus === "approved" ? "2026-12-26T00:06:00Z" : null,
              },
            ],
            correlation_id: "c-app",
          }),
          { status: 200 },
        );
      }

      if (url.endsWith("/api/v1/approvals/app-12345678/decide") && method === "POST") {
        const body = JSON.parse(String(init?.body)) as { decision: "approved" | "rejected" };
        if (body.decision === "rejected") {
          return new Response(
            JSON.stringify({
              error: {
                code: "forbidden",
                message: "Role 'viewer' does not have 'admin' access.",
              },
            }),
            { status: 403 },
          );
        }
        approvalStatus = "approved";
        return new Response(
          JSON.stringify({
            approval: {
              id: "app-12345678",
              workflow_run_id: "run-abcd1234",
              action_type: "patch:draft_review",
              risk_level: "low",
              status: "approved",
              decided_by: "owner",
              decision_note: "Ship it",
              created_at: "2026-12-26T00:05:00Z",
              decided_at: "2026-12-26T00:06:00Z",
            },
            run: {
              id: "run-abcd1234",
              workflow_id: "wf-1",
              workflow_slug: DEFAULT_WORKFLOW_SLUG,
              idempotency_key: "k1",
              status: "succeeded",
              checkpoint_json: {},
              started_at: "2026-12-26T00:05:00Z",
              finished_at: "2026-12-26T00:06:00Z",
              latest_approval: null,
            },
            audit_persisted: true,
            correlation_id: "c-dec",
          }),
          { status: 200 },
        );
      }

      return new Response("Not found", { status: 404 });
    });

    renderStudio();
    await screen.findByText(/run:run-abcd/i);

    fireEvent.change(screen.getByLabelText(/Filter approvals by status/i), {
      target: { value: "pending" },
    });
    await waitFor(() => {
      expect(requestedUrls.some((u) => u.includes("status=pending"))).toBe(true);
    });

    const rejectButton = await screen.findByRole("button", {
      name: /Reject patch:draft_review/i,
    });
    fireEvent.click(rejectButton);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/forbidden/i);
    expect(alert).toHaveTextContent(/RBAC role/i);

    fireEvent.change(screen.getByLabelText(/Decision Note/i), {
      target: { value: "Ship it" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Approve patch:draft_review/i }));
    await waitFor(() => {
      expect(screen.getByRole("status")).toHaveTextContent(/Decision 'approved' persisted/i);
    });
  });
});
