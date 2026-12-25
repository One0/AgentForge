import { z } from "zod";

export const ProviderInfoSchema = z.object({
  slug: z.string(),
  display_name: z.string(),
  provider_type: z.string(),
  base_url: z.string().nullable(),
  default_model: z.string(),
  is_local: z.boolean(),
  is_demo: z.boolean(),
  egress_blocked: z.boolean(),
  api_key_env_var: z.string().nullable(),
  key_configured: z.boolean(),
});

export type ProviderInfo = z.infer<typeof ProviderInfoSchema>;

export const ProviderListResponseSchema = z.object({
  cloud_egress_allowed: z.boolean(),
  providers: z.array(ProviderInfoSchema),
  correlation_id: z.string(),
});

export type ProviderListResponse = z.infer<typeof ProviderListResponseSchema>;

export const ProviderTestResponseSchema = z.object({
  provider_slug: z.string(),
  provider_type: z.string(),
  status: z.enum(["ok", "unreachable", "error"]),
  is_local: z.boolean(),
  is_demo: z.boolean(),
  latency_ms: z.number(),
  message: z.string(),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export type ProviderTestResponse = z.infer<typeof ProviderTestResponseSchema>;

export const ModelListResponseSchema = z.object({
  provider_slug: z.string(),
  models: z.array(
    z.object({
      id: z.string(),
      owned_by: z.string().nullable().optional(),
    }),
  ),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export type ModelListResponse = z.infer<typeof ModelListResponseSchema>;

export const GenerateResponseSchema = z.object({
  provider_slug: z.string(),
  provider_type: z.string(),
  model: z.string(),
  is_demo: z.boolean(),
  content: z.string(),
  usage: z.object({
    prompt_tokens: z.number(),
    completion_tokens: z.number(),
    total_tokens: z.number(),
  }),
  latency_ms: z.number(),
  finish_reason: z.string(),
  estimated_cost_usd: z.number().nonnegative().default(0),
  pricing_source: z.string().default("local_zero_cost"),
  routing_attempt: z.number().int().positive().default(1),
  routed_from: z.string().nullable().default(null),
  fallback_reason: z.string().nullable().default(null),
  audit_persisted: z.boolean(),
  correlation_id: z.string(),
});

export type GenerateResponse = z.infer<typeof GenerateResponseSchema>;

export const BudgetStatusResponseSchema = z.object({
  date_utc: z.string(),
  tokens_used: z.number().int().nonnegative(),
  daily_token_limit: z.number().int().positive(),
  tokens_remaining: z.number().int().nonnegative(),
  estimated_cost_usd: z.number().nonnegative(),
  daily_budget_usd: z.number().positive(),
  budget_remaining_usd: z.number().nonnegative(),
  request_count: z.number().int().nonnegative(),
  persistent: z.boolean(),
  source: z.enum([
    "mysql_audit_logs",
    "unavailable_db_unconfigured",
    "unavailable_db_error",
  ]),
  cloud_fallback_providers: z.array(z.string()),
  pricing_note: z.string(),
  correlation_id: z.string(),
});

export type BudgetStatusResponse = z.infer<typeof BudgetStatusResponseSchema>;

const ApiErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    correlation_id: z.string().optional(),
  }),
});

export class GatewayApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "GatewayApiError";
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
        throw new GatewayApiError(
          parsedErr.data.error.code,
          parsedErr.data.error.message,
          response.status,
        );
      }
    } catch (error: unknown) {
      if (error instanceof GatewayApiError) {
        throw error;
      }
    }
    throw new GatewayApiError("http_error", `HTTP ${response.status}`, response.status);
  }

  const data: unknown = await response.json();
  const parsed = schema.safeParse(data);
  if (!parsed.success) {
    throw new GatewayApiError("invalid_payload", "API returned an unexpected response shape.", 502);
  }
  return parsed.data;
}

export async function fetchProviders(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<ProviderListResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/providers`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  return parseJsonOrThrow(response, ProviderListResponseSchema);
}

export async function fetchBudgetStatus(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<BudgetStatusResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/models/budget-status`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  return parseJsonOrThrow(response, BudgetStatusResponseSchema);
}

export async function testProviderConnection(
  apiBaseUrl: string,
  slug: string,
): Promise<ProviderTestResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/providers/${encodeURIComponent(slug)}/test`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  return parseJsonOrThrow(response, ProviderTestResponseSchema);
}

export async function fetchProviderModels(
  apiBaseUrl: string,
  slug: string,
): Promise<ModelListResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/providers/${encodeURIComponent(slug)}/models`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });
  return parseJsonOrThrow(response, ModelListResponseSchema);
}

export interface GeneratePayload {
  provider_slug: string;
  model?: string;
  prompt: string;
  system_prompt?: string;
  max_tokens: number;
  temperature: number;
  fallback_providers?: string[];
  max_estimated_cost_usd?: number;
}

export async function generateCompletion(
  apiBaseUrl: string,
  payload: GeneratePayload,
): Promise<GenerateResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/models/generate`, {
    method: "POST",
    credentials: "include",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow(response, GenerateResponseSchema);
}
