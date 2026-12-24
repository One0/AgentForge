import { afterEach, describe, expect, it, vi } from "vitest";

import {
  GatewayApiError,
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
