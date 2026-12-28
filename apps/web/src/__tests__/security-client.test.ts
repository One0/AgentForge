import { afterEach, describe, expect, it, vi } from "vitest";

import {
  SecurityApiError,
  fetchSecurityOverview,
  runSecretScanPreview,
} from "@/shared/lib/security-client";

const SAMPLE_OVERVIEW = {
  summary: { pass_count: 6, warn_count: 2, fail_count: 0, info_count: 0 },
  checks: [
    {
      id: "outbound_secret_guard",
      label: "Outbound Secret Guard",
      status: "pass",
      value: "ENABLED",
      detail: "Credentials blocked.",
    },
  ],
  config: {
    environment: "test",
    deployment_profile: "local",
    demo_mode: true,
    auth_required: false,
    cookie_secure: false,
    cookie_samesite: "lax",
    cloud_egress_allowed: false,
    github_egress_allowed: false,
    outbound_secret_guard: true,
    daily_cloud_token_limit: 200000,
    daily_cloud_budget_usd: 2.0,
    cloud_fallback_providers: [],
    github_repo: "One0/AgentForge",
    github_token_configured: false,
    providers_configured: { lm_studio: true, openai: false, anthropic: false, gemini: false },
  },
  policies: {
    agent_allowed_scopes: ["repo:read"],
    agent_blocked_scopes: ["git:push", "shell:exec"],
    workflow_allowed_actions: ["demo.echo"],
    workflow_blocked_actions: ["shell.exec"],
    allowed_api_key_env_vars: ["OPENAI_API_KEY"],
    secret_guard_rules: ["github_token"],
  },
  telemetry: {
    available: true,
    source: "mysql_aggregate",
    counts: {
      active_sessions: 1,
      locked_accounts: 0,
      failed_logins_24h: 0,
      security_alerts_24h: 2,
    },
    recent_alerts: [],
  },
  correlation_id: "cid-sec-1",
};

describe("security-client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("fetches security overview with credentials included", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(SAMPLE_OVERVIEW), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const data = await fetchSecurityOverview();
    expect(data.summary.pass_count).toBe(6);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/security/overview"),
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("posts in-memory secret scan preview payload", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          guard_enabled: true,
          blocked: false,
          matched_rules: [],
          rules_checked: 8,
          input_length: 12,
          persisted: false,
          correlation_id: "cid-scan-1",
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const result = await runSecretScanPreview("benign check");
    expect(result.blocked).toBe(false);
    expect(result.persisted).toBe(false);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/security/scan-preview"),
      expect.objectContaining({ method: "POST", credentials: "include" }),
    );
  });

  it("throws SecurityApiError on HTTP errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: { code: "forbidden", message: "Access denied." },
          }),
          { status: 403 },
        ),
      ),
    );

    await expect(fetchSecurityOverview()).rejects.toMatchObject({
      name: "SecurityApiError",
      code: "forbidden",
      status: 403,
    } satisfies Partial<SecurityApiError>);
  });
});
