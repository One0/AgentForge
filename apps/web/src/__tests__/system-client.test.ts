import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchApiReadiness, fetchSystemStatus } from "@/shared/lib/system-client";

const BASE_URL = "http://127.0.0.1:8000";

describe("system-client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("handles /health/ready 200 ready and 503 not_ready responses honestly", async () => {
    const readyPayload = {
      status: "ok",
      ready: true,
      service: "agentforge-api",
      version: "0.2.0",
      environment: "development",
      demo_mode: true,
      checks: { api: "ok", database: "ok", lm_studio: "not_checked" },
      correlation_id: "r1",
    };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify(readyPayload), { status: 200 })),
    );
    expect(await fetchApiReadiness(BASE_URL)).toEqual({ state: "ready", payload: readyPayload });

    const notReadyPayload = {
      ...readyPayload,
      status: "degraded",
      ready: false,
      demo_mode: false,
      checks: { api: "ok", database: "error", lm_studio: "not_checked" },
    };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify(notReadyPayload), { status: 503 })),
    );
    expect(await fetchApiReadiness(BASE_URL)).toEqual({
      state: "not_ready",
      payload: notReadyPayload,
    });
  });

  it("returns offline on invalid /health/ready payload or unexpected status", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 })),
    );
    expect(await fetchApiReadiness(BASE_URL)).toEqual({
      state: "offline",
      reason: "Invalid readiness payload",
    });

    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("", { status: 502 })));
    expect(await fetchApiReadiness(BASE_URL)).toEqual({ state: "offline", reason: "HTTP 502" });
  });

  it("validates /api/v1/system/status payload and handles network failure", async () => {
    const statusPayload = {
      service: "agentforge-api",
      version: "0.2.0",
      environment: "development",
      demo_mode: true,
      cloud_egress_allowed: false,
      lm_studio_default_model: "nvidia/nemotron-3-nano-4b",
      providers_configured: {
        lm_studio: true,
        openai: false,
        anthropic: false,
        gemini: false,
      },
      database_password_configured: true,
      correlation_id: "s1",
    };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify(statusPayload), { status: 200 })),
    );
    expect(await fetchSystemStatus(BASE_URL)).toEqual({ state: "ok", payload: statusPayload });

    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    expect(await fetchSystemStatus(BASE_URL)).toEqual({
      state: "offline",
      reason: "API unreachable",
    });
  });
});
