import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { ModelGateway } from "@/widgets/model-gateway/model-gateway";

function buildProvidersResponse(cloudEnabled: boolean) {
  return {
    cloud_egress_allowed: cloudEnabled,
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
      {
        slug: "openai",
        display_name: "OpenAI Cloud (Opt-in)",
        provider_type: "openai",
        base_url: "https://api.openai.com/v1",
        default_model: "gpt-4.1-mini",
        is_local: false,
        is_demo: false,
        egress_blocked: !cloudEnabled,
        api_key_env_var: "OPENAI_API_KEY",
        key_configured: cloudEnabled,
      },
      {
        slug: "anthropic",
        display_name: "Anthropic Claude (Opt-in)",
        provider_type: "anthropic",
        base_url: "https://api.anthropic.com/v1",
        default_model: "claude-sonnet-4-5",
        is_local: false,
        is_demo: false,
        egress_blocked: !cloudEnabled,
        api_key_env_var: "ANTHROPIC_API_KEY",
        key_configured: cloudEnabled,
      },
    ],
    correlation_id: "p1",
  };
}

function buildBudgetResponse() {
  return {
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
    cloud_fallback_providers: [],
    pricing_note: "Estimated costs use approximate configurable reference rates.",
    correlation_id: "b1",
  };
}

describe("ModelGateway", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders budget status, providers, runs Demo generation, and displays 403 egress denials", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/v1/models/budget-status")) {
        return new Response(JSON.stringify(buildBudgetResponse()), { status: 200 });
      }
      if (url.endsWith("/api/v1/providers")) {
        return new Response(JSON.stringify(buildProvidersResponse(false)), { status: 200 });
      }
      if (url.endsWith("/api/v1/models/generate") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            provider_slug: "demo",
            provider_type: "demo",
            model: "demo/deterministic-v1",
            is_demo: true,
            content: "[DEMO MODE] Verified gateway output.",
            usage: { prompt_tokens: 5, completion_tokens: 4, total_tokens: 9 },
            latency_ms: 8,
            finish_reason: "stop",
            estimated_cost_usd: 0,
            pricing_source: "local_zero_cost",
            routing_attempt: 1,
            routed_from: null,
            fallback_reason: null,
            audit_persisted: false,
            correlation_id: "g1",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/providers/openai/test") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            error: {
              code: "cloud_egress_denied",
              message: "Cloud egress is disabled by default.",
            },
          }),
          { status: 403 },
        );
      }
      return new Response("", { status: 404 });
    });

    vi.stubGlobal("fetch", fetchMock);

    render(
      <QueryProvider>
        <ModelGateway />
      </QueryProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Demo Mode (Offline)")).toBeInTheDocument();
      expect(screen.getByText("1,500 / 200,000")).toBeInTheDocument();
      expect(screen.getByText("$0.0025 / $2.00")).toBeInTheDocument();
      expect(screen.getAllByText("Egress blocked").length).toBeGreaterThanOrEqual(1);
    });

    fireEvent.click(screen.getByRole("button", { name: /^Generate$/i }));
    await waitFor(() => {
      expect(screen.getByText("DEMO OUTPUT")).toBeInTheDocument();
      expect(screen.getByText(/Verified gateway output/i)).toBeInTheDocument();
      expect(screen.getByText("local_zero_cost")).toBeInTheDocument();
    });

    const testButtons = screen.getAllByRole("button", { name: /^Test$/i });
    const openaiTestButton = testButtons[1];
    if (openaiTestButton) {
      fireEvent.click(openaiTestButton);
    }
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/cloud_egress_denied/i);
    });
  });

  it("submits cloud fallback chain and per-request cost cap, renders routing telemetry, and surfaces 429 budget error", async () => {
    const sentBodies: Array<Record<string, unknown>> = [];
    let attemptNumber = 0;

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/v1/models/budget-status")) {
        return new Response(JSON.stringify(buildBudgetResponse()), { status: 200 });
      }
      if (url.endsWith("/api/v1/providers")) {
        return new Response(JSON.stringify(buildProvidersResponse(true)), { status: 200 });
      }
      if (url.endsWith("/api/v1/models/generate") && init?.method === "POST") {
        attemptNumber += 1;
        sentBodies.push(JSON.parse(String(init.body)) as Record<string, unknown>);
        if (attemptNumber === 1) {
          return new Response(
            JSON.stringify({
              provider_slug: "anthropic",
              provider_type: "anthropic",
              model: "claude-sonnet-4-5",
              is_demo: false,
              content: "Routed cleanly.",
              usage: { prompt_tokens: 100, completion_tokens: 50, total_tokens: 150 },
              latency_ms: 350,
              finish_reason: "end_turn",
              estimated_cost_usd: 0.00105,
              pricing_source: "reference_default",
              routing_attempt: 2,
              routed_from: "openai",
              fallback_reason: "provider_timeout",
              audit_persisted: true,
              correlation_id: "g2",
            }),
            { status: 200 },
          );
        }
        return new Response(
          JSON.stringify({
            error: {
              code: "cloud_budget_exceeded",
              message: "Projected spend would exceed the configured daily UTC cloud budget.",
            },
          }),
          { status: 429 },
        );
      }
      return new Response("", { status: 404 });
    });

    vi.stubGlobal("fetch", fetchMock);

    render(
      <QueryProvider>
        <ModelGateway />
      </QueryProvider>,
    );

    await screen.findByText("OpenAI Cloud (Opt-in)");
    const selectButtons = screen.getAllByRole("button", { name: /^Select$/i });
    const openaiSelect = selectButtons[0];
    if (openaiSelect) {
      fireEvent.click(openaiSelect);
    }

    fireEvent.click(screen.getByRole("checkbox", { name: /Fallback to anthropic/i }));
    fireEvent.change(screen.getByLabelText(/Max cost per request/i), {
      target: { value: "0.05" },
    });

    fireEvent.click(screen.getByRole("button", { name: /^Generate$/i }));
    await waitFor(() => {
      expect(screen.getByText("Routed cleanly.")).toBeInTheDocument();
      expect(screen.getByText("$0.00105")).toBeInTheDocument();
      expect(screen.getByText("reference_default")).toBeInTheDocument();
      expect(screen.getByText(/attempt=2 · reason=provider_timeout/i)).toBeInTheDocument();
    });

    expect(sentBodies[0]).toMatchObject({
      provider_slug: "openai",
      fallback_providers: ["anthropic"],
      max_estimated_cost_usd: 0.05,
    });

    fireEvent.click(screen.getByRole("button", { name: /^Generate$/i }));
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/cloud_budget_exceeded/i);
    });
  });
});
