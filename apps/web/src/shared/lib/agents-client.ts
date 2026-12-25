import { z } from "zod";

export const AgentSchema = z.object({
  id: z.string(),
  slug: z.string(),
  name: z.string(),
  role: z.string(),
  provider_slug: z.string(),
  model_name: z.string(),
  system_prompt: z.string(),
  max_tokens: z.number(),
  max_steps: z.number(),
  timeout_seconds: z.number(),
  permissions: z.array(z.string()),
  version: z.number(),
  created_at: z.string(),
  updated_at: z.string(),
});

export type Agent = z.infer<typeof AgentSchema>;

export const AgentListResponseSchema = z.object({
  agents: z.array(AgentSchema),
  allowed_permissions: z.array(z.string()),
  blocked_permissions: z.array(z.string()),
  correlation_id: z.string(),
});

export type AgentListResponse = z.infer<typeof AgentListResponseSchema>;

export const AgentDeleteResponseSchema = z.object({
  slug: z.string(),
  deleted: z.boolean(),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export const AgentRunSchema = z.object({
  id: z.string(),
  agent_id: z.string(),
  provider_slug: z.string(),
  status: z.string(),
  is_demo: z.boolean(),
  prompt_tokens: z.number().nullable(),
  completion_tokens: z.number().nullable(),
  latency_ms: z.number().nullable(),
  correlation_id: z.string(),
  result_summary_json: z.record(z.string(), z.unknown()).nullable(),
  created_at: z.string(),
});

export type AgentRun = z.infer<typeof AgentRunSchema>;

export const AgentRunListResponseSchema = z.object({
  agent_slug: z.string(),
  runs: z.array(AgentRunSchema),
  correlation_id: z.string(),
});

export const AgentDryRunResponseSchema = z.object({
  agent_slug: z.string(),
  provider_slug: z.string(),
  provider_type: z.string(),
  model: z.string(),
  status: z.string(),
  is_demo: z.boolean(),
  content: z.string(),
  prompt_tokens: z.number(),
  completion_tokens: z.number(),
  total_tokens: z.number(),
  latency_ms: z.number(),
  finish_reason: z.string(),
  effective_max_tokens: z.number(),
  run_persisted: z.boolean(),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export type AgentDryRunResponse = z.infer<typeof AgentDryRunResponseSchema>;

const ApiErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
});

export class AgentApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "AgentApiError";
    this.code = code;
    this.status = status;
  }
}

async function parseJsonOrThrow<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  if (!response.ok) {
    try {
      const errorBody: unknown = await response.json();
      const parsedErr = ApiErrorEnvelopeSchema.safeParse(errorBody);
      if (parsedErr.success) {
        throw new AgentApiError(
          parsedErr.data.error.code,
          parsedErr.data.error.message,
          response.status,
        );
      }
    } catch (error: unknown) {
      if (error instanceof AgentApiError) {
        throw error;
      }
    }
    throw new AgentApiError("http_error", `HTTP ${response.status}`, response.status);
  }

  const data: unknown = await response.json();
  const parsed = schema.safeParse(data);
  if (!parsed.success) {
    throw new AgentApiError("invalid_payload", "API returned an unexpected response shape.", 502);
  }
  return parsed.data;
}

export interface AgentCreateInput {
  slug: string;
  name: string;
  role: string;
  provider_slug: string;
  model_name?: string;
  system_prompt: string;
  max_tokens: number;
  max_steps: number;
  timeout_seconds: number;
  permissions: string[];
}

export interface AgentUpdateInput {
  name?: string;
  role?: string;
  provider_slug?: string;
  model_name?: string;
  system_prompt?: string;
  max_tokens?: number;
  max_steps?: number;
  timeout_seconds?: number;
  permissions?: string[];
}

export async function fetchAgents(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<AgentListResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/agents`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  return parseJsonOrThrow(response, AgentListResponseSchema);
}

export async function createAgent(apiBaseUrl: string, payload: AgentCreateInput): Promise<Agent> {
  const response = await fetch(`${apiBaseUrl}/api/v1/agents`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow(response, AgentSchema);
}

export async function updateAgent(
  apiBaseUrl: string,
  slug: string,
  payload: AgentUpdateInput,
): Promise<Agent> {
  const response = await fetch(`${apiBaseUrl}/api/v1/agents/${encodeURIComponent(slug)}`, {
    method: "PATCH",
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow(response, AgentSchema);
}

export async function deleteAgent(apiBaseUrl: string, slug: string): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/agents/${encodeURIComponent(slug)}`, {
    method: "DELETE",
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  await parseJsonOrThrow(response, AgentDeleteResponseSchema);
}

export async function fetchAgentRuns(
  apiBaseUrl: string,
  slug: string,
  signal?: AbortSignal,
): Promise<AgentRun[]> {
  const response = await fetch(
    `${apiBaseUrl}/api/v1/agents/${encodeURIComponent(slug)}/runs?limit=15`,
    {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    },
  );
  const parsed = await parseJsonOrThrow(response, AgentRunListResponseSchema);
  return parsed.runs;
}

export async function dryRunAgent(
  apiBaseUrl: string,
  slug: string,
  taskPrompt: string,
  maxTokens?: number,
): Promise<AgentDryRunResponse> {
  const body: { task_prompt: string; max_tokens?: number } = { task_prompt: taskPrompt };
  if (typeof maxTokens === "number") {
    body.max_tokens = maxTokens;
  }
  const response = await fetch(`${apiBaseUrl}/api/v1/agents/${encodeURIComponent(slug)}/dry-run`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return parseJsonOrThrow(response, AgentDryRunResponseSchema);
}
