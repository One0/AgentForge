import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { SecurityCenter } from "@/widgets/security-center/security-center";

const OVERVIEW_PAYLOAD = {
  summary: { pass_count: 6, warn_count: 2, fail_count: 0, info_count: 1 },
  checks: [
    {
      id: "cloud_egress_policy",
      label: "Cloud LLM Egress Gate",
      status: "pass",
      value: "OFF",
      detail: "Cloud LLM egress is blocked by default.",
    },
    {
      id: "github_egress_policy",
      label: "GitHub Live Egress",
      status: "info",
      value: "READ-ONLY",
      detail: "Read-only api.github.com access only.",
    },
  ],
  config: {
    environment: "development",
    deployment_profile: "local",
    demo_mode: true,
    auth_required: false,
    cookie_secure: false,
    cookie_samesite: "lax",
    cloud_egress_allowed: false,
    github_egress_allowed: true,
    outbound_secret_guard: true,
    daily_cloud_token_limit: 200000,
    daily_cloud_budget_usd: 2.0,
    cloud_fallback_providers: [],
    github_repo: "One0/AgentForge",
    github_token_configured: true,
    providers_configured: { lm_studio: true, openai: false, anthropic: false, gemini: false },
  },
  policies: {
    agent_allowed_scopes: ["repo:read", "models:generate"],
    agent_blocked_scopes: ["git:merge", "git:push", "shell:exec"],
    workflow_allowed_actions: ["demo.echo"],
    workflow_blocked_actions: ["shell.exec"],
    allowed_api_key_env_vars: ["ANTHROPIC_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"],
    secret_guard_rules: ["github_token", "openai_api_key"],
  },
  telemetry: {
    available: true,
    source: "mysql_aggregate",
    counts: {
      active_sessions: 2,
      locked_accounts: 1,
      failed_logins_24h: 3,
      security_alerts_24h: 4,
    },
    recent_alerts: [
      {
        event_type: "provider.egress",
        outcome: "denied",
        resource_type: "provider",
        correlation_id: "cid-alert-1",
        created_at: "2026-12-28T13:00:00Z",
      },
    ],
  },
  correlation_id: "cid-overview-1",
};

describe("SecurityCenter", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders posture checks, least-privilege matrix, telemetry, and secret guard tester", async () => {
    const fetchMock = vi.mocked(fetch);
    fetchMock.mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/security/scan-preview")) {
        return new Response(
          JSON.stringify({
            guard_enabled: true,
            blocked: true,
            matched_rules: ["github_token"],
            rules_checked: 8,
            input_length: 24,
            persisted: false,
            correlation_id: "cid-scan-preview",
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify(OVERVIEW_PAYLOAD), { status: 200 });
    });

    render(
      <QueryProvider>
        <SecurityCenter />
      </QueryProvider>,
    );

    await screen.findByText("Cloud LLM Egress Gate");
    expect(screen.getByText("GitHub Live Egress")).toBeInTheDocument();
    expect(screen.getByText("6 pass • 2 warn")).toBeInTheDocument();
    expect(screen.getByText("git:push")).toBeInTheDocument();
    expect(screen.getByText("provider.egress")).toBeInTheDocument();

    const textarea = screen.getByLabelText(/Payload text to scan for credential patterns/i);
    fireEvent.change(textarea, { target: { value: "synthetic-placeholder-input" } });
    fireEvent.click(screen.getByRole("button", { name: /Scan Payload/i }));

    await screen.findByText("BLOCKED BY GUARD RULES");
    expect(screen.getByText("github_token")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Clear$/i }));
    expect(screen.queryByText("BLOCKED BY GUARD RULES")).not.toBeInTheDocument();
  });

  it("renders degraded notice when database telemetry is unavailable", async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response(
        JSON.stringify({
          ...OVERVIEW_PAYLOAD,
          telemetry: {
            available: false,
            source: "unavailable",
            counts: null,
            recent_alerts: [],
            note: "Database telemetry is unreachable right now.",
          },
        }),
        { status: 200 },
      ),
    );

    render(
      <QueryProvider>
        <SecurityCenter />
      </QueryProvider>,
    );

    await screen.findByText("Database telemetry is unreachable right now.");
  });
});
