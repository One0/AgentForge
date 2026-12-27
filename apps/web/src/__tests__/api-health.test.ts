import { describe, expect, it, vi } from "vitest";

import { fetchApiHealth } from "@/shared/lib/api-health";

describe("fetchApiHealth", () => {
  it("returns online when API returns a valid health payload", async () => {
    const validPayload = {
      status: "ok",
      service: "agentforge-api",
      version: "0.3.0",
      environment: "development",
      demo_mode: true,
      cloud_egress_allowed: false,
      checks: {
        api: "ok",
        database: "not_checked",
        lm_studio: "not_checked",
      },
      correlation_id: "abc123",
    };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify(validPayload), { status: 200 })),
    );

    const result = await fetchApiHealth("http://127.0.0.1:8000");
    expect(result.state).toBe("online");
    if (result.state === "online") {
      expect(result.payload.version).toBe("0.3.0");
      expect(result.payload.cloud_egress_allowed).toBe(false);
    }
    vi.unstubAllGlobals();
  });

  it("returns offline when payload is invalid or request fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: "ok" }), { status: 200 })),
    );
    const badSchema = await fetchApiHealth("http://127.0.0.1:8000");
    expect(badSchema).toEqual({ state: "offline", reason: "Invalid health payload" });

    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    const unreachable = await fetchApiHealth("http://127.0.0.1:8000");
    expect(unreachable).toEqual({ state: "offline", reason: "API unreachable" });

    vi.unstubAllGlobals();
  });
});
