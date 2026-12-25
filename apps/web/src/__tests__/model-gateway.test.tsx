import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { ModelGateway } from "@/widgets/model-gateway/model-gateway";

describe("ModelGateway", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders providers, runs Demo generation, and displays 403 egress denials", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/v1/providers")) {
        return new Response(
          JSON.stringify({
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
              {
                slug: "openai",
                display_name: "OpenAI Cloud (Opt-in)",
                provider_type: "openai",
                base_url: "https://api.openai.com/v1",
                default_model: "gpt-4.1-mini",
                is_local: false,
                is_demo: false,
                egress_blocked: true,
                api_key_env_var: "OPENAI_API_KEY",
                key_configured: false,
              },
            ],
            correlation_id: "p1",
          }),
          { status: 200 },
        );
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
      expect(screen.getByText("Egress blocked")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /^Generate$/i }));
    await waitFor(() => {
      expect(screen.getByText("DEMO OUTPUT")).toBeInTheDocument();
      expect(screen.getByText(/Verified gateway output/i)).toBeInTheDocument();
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
});
