import { z } from "zod";

export const AuditLogItemSchema = z.object({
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

export const AuditLogFacetsSchema = z.object({
  event_types: z.array(z.string()),
  outcomes: z.array(z.string()),
  resource_types: z.array(z.string()),
});

export const AuditLogListResponseSchema = z.object({
  items: z.array(AuditLogItemSchema),
  total: z.number().int().nonnegative(),
  limit: z.number().int().positive(),
  offset: z.number().int().nonnegative(),
  has_more: z.boolean(),
  facets: AuditLogFacetsSchema,
  correlation_id: z.string(),
});

export type AuditLogItem = z.infer<typeof AuditLogItemSchema>;
export type AuditLogListResponse = z.infer<typeof AuditLogListResponseSchema>;

export interface AuditLogFilterParams {
  event_type?: string;
  outcome?: string;
  resource_type?: string;
  correlation_id?: string;
  limit?: number;
  offset?: number;
}

const ApiErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    correlation_id: z.string().optional(),
  }),
});

export class AuditApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly correlationId?: string;

  constructor(message: string, code: string, status: number, correlationId?: string) {
    super(message);
    this.name = "AuditApiError";
    this.code = code;
    this.status = status;
    this.correlationId = correlationId;
  }
}

export function buildAuditLogsUrl(apiBaseUrl: string, params: AuditLogFilterParams = {}): string {
  const search = new URLSearchParams();
  if (params.event_type && params.event_type.trim()) {
    search.set("event_type", params.event_type.trim());
  }
  if (params.outcome && params.outcome.trim()) {
    search.set("outcome", params.outcome.trim());
  }
  if (params.resource_type && params.resource_type.trim()) {
    search.set("resource_type", params.resource_type.trim());
  }
  if (params.correlation_id && params.correlation_id.trim()) {
    search.set("correlation_id", params.correlation_id.trim());
  }
  if (typeof params.limit === "number") {
    search.set("limit", String(params.limit));
  }
  if (typeof params.offset === "number") {
    search.set("offset", String(params.offset));
  }
  const queryString = search.toString();
  return `${apiBaseUrl}/api/v1/audit-logs${queryString ? `?${queryString}` : ""}`;
}

export async function fetchAuditLogs(
  apiBaseUrl: string,
  params: AuditLogFilterParams = {},
  signal?: AbortSignal,
): Promise<AuditLogListResponse> {
  const url = buildAuditLogsUrl(apiBaseUrl, params);
  const response = await fetch(url, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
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
      throw new AuditApiError(
        parsedErr.data.error.message,
        parsedErr.data.error.code,
        response.status,
        parsedErr.data.error.correlation_id,
      );
    }
    throw new AuditApiError(
      `Request failed with HTTP ${response.status}.`,
      "http_error",
      response.status,
    );
  }

  return AuditLogListResponseSchema.parse(jsonBody);
}
