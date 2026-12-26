import { afterEach, describe, expect, it, vi } from "vitest";

import {
  TeamApiError,
  createTeam,
  deleteTeam,
  fetchTeamRuns,
  fetchTeams,
  runTeam,
} from "@/shared/lib/teams-client";

const SAMPLE_TEAM = {
  id: "t-1",
  slug: "pr-squad",
  name: "PR Squad",
  description: "Security + QA",
  orchestration_mode: "supervisor",
  max_turns: 6,
  max_tokens_per_turn: 512,
  timeout_seconds: 30,
  version: 1,
  members: [
    {
      id: "m-1",
      agent_id: "a-1",
      agent_slug: "lead-arch",
      agent_name: "Lead Arch",
      agent_role: "Architect",
      provider_slug: "demo",
      model_name: "demo-local-v1",
      team_role: "lead",
      step_order: 1,
      is_required: true,
    },
  ],
  created_at: "2026-12-26T12:00:00Z",
  updated_at: "2026-12-26T12:00:00Z",
};

describe("teams-client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("fetches teams with credentials included", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          teams: [SAMPLE_TEAM],
          allowed_modes: ["sequential", "supervisor"],
          allowed_roles: ["lead", "reviewer", "specialist", "verifier"],
          max_members: 8,
          correlation_id: "cid-1",
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const result = await fetchTeams();
    expect(result.teams).toHaveLength(1);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/teams"),
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("creates, runs, lists runs, and deletes a team", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify(SAMPLE_TEAM), { status: 201 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            team_slug: "pr-squad",
            orchestration_mode: "supervisor",
            status: "succeeded",
            is_demo: true,
            turns_executed: 1,
            total_prompt_tokens: 10,
            total_completion_tokens: 20,
            total_tokens: 30,
            total_latency_ms: 5,
            turns: [],
            run_persisted: true,
            audit_persisted: true,
            correlation_id: "cid-2",
          }),
          { status: 200 },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            team_slug: "pr-squad",
            runs: [],
            correlation_id: "cid-3",
          }),
          { status: 200 },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            slug: "pr-squad",
            deleted: true,
            audit_persisted: true,
            correlation_id: "cid-4",
          }),
          { status: 200 },
        ),
      );
    vi.stubGlobal("fetch", fetchMock);

    const created = await createTeam({
      slug: "pr-squad",
      name: "PR Squad",
      orchestration_mode: "supervisor",
      max_turns: 6,
      max_tokens_per_turn: 512,
      timeout_seconds: 30,
      members: [{ agent_slug: "lead-arch", team_role: "lead", step_order: 1, is_required: true }],
    });
    expect(created.slug).toBe("pr-squad");

    const runResult = await runTeam("pr-squad", { task_prompt: "Check diff", temperature: 0.2 });
    expect(runResult.total_tokens).toBe(30);

    const runs = await fetchTeamRuns("pr-squad");
    expect(runs).toEqual([]);

    const deleted = await deleteTeam("pr-squad");
    expect(deleted.deleted).toBe(true);
  });

  it("raises TeamApiError on HTTP error envelopes", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "cloud_egress_denied",
              message: "Cloud egress disabled.",
            },
          }),
          { status: 403 },
        ),
      ),
    );

    await expect(fetchTeams()).rejects.toMatchObject({
      name: "TeamApiError",
      code: "cloud_egress_denied",
      status: 403,
    } satisfies Partial<TeamApiError>);
  });
});
