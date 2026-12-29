import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  GITHUB_MODE_STORAGE_KEY,
  THEME_STORAGE_KEY,
} from "@/shared/lib/preferences-store";
import { QueryProvider } from "@/shared/providers/query-provider";
import { SettingsPanel } from "@/widgets/settings-panel/settings-panel";

describe("SettingsPanel", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    window.localStorage.clear();
    vi.unstubAllGlobals();
  });

  it("renders read-only runtime diagnostics and persists/resets local preferences", async () => {
    vi.mocked(fetch).mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/health/ready")) {
        return new Response(
          JSON.stringify({
            status: "ok",
            ready: true,
            service: "agentforge-api",
            version: "0.5.0",
            environment: "development",
            demo_mode: true,
            checks: { api: "ok", database: "ok", lm_studio: "not_checked" },
            correlation_id: "cid-ready-1",
          }),
          { status: 200 },
        );
      }
      if (url.includes("/api/v1/system/status")) {
        return new Response(
          JSON.stringify({
            service: "agentforge-api",
            version: "0.5.0",
            environment: "development",
            demo_mode: true,
            cloud_egress_allowed: false,
            lm_studio_default_model: "nvidia/nemotron-3-nano-4b",
            providers_configured: {
              lm_studio: true,
              openai: true,
              anthropic: false,
              gemini: false,
            },
            database_password_configured: true,
            correlation_id: "cid-sys-1",
          }),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify({
          summary: { pass_count: 6, warn_count: 2, fail_count: 0, info_count: 1 },
          checks: [],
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
            providers_configured: {
              lm_studio: true,
              openai: true,
              anthropic: false,
              gemini: false,
            },
          },
          policies: {
            agent_allowed_scopes: [],
            agent_blocked_scopes: [],
            workflow_allowed_actions: [],
            workflow_blocked_actions: [],
            allowed_api_key_env_vars: [],
            secret_guard_rules: [],
          },
          telemetry: {
            available: false,
            source: "unavailable",
            counts: null,
            recent_alerts: [],
          },
          correlation_id: "cid-sec-1",
        }),
        { status: 200 },
      );
    });

    render(
      <QueryProvider>
        <SettingsPanel />
      </QueryProvider>,
    );

    await screen.findByText(/ready • v0\.5\.0 • db=ok/i);
    expect(screen.getByText("nvidia/nemotron-3-nano-4b")).toBeInTheDocument();
    expect(screen.getByText(/READ-ONLY • One0\/AgentForge/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Light$/i }));
    fireEvent.click(screen.getByRole("button", { name: /^Live API$/i }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe("light");
    expect(window.localStorage.getItem(GITHUB_MODE_STORAGE_KEY)).toBe("live");

    fireEvent.click(screen.getByRole("button", { name: /Reset Local Preferences/i }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBeNull();
    expect(window.localStorage.getItem(GITHUB_MODE_STORAGE_KEY)).toBeNull();
    expect(screen.getByText(/Local preferences cleared back to defaults/i)).toBeInTheDocument();
  });

  it("stays usable when backend diagnostics endpoints are unreachable", async () => {
    vi.mocked(fetch).mockRejectedValue(new Error("network down"));

    render(
      <QueryProvider>
        <SettingsPanel />
      </QueryProvider>,
    );

    await screen.findByText(/Security overview endpoint is currently unreachable/i);
    fireEvent.click(screen.getByRole("button", { name: /^Light$/i }));
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe("light");
  });
});
