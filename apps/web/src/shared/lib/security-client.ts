import { z } from "zod";

export const PostureStatusSchema = z.enum(["pass", "warn", "fail", "info"]);
export type PostureStatus = z.infer<typeof PostureStatusSchema>;

export const SecurityPostureCheckSchema = z.object({
  id: z.string(),
  label: z.string(),
  status: PostureStatusSchema,
  value: z.string(),
  detail: z.string(),
});

export const SecurityOverviewResponseSchema = z.object({
  summary: z.object({
    pass_count: z.number(),
    warn_count: z.number(),
    fail_count: z.number(),
    info_count: z.number(),
  }),
  checks: z.array(SecurityPostureCheckSchema),
  config: z.object({
    environment: z.string(),
    deployment_profile: z.string(),
    demo_mode: z.boolean(),
    auth_required: z.boolean(),
    cookie_secure: z.boolean(),
    cookie_samesite: z.string(),
    cloud_egress_allowed: z.boolean(),
    github_egress_allowed: z.boolean(),
    outbound_secret_guard: z.boolean(),
    daily_cloud_token_limit: z.number(),
    daily_cloud_budget_usd: z.number(),
    cloud_fallback_providers: z.array(z.string()),
    github_repo: z.string(),
    github_token_configured: z.boolean(),
    providers_configured: z.record(z.string(), z.boolean()),
  }),
  policies: z.object({
    agent_allowed_scopes: z.array(z.string()),
    agent_blocked_scopes: z.array(z.string()),
    workflow_allowed_actions: z.array(z.string()),
    workflow_blocked_actions: z.array(z.string()),
    allowed_api_key_env_vars: z.array(z.string()),
    secret_guard_rules: z.array(z.string()),
  }),
  telemetry: z.object({
    available: z.boolean(),
    source: z.string(),
    counts: z
      .object({
        active_sessions: z.number(),
        locked_accounts: z.number(),
        failed_logins_24h: z.number(),
        security_alerts_24h: z.number(),
      })
      .nullable(),
    recent_alerts: z.array(
      z.object({
        event_type: z.string(),
        outcome: z.string(),
        resource_type: z.string(),
        correlation_id: z.string(),
        created_at: z.string(),
      }),
    ),
    note: z.string().nullable().optional(),
  }),
  correlation_id: z.string(),
});

export type SecurityOverviewResponse = z.infer<typeof SecurityOverviewResponseSchema>;

export const SecretScanPreviewResponseSchema = z.object({
  guard_enabled: z.boolean(),
  blocked: z.boolean(),
  matched_rules: z.array(z.string()),
  rules_checked: z.number(),
  input_length: z.number(),
  persisted: z.boolean(),
  correlation_id: z.string(),
});

export type SecretScanPreviewResponse = z.infer<typeof SecretScanPreviewResponseSchema>;

const ErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
});

export class SecurityApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "SecurityApiError";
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

async function parseError(response: Response): Promise<SecurityApiError> {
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
    return new SecurityApiError(code, message, response.status);
  }
  return new SecurityApiError(code, message, response.status);
}

export async function fetchSecurityOverview(): Promise<SecurityOverviewResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/security/overview`, {
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return SecurityOverviewResponseSchema.parse(await response.json());
}

export async function runSecretScanPreview(text: string): Promise<SecretScanPreviewResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/security/scan-preview`, {
    method: "POST",
    credentials: "include",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return SecretScanPreviewResponseSchema.parse(await response.json());
}
