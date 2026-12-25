import { afterEach, describe, expect, it, vi } from "vitest";

import {
  AuditApiError,
  buildAuditLogsUrl,
  fetchAuditLogs,
} from "@/shared/lib/audit-client";

describe("audit-client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("builds filtered URL omitting blank params", () => {
    const url = buildAuditLogsUrl("http://127.0.0.1:8000", {
      event_type: "agent.dry_run",
      outcome: "   ",
      resource_type: "agent",
      correlation_id: "corr-1",
      limit: 10,
      offset: 20,
    });
    expect(url).toBe(
      "http://127.0.0.1:8000/api/v1/audit-logs?event_type=agent.dry_run&resource_type=agent&correlation_id=corr-1&limit=10&offset=20",
    );
  });

  it("parses paginated audit log response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          items: [
            {
              id: "aud-1",
              event_type: "model_gateway.provider_tested",
              actor_type: "user",
              actor_id: "local-owner",
              resource_type: "provider",
              resource_id: "lm-studio",
              outcome: "ok",
              correlation_id: "corr-gw-1",
              details_json: { latency_ms: 22 },
              created_at: "2026-12-25T17:00:00Z",
            },
          ],
          total: 1,
          limit: 25,
          offset: 0,
          has_more: false,
          facets: {
            event_types: ["model_gateway.provider_tested"],
            outcomes: ["ok"],
            resource_types: ["provider"],
          },
          correlation_id: "req-1",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const result = await fetchAuditLogs("http://127.0.0.1:8000");
    expect(result.total).toBe(1);
    expect(result.items[0]?.event_type).toBe("model_gateway.provider_tested");
    expect(result.has_more).toBe(false);
  });

  it("maps structured error responses into AuditApiError", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: "validation_error",
            message: "Request validation failed.",
            correlation_id: "req-err",
          },
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(
      fetchAuditLogs("http://127.0.0.1:8000", { outcome: "bad;DROP" }),
    ).rejects.toMatchObject<Partial<AuditApiError>>({
      code: "validation_error",
      status: 422,
      correlationId: "req-err",
    });
  });
});
