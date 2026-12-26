import { afterEach, describe, expect, it, vi } from "vitest";

import {
  DEFAULT_WORKFLOW_PAYLOAD,
  createWorkflow,
  decideApproval,
  deleteWorkflow,
  fetchApprovals,
  fetchWorkflows,
  WorkflowApiError,
} from "@/shared/lib/workflows-client";

const BASE = "http://127.0.0.1:8000";

describe("workflows-client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("parses workflow list response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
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
          correlation_id: "corr-1",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const result = await fetchWorkflows(BASE);
    expect(result.workflows).toHaveLength(1);
    expect(result.workflows[0]?.slug).toBe("command-center-default");
  });

  it("creates and deletes custom workflow templates with credentials: include", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    fetchSpy.mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: "wf-2",
          slug: "custom-dag",
          name: "Custom DAG",
          version: 1,
          graph: {
            nodes: [
              {
                id: "plan",
                title: "Plan",
                role: "Planner",
                summary: "Plan changes.",
                node_type: "agent_step",
              },
              {
                id: "approval_gate",
                title: "Approval Gate",
                role: "Owner",
                summary: "Approve.",
                node_type: "approval_gate",
                action_type: "docs:draft_review",
                risk_level: "medium",
              },
            ],
            edges: [{ source: "plan", target: "approval_gate" }],
          },
          created_at: "2026-12-26T00:00:00Z",
        }),
        { status: 201, headers: { "Content-Type": "application/json" } },
      ),
    );

    const created = await createWorkflow(BASE, {
      slug: "custom-dag",
      name: "Custom DAG",
      graph: {
        nodes: [
          {
            id: "plan",
            title: "Plan",
            role: "Planner",
            summary: "Plan changes.",
            node_type: "agent_step",
          },
          {
            id: "approval_gate",
            title: "Approval Gate",
            role: "Owner",
            summary: "Approve.",
            node_type: "approval_gate",
            action_type: "docs:draft_review",
            risk_level: "medium",
          },
        ],
        edges: [{ source: "plan", target: "approval_gate" }],
      },
    });
    expect(created.slug).toBe("custom-dag");
    expect(fetchSpy).toHaveBeenLastCalledWith(
      `${BASE}/api/v1/workflows`,
      expect.objectContaining({ method: "POST", credentials: "include" }),
    );

    fetchSpy.mockResolvedValueOnce(
      new Response(
        JSON.stringify({ deleted: true, slug: "custom-dag", correlation_id: "corr-del" }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const deleted = await deleteWorkflow(BASE, "custom-dag");
    expect(deleted.deleted).toBe(true);
    expect(fetchSpy).toHaveBeenLastCalledWith(
      `${BASE}/api/v1/workflows/custom-dag`,
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("fetches filtered approvals history with credentials: include", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          approvals: [
            {
              id: "app-1",
              workflow_run_id: "run-1",
              action_type: "patch:draft_review",
              risk_level: "low",
              status: "pending",
              decided_by: null,
              decision_note: null,
              created_at: "2026-12-26T00:05:00Z",
              decided_at: null,
            },
          ],
          correlation_id: "corr-app",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await fetchApprovals(BASE, { status: "pending", limit: 50 });
    expect(res.approvals).toHaveLength(1);
    expect(fetchSpy).toHaveBeenCalledWith(
      `${BASE}/api/v1/approvals?status=pending&limit=50`,
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("maps structured API error responses into WorkflowApiError", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: "approval_already_decided",
            message: "Approval is already approved.",
            correlation_id: "corr-2",
          },
        }),
        { status: 409, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(
      decideApproval(BASE, "app-1", "rejected"),
    ).rejects.toMatchObject<Partial<WorkflowApiError>>({
      code: "approval_already_decided",
      status: 409,
      correlationId: "corr-2",
    });
  });
});
