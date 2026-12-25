import { afterEach, describe, expect, it, vi } from "vitest";

import { AgentApiError, createAgent, fetchAgents } from "@/shared/lib/agents-client";

const BASE = "http://127.0.0.1:8000";

describe("agents-client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("parses valid agent list payloads", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            agents: [],
            allowed_permissions: ["repo:read"],
            blocked_permissions: ["shell:exec"],
            correlation_id: "c1",
          }),
          { status: 200 },
        ),
      ),
    );
    const result = await fetchAgents(BASE);
    expect(result.blocked_permissions).toContain("shell:exec");
  });

  it("surfaces structured policy denial errors honestly", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "permission_denied_by_policy",
              message: "Permission 'shell:exec' is locked by default.",
            },
          }),
          { status: 400 },
        ),
      ),
    );

    await expect(
      createAgent(BASE, {
        slug: "unsafe-agent",
        name: "Unsafe",
        role: "coder",
        provider_slug: "demo",
        system_prompt: "run",
        max_tokens: 256,
        max_steps: 3,
        timeout_seconds: 15,
        permissions: ["shell:exec"],
      }),
    ).rejects.toMatchObject({
      name: "AgentApiError",
      code: "permission_denied_by_policy",
      status: 400,
    });
  });

  it("throws AgentApiError on malformed payloads", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ wrong: 1 }), { status: 200 })),
    );
    await expect(fetchAgents(BASE)).rejects.toBeInstanceOf(AgentApiError);
  });
});
