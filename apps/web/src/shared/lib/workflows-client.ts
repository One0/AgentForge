import { z } from "zod";

export const RiskLevelSchema = z.enum(["low", "medium", "high", "critical"]);
export const ApprovalStatusSchema = z.enum(["pending", "approved", "rejected", "expired"]);
export const WorkflowRunStatusSchema = z.enum([
  "pending",
  "running",
  "paused",
  "succeeded",
  "failed",
  "cancelled",
]);

export const WorkflowNodeSchema = z.object({
  id: z.string(),
  title: z.string(),
  role: z.string(),
  summary: z.string(),
  node_type: z.enum(["agent_step", "approval_gate"]),
  action_type: z.string().nullable().optional(),
  risk_level: RiskLevelSchema.nullable().optional(),
  simulated_model: z.string().optional(),
  guardrails: z.array(z.string()).optional(),
  artifact_preview: z.string().optional(),
});

export const WorkflowGraphSchema = z.object({
  nodes: z.array(WorkflowNodeSchema),
  edges: z.array(z.object({ source: z.string(), target: z.string() })),
});

export const WorkflowSchema = z.object({
  id: z.string(),
  slug: z.string(),
  name: z.string(),
  version: z.number(),
  graph: WorkflowGraphSchema,
  created_at: z.string(),
});

export const WorkflowListResponseSchema = z.object({
  workflows: z.array(WorkflowSchema),
  allowed_action_types: z.array(z.string()),
  blocked_action_types: z.array(z.string()),
  correlation_id: z.string(),
});

export const WorkflowDeleteResponseSchema = z.object({
  deleted: z.boolean(),
  slug: z.string(),
  correlation_id: z.string(),
});

export const ApprovalSchema = z.object({
  id: z.string(),
  workflow_run_id: z.string(),
  action_type: z.string(),
  risk_level: RiskLevelSchema,
  status: ApprovalStatusSchema,
  decided_by: z.string().nullable(),
  decision_note: z.string().nullable(),
  created_at: z.string(),
  decided_at: z.string().nullable(),
});

export const ApprovalListResponseSchema = z.object({
  approvals: z.array(ApprovalSchema),
  correlation_id: z.string(),
});

export const AuditEventSummarySchema = z.object({
  id: z.string(),
  event_type: z.string(),
  actor_type: z.string(),
  actor_id: z.string(),
  resource_type: z.string(),
  resource_id: z.string().nullable(),
  outcome: z.string(),
  correlation_id: z.string(),
  details_json: z.record(z.string(), z.unknown()).nullable(),
  created_at: z.string(),
});

export const WorkflowRunSchema = z.object({
  id: z.string(),
  workflow_id: z.string(),
  workflow_slug: z.string(),
  idempotency_key: z.string(),
  status: WorkflowRunStatusSchema,
  checkpoint_json: z.record(z.string(), z.unknown()),
  started_at: z.string(),
  finished_at: z.string().nullable(),
  latest_approval: ApprovalSchema.nullable(),
  idempotent_replay: z.boolean().optional(),
});

export const WorkflowRunDetailSchema = z.object({
  run: WorkflowRunSchema,
  approvals: z.array(ApprovalSchema),
  audit_events: z.array(AuditEventSummarySchema),
  correlation_id: z.string(),
});

export const WorkflowRunListResponseSchema = z.object({
  runs: z.array(WorkflowRunSchema),
  correlation_id: z.string(),
});

export const ApprovalDecisionResponseSchema = z.object({
  approval: ApprovalSchema,
  run: WorkflowRunSchema,
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export type RiskLevel = z.infer<typeof RiskLevelSchema>;
export type ApprovalStatus = z.infer<typeof ApprovalStatusSchema>;
export type WorkflowRunStatus = z.infer<typeof WorkflowRunStatusSchema>;
export type WorkflowItem = z.infer<typeof WorkflowSchema>;
export type WorkflowRunItem = z.infer<typeof WorkflowRunSchema>;
export type WorkflowRunDetail = z.infer<typeof WorkflowRunDetailSchema>;
export type ApprovalItem = z.infer<typeof ApprovalSchema>;
export type AuditEventSummary = z.infer<typeof AuditEventSummarySchema>;

export interface WorkflowNodePayload {
  id: string;
  title: string;
  role: string;
  summary: string;
  node_type: "agent_step" | "approval_gate";
  action_type?: string | null;
  risk_level?: RiskLevel | null;
  simulated_model?: string;
  guardrails?: string[];
  artifact_preview?: string;
}

export interface WorkflowCreatePayload {
  slug: string;
  name: string;
  graph: {
    nodes: WorkflowNodePayload[];
    edges: Array<{ source: string; target: string }>;
  };
}

export interface ApprovalFilterParams {
  status?: ApprovalStatus;
  limit?: number;
}

export const DEFAULT_WORKFLOW_SLUG = "command-center-default";

export const DEFAULT_WORKFLOW_PAYLOAD: WorkflowCreatePayload = {
  slug: DEFAULT_WORKFLOW_SLUG,
  name: "Command Center Review Pipeline",
  graph: {
    nodes: [
      {
        id: "planner",
        title: "Planner",
        role: "Scope & Acceptance Criteria",
        summary: "Breaks down a request into scoped tasks with rollback criteria.",
        node_type: "agent_step",
        simulated_model: "demo/deterministic-v1",
      },
      {
        id: "architect",
        title: "Architect",
        role: "Boundaries & ADR Check",
        summary: "Validates modular monolith boundaries and egress rules.",
        node_type: "agent_step",
        simulated_model: "demo/deterministic-v1",
      },
      {
        id: "coder",
        title: "Coder",
        role: "Proposed Patch (Simulated)",
        summary: "Prepares a scoped draft summary without touching disk or Git.",
        node_type: "agent_step",
        simulated_model: "demo/deterministic-v1",
      },
      {
        id: "security_qa",
        title: "Security & QA",
        role: "Policy & Gate Check",
        summary: "Confirms least-privilege scopes before pausing for owner sign-off.",
        node_type: "agent_step",
        simulated_model: "demo/deterministic-v1",
      },
      {
        id: "approval_gate",
        title: "Approval Gate",
        role: "Human-in-the-Loop Decision",
        summary: "Persists owner approval or rejection atomically in MySQL 8.4.",
        node_type: "approval_gate",
        action_type: "patch:draft_review",
        risk_level: "low",
        simulated_model: "human/owner-gate",
      },
    ],
    edges: [
      { source: "planner", target: "architect" },
      { source: "architect", target: "coder" },
      { source: "coder", target: "security_qa" },
      { source: "security_qa", target: "approval_gate" },
    ],
  },
};

const ApiErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    correlation_id: z.string().optional(),
  }),
});

export class WorkflowApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly correlationId?: string;

  constructor(message: string, code: string, status: number, correlationId?: string) {
    super(message);
    this.name = "WorkflowApiError";
    this.code = code;
    this.status = status;
    this.correlationId = correlationId;
  }
}

async function requestJson<T>(
  url: string,
  schema: z.ZodType<T>,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(url, {
    ...init,
    credentials: "include",
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  const rawText = await response.text();
  let jsonBody: unknown = null;
  if (rawText) {
    try {
      jsonBody = JSON.parse(rawText);
    } catch {
      jsonBody = null;
    }
  }

  if (!response.ok) {
    const parsedErr = ApiErrorEnvelopeSchema.safeParse(jsonBody);
    if (parsedErr.success) {
      throw new WorkflowApiError(
        parsedErr.data.error.message,
        parsedErr.data.error.code,
        response.status,
        parsedErr.data.error.correlation_id,
      );
    }
    throw new WorkflowApiError(
      `Request failed with HTTP ${response.status}.`,
      "http_error",
      response.status,
    );
  }

  return schema.parse(jsonBody);
}

export async function fetchWorkflows(apiBaseUrl: string, signal?: AbortSignal) {
  return requestJson(`${apiBaseUrl}/api/v1/workflows`, WorkflowListResponseSchema, { signal });
}

export async function createWorkflow(
  apiBaseUrl: string,
  payload: WorkflowCreatePayload,
) {
  return requestJson(`${apiBaseUrl}/api/v1/workflows`, WorkflowSchema, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function deleteWorkflow(apiBaseUrl: string, slug: string) {
  return requestJson(
    `${apiBaseUrl}/api/v1/workflows/${encodeURIComponent(slug)}`,
    WorkflowDeleteResponseSchema,
    { method: "DELETE" },
  );
}

export async function fetchWorkflowRuns(
  apiBaseUrl: string,
  slug: string,
  limit = 10,
  signal?: AbortSignal,
) {
  return requestJson(
    `${apiBaseUrl}/api/v1/workflows/${encodeURIComponent(slug)}/runs?limit=${limit}`,
    WorkflowRunListResponseSchema,
    { signal },
  );
}

export async function startWorkflowRun(
  apiBaseUrl: string,
  slug: string,
  idempotencyKey?: string,
) {
  return requestJson(
    `${apiBaseUrl}/api/v1/workflows/${encodeURIComponent(slug)}/runs`,
    WorkflowRunDetailSchema,
    {
      method: "POST",
      body: JSON.stringify(idempotencyKey ? { idempotency_key: idempotencyKey } : {}),
    },
  );
}

export async function fetchWorkflowRunDetail(
  apiBaseUrl: string,
  runId: string,
  signal?: AbortSignal,
) {
  return requestJson(
    `${apiBaseUrl}/api/v1/workflow-runs/${encodeURIComponent(runId)}`,
    WorkflowRunDetailSchema,
    { signal },
  );
}

export async function cancelWorkflowRun(apiBaseUrl: string, runId: string) {
  return requestJson(
    `${apiBaseUrl}/api/v1/workflow-runs/${encodeURIComponent(runId)}/cancel`,
    WorkflowRunDetailSchema,
    { method: "POST" },
  );
}

export async function fetchApprovals(
  apiBaseUrl: string,
  params: ApprovalFilterParams = {},
  signal?: AbortSignal,
) {
  const search = new URLSearchParams();
  if (params.status) {
    search.set("status", params.status);
  }
  if (typeof params.limit === "number") {
    search.set("limit", String(params.limit));
  }
  const query = search.toString();
  return requestJson(
    `${apiBaseUrl}/api/v1/approvals${query ? `?${query}` : ""}`,
    ApprovalListResponseSchema,
    { signal },
  );
}

export async function decideApproval(
  apiBaseUrl: string,
  approvalId: string,
  decision: "approved" | "rejected",
  note?: string,
  decidedBy = "owner",
) {
  return requestJson(
    `${apiBaseUrl}/api/v1/approvals/${encodeURIComponent(approvalId)}/decide`,
    ApprovalDecisionResponseSchema,
    {
      method: "POST",
      body: JSON.stringify({
        decision,
        decided_by: decidedBy,
        ...(note && note.trim() ? { note: note.trim() } : {}),
      }),
    },
  );
}
