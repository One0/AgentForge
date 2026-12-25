import { z } from "zod";

export const AuthRoleSchema = z.enum(["viewer", "operator", "admin"]);
export const AuthModeSchema = z.enum(["session", "local_loopback", "anonymous"]);
export const DeploymentProfileSchema = z.enum(["local", "cloud"]);

export const AuthUserSchema = z.object({
  id: z.string(),
  username: z.string(),
  display_name: z.string(),
  role: AuthRoleSchema,
  is_active: z.boolean(),
  last_login_at: z.string().nullable().optional(),
  created_at: z.string().nullable().optional(),
});

export const AuthMeResponseSchema = z.object({
  deployment_profile: DeploymentProfileSchema,
  auth_required: z.boolean(),
  authenticated: z.boolean(),
  auth_mode: AuthModeSchema,
  cookie_secure: z.boolean(),
  user: AuthUserSchema.nullable().optional(),
  correlation_id: z.string(),
});

export const LoginResponseSchema = z.object({
  authenticated: z.boolean(),
  user: AuthUserSchema,
  expires_at: z.string(),
  correlation_id: z.string(),
});

export const LogoutResponseSchema = z.object({
  revoked: z.boolean(),
  correlation_id: z.string(),
});

export const LogoutAllResponseSchema = z.object({
  sessions_revoked: z.number().int().nonnegative(),
  correlation_id: z.string(),
});

export type AuthUser = z.infer<typeof AuthUserSchema>;
export type AuthMeResponse = z.infer<typeof AuthMeResponseSchema>;
export type LoginResponse = z.infer<typeof LoginResponseSchema>;

const ApiErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    correlation_id: z.string().optional(),
  }),
});

export class AuthApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly correlationId?: string;

  constructor(message: string, code: string, status: number, correlationId?: string) {
    super(message);
    this.name = "AuthApiError";
    this.code = code;
    this.status = status;
    this.correlationId = correlationId;
  }
}

async function parseAuthResponse<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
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
      throw new AuthApiError(
        parsedErr.data.error.message,
        parsedErr.data.error.code,
        response.status,
        parsedErr.data.error.correlation_id,
      );
    }
    throw new AuthApiError(
      `Request failed with HTTP ${response.status}.`,
      "http_error",
      response.status,
    );
  }

  return schema.parse(jsonBody);
}

export async function fetchAuthMe(
  apiBaseUrl: string,
  signal?: AbortSignal,
): Promise<AuthMeResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/me`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });
  return parseAuthResponse(response, AuthMeResponseSchema);
}

export async function loginUser(
  apiBaseUrl: string,
  credentials: { username: string; password: string },
): Promise<LoginResponse> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(credentials),
  });
  return parseAuthResponse(response, LoginResponseSchema);
}

export async function logoutUser(apiBaseUrl: string): Promise<boolean> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/logout`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  const parsed = await parseAuthResponse(response, LogoutResponseSchema);
  return parsed.revoked;
}

export async function logoutAllSessions(apiBaseUrl: string): Promise<number> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/logout-all`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  const parsed = await parseAuthResponse(response, LogoutAllResponseSchema);
  return parsed.sessions_revoked;
}
