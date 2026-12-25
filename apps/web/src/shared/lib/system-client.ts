import { z } from "zod";

const CheckStateSchema = z.enum(["ok", "error", "not_configured", "not_checked"]);
const EnvironmentSchema = z.enum(["development", "test", "production"]);

export const ReadinessResponseSchema = z.object({
  status: z.enum(["ok", "degraded"]),
  ready: z.boolean(),
  service: z.string(),
  version: z.string(),
  environment: EnvironmentSchema,
  demo_mode: z.boolean(),
  checks: z.object({
    api: CheckStateSchema,
    database: CheckStateSchema,
    lm_studio: CheckStateSchema,
  }),
  correlation_id: z.string(),
});

export type ReadinessResponse = z.infer<typeof ReadinessResponseSchema>;

export const SystemStatusResponseSchema = z.object({
  service: z.string(),
  version: z.string(),
  environment: EnvironmentSchema,
  demo_mode: z.boolean(),
  cloud_egress_allowed: z.boolean(),
  lm_studio_default_model: z.string(),
  providers_configured: z.object({
    lm_studio: z.boolean(),
    openai: z.boolean(),
    anthropic: z.boolean(),
    gemini: z.boolean(),
  }),
  database_password_configured: z.boolean(),
  correlation_id: z.string(),
});

export type SystemStatusResponse = z.infer<typeof SystemStatusResponseSchema>;

export type ApiReadinessState =
  | { state: "checking" }
  | { state: "ready"; payload: ReadinessResponse }
  | { state: "not_ready"; payload: ReadinessResponse }
  | { state: "offline"; reason: string };

export type ApiSystemStatusState =
  | { state: "checking" }
  | { state: "ok"; payload: SystemStatusResponse }
  | { state: "offline"; reason: string };

function isAbortError(error: unknown): boolean {
  return (
    (error instanceof DOMException || error instanceof Error) && error.name === "AbortError"
  );
}

export async function fetchApiReadiness(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<ApiReadinessState> {
  try {
    const response = await fetch(`${apiBaseUrl}/health/ready`, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    });

    if (response.status !== 200 && response.status !== 503) {
      return { state: "offline", reason: `HTTP ${response.status}` };
    }

    const data: unknown = await response.json();
    const parsed = ReadinessResponseSchema.safeParse(data);
    if (!parsed.success) {
      return { state: "offline", reason: "Invalid readiness payload" };
    }

    return parsed.data.ready
      ? { state: "ready", payload: parsed.data }
      : { state: "not_ready", payload: parsed.data };
  } catch (error: unknown) {
    if (isAbortError(error)) {
      return { state: "checking" };
    }
    return { state: "offline", reason: "API unreachable" };
  }
}

export async function fetchSystemStatus(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<ApiSystemStatusState> {
  try {
    const response = await fetch(`${apiBaseUrl}/api/v1/system/status`, {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    });

    if (!response.ok) {
      return { state: "offline", reason: `HTTP ${response.status}` };
    }

    const data: unknown = await response.json();
    const parsed = SystemStatusResponseSchema.safeParse(data);
    if (!parsed.success) {
      return { state: "offline", reason: "Invalid status payload" };
    }

    return { state: "ok", payload: parsed.data };
  } catch (error: unknown) {
    if (isAbortError(error)) {
      return { state: "checking" };
    }
    return { state: "offline", reason: "API unreachable" };
  }
}
