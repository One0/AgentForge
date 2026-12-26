import { z } from "zod";

export const OrchestrationModeSchema = z.enum(["sequential", "supervisor"]);
export type OrchestrationMode = z.infer<typeof OrchestrationModeSchema>;

export const TeamRoleSchema = z.enum(["lead", "reviewer", "specialist", "verifier"]);
export type TeamRole = z.infer<typeof TeamRoleSchema>;

export const TurnStageSchema = z.enum(["sequential", "plan", "specialist", "synthesis"]);
export type TurnStage = z.infer<typeof TurnStageSchema>;

export const TeamMemberSchema = z.object({
  id: z.string(),
  agent_id: z.string(),
  agent_slug: z.string(),
  agent_name: z.string(),
  agent_role: z.string(),
  provider_slug: z.string(),
  model_name: z.string(),
  team_role: TeamRoleSchema,
  step_order: z.number(),
  is_required: z.boolean(),
});

export type TeamMember = z.infer<typeof TeamMemberSchema>;

export const TeamSchema = z.object({
  id: z.string(),
  slug: z.string(),
  name: z.string(),
  description: z.string().nullable(),
  orchestration_mode: OrchestrationModeSchema,
  max_turns: z.number(),
  max_tokens_per_turn: z.number(),
  timeout_seconds: z.number(),
  version: z.number(),
  members: z.array(TeamMemberSchema),
  created_at: z.string(),
  updated_at: z.string(),
});

export type Team = z.infer<typeof TeamSchema>;

export const TeamListResponseSchema = z.object({
  teams: z.array(TeamSchema),
  allowed_modes: z.array(OrchestrationModeSchema),
  allowed_roles: z.array(TeamRoleSchema),
  max_members: z.number(),
  correlation_id: z.string(),
});

export type TeamListResponse = z.infer<typeof TeamListResponseSchema>;

export const TeamDeleteResponseSchema = z.object({
  slug: z.string(),
  deleted: z.boolean(),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export const TeamTurnSchema = z.object({
  turn_index: z.number(),
  stage: TurnStageSchema,
  agent_slug: z.string(),
  team_role: TeamRoleSchema,
  provider_slug: z.string(),
  provider_type: z.string(),
  model: z.string(),
  is_demo: z.boolean(),
  content: z.string(),
  prompt_tokens: z.number(),
  completion_tokens: z.number(),
  total_tokens: z.number(),
  latency_ms: z.number(),
  finish_reason: z.string(),
  effective_max_tokens: z.number(),
});

export type TeamTurn = z.infer<typeof TeamTurnSchema>;

export const TeamRunRecordSchema = z.object({
  id: z.string(),
  team_id: z.string(),
  orchestration_mode: OrchestrationModeSchema,
  status: z.string(),
  is_demo: z.boolean(),
  total_prompt_tokens: z.number(),
  total_completion_tokens: z.number(),
  total_tokens: z.number(),
  total_latency_ms: z.number(),
  turns_executed: z.number(),
  correlation_id: z.string(),
  transcript_summary_json: z.record(z.string(), z.unknown()).nullable(),
  created_at: z.string(),
});

export type TeamRunRecord = z.infer<typeof TeamRunRecordSchema>;

export const TeamRunListResponseSchema = z.object({
  team_slug: z.string(),
  runs: z.array(TeamRunRecordSchema),
  correlation_id: z.string(),
});

export const TeamRunResponseSchema = z.object({
  team_slug: z.string(),
  orchestration_mode: OrchestrationModeSchema,
  status: z.string(),
  is_demo: z.boolean(),
  turns_executed: z.number(),
  total_prompt_tokens: z.number(),
  total_completion_tokens: z.number(),
  total_tokens: z.number(),
  total_latency_ms: z.number(),
  turns: z.array(TeamTurnSchema),
  run_persisted: z.boolean(),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export type TeamRunResponse = z.infer<typeof TeamRunResponseSchema>;

export interface TeamMemberPayload {
  agent_slug: string;
  team_role: TeamRole;
  step_order: number;
  is_required: boolean;
}

export interface CreateTeamPayload {
  slug: string;
  name: string;
  description?: string;
  orchestration_mode: OrchestrationMode;
  max_turns: number;
  max_tokens_per_turn: number;
  timeout_seconds: number;
  members: TeamMemberPayload[];
}

export interface RunTeamPayload {
  task_prompt: string;
  max_tokens_per_turn?: number;
  temperature: number;
}

const ErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
});

export class TeamApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "TeamApiError";
    this.code = code;
    this.status = status;
  }
}

function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (configured) {
    return configured.replace(/\/+$/, "");
  }
  return "http://127.0.0.1:8000";
}

async function requestJson<T>(
  path: string,
  schema: z.ZodType<T>,
  init?: RequestInit,
): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  headers.set("Accept", "application/json");

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    credentials: "include",
    headers,
  });

  if (!response.ok) {
    let code = `http_${response.status}`;
    let message = `Request failed with status ${response.status}.`;
    try {
      const payload = await response.json();
      const parsed = ErrorEnvelopeSchema.safeParse(payload);
      if (parsed.success) {
        code = parsed.data.error.code;
        message = parsed.data.error.message;
      }
    } catch {
      // keep fallback error message
    }
    throw new TeamApiError(code, message, response.status);
  }

  const data = await response.json();
  return schema.parse(data);
}

export function fetchTeams(): Promise<TeamListResponse> {
  return requestJson("/api/v1/teams", TeamListResponseSchema);
}

export function createTeam(payload: CreateTeamPayload): Promise<Team> {
  return requestJson("/api/v1/teams", TeamSchema, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteTeam(slug: string): Promise<z.infer<typeof TeamDeleteResponseSchema>> {
  return requestJson(`/api/v1/teams/${encodeURIComponent(slug)}`, TeamDeleteResponseSchema, {
    method: "DELETE",
  });
}

export function fetchTeamRuns(slug: string, limit = 15): Promise<TeamRunRecord[]> {
  return requestJson(
    `/api/v1/teams/${encodeURIComponent(slug)}/runs?limit=${limit}`,
    TeamRunListResponseSchema,
  ).then((res) => res.runs);
}

export function runTeam(slug: string, payload: RunTeamPayload): Promise<TeamRunResponse> {
  return requestJson(`/api/v1/teams/${encodeURIComponent(slug)}/run`, TeamRunResponseSchema, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
