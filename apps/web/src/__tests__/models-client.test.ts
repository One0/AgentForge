import { afterEach, describe, expect, it, vi } from "vitest";

import {
  GatewayApiError,
  fetchBudgetStatus,
  fetchProviders,
  generateCompletion,
} from "@/shared/lib/models-client";

const BASE = "http://127.0.0.1:8000";

describe("models-client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("parses valid provider list payloads", async () => {
    const payload = {
      cloud_egress_allowed: false,
      providers: [
        {
          slug: "demo",
          display_name: "Demo Mode (Offline)",
          provider_type: "demo",
          base_url: null,
          default_model: "demo/deterministic-v1",
          is_local: true,
          is_demo: true,
          egress_blocked: false,
          api_key_env_var: null,
          key_configured: true,
        },
      ],
      correlation_id: "c1",
    };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 })),
    );

    const result = await fetchProviders(BASE);
    expect(result.cloud_egress_allowed).toBe(false);
    expect(result.providers[0]?.slug).toBe("demo");
  });

  it("fetches budget-status with credentials: include", async () => {
    const budgetPayload = {
      date_utc: "2026-12-26",
      tokens_used: 1500,
      daily_token_limit: 200000,
      tokens_remaining: 198500,
      estimated_cost_usd: 0.0025,
      daily_budget_usd: 2.0,
      budget_remaining_usd: 1.9975,
      request_count: 2,
      persistent: true,
      source: "mysql_audit_logs",
      cloud_fallback_providers: ["anthropic"],
      pricing_note: "Estimated costs use approximate reference rates.",
      correlation_id: "b1",
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify(budgetPayload), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await fetchBudgetStatus(BASE);
    expect(result.tokens_used).toBe(1500);
    expect(result.cloud_fallback_providers).toEqual(["anthropic"]);
    expect(fetchMock).toHaveBeenCalledWith(
      `${BASE}/api/v1/models/budget-status`,
      expect.objectContaining({ credentials: "include", method: "GET" }),
    );
  });

  it("sends fallback_providers and parses cost/routing telemetry", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          provider_slug: "anthropic",
          provider_type: "anthropic",
          model: "claude-sonnet-4-5",
          is_demo: false,
          content: "Fallback OK.",
          usage: { prompt_tokens: 100, completion_tokens: 50, total_tokens: 150 },
          latency_ms: 420,
          finish_reason: "end_turn",
          estimated_cost_usd: 0.00105,
          pricing_source: "reference_default",
          routing_attempt: 2,
          routed_from: "openai",
          fallback_reason: "provider_timeout",
          audit_persisted: true,
          correlation_id: "g-fb",
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const result = await generateCompletion(BASE, {
      provider_slug: "openai",
      prompt: "Summarize ADR-0007.",
      max_tokens: 200,
      temperature: 0.2,
      fallback_providers: ["anthropic", "gemini"],
      max_estimated_cost_usd: 0.05,
    });

    expect(result.routed_from).toBe("openai");
    expect(result.routing_attempt).toBe(2);
    expect(result.estimated_cost_usd).toBe(0.00105);
    expect(result.fallback_reason).toBe("provider_timeout");

    const requestInit = fetchMock.mock.calls[0]?.[1] as RequestInit | undefined;
    expect(requestInit?.credentials).toBe("include");
    expect(JSON.parse(String(requestInit?.body))).toMatchObject({
      provider_slug: "openai",
      fallback_providers: ["anthropic", "gemini"],
      max_estimated_cost_usd: 0.05,
    });
  });

  it("surfaces structured 403 cloud_egress_denied errors honestly", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "cloud_egress_denied",
              message: "Cloud egress is disabled by default.",
              correlation_id: "e1",
            },
          }),
          { status: 403 },
        ),
      ),
    );

    await expect(
      generateCompletion(BASE, {
        provider_slug: "openai",
        prompt: "hello",
        max_tokens: 64,
        temperature: 0.2,
      }),
    ).rejects.toMatchObject({
      name: "GatewayApiError",
      code: "cloud_egress_denied",
      status: 403,
    });
  });

  it("throws GatewayApiError on invalid response payloads", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ bad: true }), { status: 200 })),
    );

    await expect(fetchProviders(BASE)).rejects.toBeInstanceOf(GatewayApiError);
  });
});
