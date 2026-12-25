import { afterEach, describe, expect, it, vi } from "vitest";

import {
  DEFAULT_WORKFLOW_PAYLOAD,
  decideApproval,
  fetchWorkflows,
  WorkflowApiError,
} from "@/shared/lib/workflows-client";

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

    const result = await fetchWorkflows("http://127.0.0.1:8000");
    expect(result.workflows).toHaveLength(1);
    expect(result.workflows[0]?.slug).toBe("command-center-default");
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
      decideApproval("http://127.0.0.1:8000", "app-1", "rejected"),
    ).rejects.toMatchObject<Partial<WorkflowApiError>>({
      code: "approval_already_decided",
      status: 409,
      correlationId: "corr-2",
    });
  });
});
