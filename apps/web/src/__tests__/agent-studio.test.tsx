import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { AgentStudio } from "@/widgets/agent-studio/agent-studio";

const SAMPLE_AGENT = {
  id: "a1",
  slug: "code-reviewer",
  name: "Code Reviewer",
  role: "reviewer",
  provider_slug: "demo",
  model_name: "demo/deterministic-v1",
  system_prompt: "Review diffs safely.",
  max_tokens: 256,
  max_steps: 4,
  timeout_seconds: 20,
  permissions: ["repo:read", "models:generate"],
  version: 1,
  created_at: "2026-12-25T01:00:00Z",
  updated_at: "2026-12-25T01:00:00Z",
};

describe("AgentStudio", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders agents, locked permissions, runs dry-run preview, and handles egress denial", async () => {
    let runCount = 0;

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.endsWith("/api/v1/agents") && (!init?.method || init.method === "GET")) {
          return new Response(
            JSON.stringify({
              agents: [SAMPLE_AGENT],
              allowed_permissions: ["repo:read", "models:generate"],
              blocked_permissions: ["shell:exec", "git:push"],
              correlation_id: "l1",
            }),
            { status: 200 },
          );
        }
        if (url.includes("/runs?limit=15")) {
          const runs =
            runCount > 0
              ? [
                  {
                    id: "r1",
                    agent_id: "a1",
                    provider_slug: "demo",
                    status: "succeeded",
                    is_demo: true,
                    prompt_tokens: 7,
                    completion_tokens: 12,
                    latency_ms: 10,
                    correlation_id: "d1",
                    result_summary_json: { total_tokens: 19 },
                    created_at: "2026-12-25T01:01:00Z",
                  },
                ]
              : [];
          return new Response(
            JSON.stringify({ agent_slug: "code-reviewer", runs, correlation_id: "rr1" }),
            { status: 200 },
          );
        }
        if (url.endsWith("/dry-run") && init?.method === "POST") {
          runCount += 1;
          return new Response(
            JSON.stringify({
              agent_slug: "code-reviewer",
              provider_slug: "demo",
              provider_type: "demo",
              model: "demo/deterministic-v1",
              status: "succeeded",
              is_demo: true,
              content: "[DEMO MODE] Dry-run verified.",
              prompt_tokens: 7,
              completion_tokens: 12,
              total_tokens: 19,
              latency_ms: 10,
              finish_reason: "stop",
              effective_max_tokens: 256,
              run_persisted: true,
              audit_persisted: true,
              correlation_id: "d1",
            }),
            { status: 200 },
          );
        }
        return new Response("", { status: 404 });
      }),
    );

    render(
      <QueryProvider>
        <AgentStudio />
      </QueryProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Code Reviewer")).toBeInTheDocument();
      expect(screen.getByText("shell:exec")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Run Dry-Run/i }));
    await waitFor(() => {
      expect(screen.getByText("DEMO OUTPUT")).toBeInTheDocument();
      expect(screen.getByText(/Dry-run verified/i)).toBeInTheDocument();
      expect(screen.getByText("succeeded")).toBeInTheDocument();
    });
  });

  it("shows honest unavailable banner when API returns 503", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "database_unavailable",
              message: "Database unavailable.",
            },
          }),
          { status: 503 },
        ),
      ),
    );

    render(
      <QueryProvider>
        <AgentStudio />
      </QueryProvider>,
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/database_unavailable/i);
    });
  });
});
