import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { AgentTeams } from "@/widgets/agent-teams/agent-teams";

const SAMPLE_AGENTS = {
  agents: [
    {
      id: "a-1",
      slug: "lead-architect",
      name: "Lead Architect",
      role: "Architect",
      provider_slug: "demo",
      model_name: "demo-local-v1",
      system_prompt: "Lead",
      max_tokens: 512,
      max_steps: 5,
      timeout_seconds: 30,
      permissions: ["repo:read", "models:generate"],
      version: 1,
      created_at: "2026-12-26T12:00:00Z",
      updated_at: "2026-12-26T12:00:00Z",
    },
    {
      id: "a-2",
      slug: "sec-reviewer",
      name: "Security Reviewer",
      role: "Reviewer",
      provider_slug: "demo",
      model_name: "demo-local-v1",
      system_prompt: "Review",
      max_tokens: 512,
      max_steps: 5,
      timeout_seconds: 30,
      permissions: ["audit:read", "models:generate"],
      version: 1,
      created_at: "2026-12-26T12:00:00Z",
      updated_at: "2026-12-26T12:00:00Z",
    },
  ],
  allowed_permissions: ["audit:read", "docs:write_draft", "models:generate", "repo:read"],
  blocked_permissions: ["shell:exec"],
  correlation_id: "cid-agents",
};

const SAMPLE_TEAM = {
  id: "t-1",
  slug: "review-squad",
  name: "Review Squad",
  description: "Security + Architecture",
  orchestration_mode: "sequential",
  max_turns: 6,
  max_tokens_per_turn: 512,
  timeout_seconds: 30,
  version: 1,
  members: [
    {
      id: "m-1",
      agent_id: "a-1",
      agent_slug: "lead-architect",
      agent_name: "Lead Architect",
      agent_role: "Architect",
      provider_slug: "demo",
      model_name: "demo-local-v1",
      team_role: "lead",
      step_order: 1,
      is_required: true,
    },
    {
      id: "m-2",
      agent_id: "a-2",
      agent_slug: "sec-reviewer",
      agent_name: "Security Reviewer",
      agent_role: "Reviewer",
      provider_slug: "demo",
      model_name: "demo-local-v1",
      team_role: "reviewer",
      step_order: 2,
      is_required: true,
    },
  ],
  created_at: "2026-12-26T12:00:00Z",
  updated_at: "2026-12-26T12:00:00Z",
};

describe("AgentTeams", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("creates a team, runs it with DEMO OUTPUT, and deletes with confirmation", async () => {
    let teamsStore: (typeof SAMPLE_TEAM)[] = [];
    const fetchMock = vi.mocked(fetch);
    fetchMock.mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? "GET";

      if (url.endsWith("/api/v1/agents") && method === "GET") {
        return new Response(JSON.stringify(SAMPLE_AGENTS), { status: 200 });
      }
      if (url.endsWith("/api/v1/teams") && method === "GET") {
        return new Response(
          JSON.stringify({
            teams: teamsStore,
            allowed_modes: ["sequential", "supervisor"],
            allowed_roles: ["lead", "reviewer", "specialist", "verifier"],
            max_members: 8,
            correlation_id: "cid-list",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/teams") && method === "POST") {
        teamsStore = [SAMPLE_TEAM];
        return new Response(JSON.stringify(SAMPLE_TEAM), { status: 201 });
      }
      if (url.includes("/api/v1/teams/review-squad/runs") && method === "GET") {
        return new Response(
          JSON.stringify({ team_slug: "review-squad", runs: [], correlation_id: "cid-runs" }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/teams/review-squad/run") && method === "POST") {
        return new Response(
          JSON.stringify({
            team_slug: "review-squad",
            orchestration_mode: "sequential",
            status: "succeeded",
            is_demo: true,
            turns_executed: 2,
            total_prompt_tokens: 20,
            total_completion_tokens: 30,
            total_tokens: 50,
            total_latency_ms: 8,
            turns: [
              {
                turn_index: 1,
                stage: "sequential",
                agent_slug: "lead-architect",
                team_role: "lead",
                provider_slug: "demo",
                provider_type: "demo",
                model: "demo-local-v1",
                is_demo: true,
                content: "Initial plan ready.",
                prompt_tokens: 10,
                completion_tokens: 15,
                total_tokens: 25,
                latency_ms: 4,
                finish_reason: "stop",
                effective_max_tokens: 512,
              },
              {
                turn_index: 2,
                stage: "sequential",
                agent_slug: "sec-reviewer",
                team_role: "reviewer",
                provider_slug: "demo",
                provider_type: "demo",
                model: "demo-local-v1",
                is_demo: true,
                content: "No policy issues found.",
                prompt_tokens: 10,
                completion_tokens: 15,
                total_tokens: 25,
                latency_ms: 4,
                finish_reason: "stop",
                effective_max_tokens: 512,
              },
            ],
            run_persisted: true,
            audit_persisted: true,
            correlation_id: "cid-run",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/v1/teams/review-squad") && method === "DELETE") {
        teamsStore = [];
        return new Response(
          JSON.stringify({
            slug: "review-squad",
            deleted: true,
            audit_persisted: true,
            correlation_id: "cid-del",
          }),
          { status: 200 },
        );
      }
      return new Response("not found", { status: 404 });
    });

    render(
      <QueryProvider>
        <AgentTeams />
      </QueryProvider>,
    );

    await screen.findByText(/No agent teams configured yet/i);

    fireEvent.change(screen.getByPlaceholderText("PR Review Squad"), {
      target: { value: "Review Squad" },
    });
    fireEvent.change(screen.getByPlaceholderText("pr-review-squad"), {
      target: { value: "review-squad" },
    });

    fireEvent.click(screen.getByRole("button", { name: /Add Member/i }));
    fireEvent.click(screen.getByRole("button", { name: /Add Member/i }));
    fireEvent.click(screen.getByRole("button", { name: /Create Team/i }));

    await screen.findByText(/Run Team:/i);

    fireEvent.change(screen.getByPlaceholderText(/Review the proposed session cookie/i), {
      target: { value: "Review cookie hardening" },
    });
    fireEvent.click(screen.getByRole("button", { name: /^Run Team$/i }));

    await screen.findByText("DEMO OUTPUT");
    expect(screen.getByText(/Initial plan ready\./i)).toBeInTheDocument();
    expect(screen.getByText(/No policy issues found\./i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Delete team review-squad/i }));
    fireEvent.click(screen.getByRole("button", { name: /Confirm Delete/i }));

    await waitFor(() => {
      expect(screen.getByText(/No agent teams configured yet/i)).toBeInTheDocument();
    });
  });
});
