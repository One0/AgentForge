import { afterEach, describe, expect, it, vi } from "vitest";

import {
  GitHubApiError,
  fetchGitHubOverview,
  safeGitHubUrl,
} from "@/shared/lib/github-client";

const SAMPLE_OVERVIEW = {
  mode: "demo",
  source: "demo_snapshot",
  is_demo: true,
  repository: {
    full_name: "One0/AgentForge",
    default_branch: "main",
    visibility: "public",
    description: "Offline snapshot",
    license_spdx: "Apache-2.0",
    stars: 12,
    forks: 2,
    open_issues: 1,
    topics: ["ai-agents"],
    html_url: "https://github.com/One0/AgentForge",
    pushed_at: "2026-12-28T11:58:00Z",
  },
  pull_requests: [],
  releases: [],
  workflow_runs: [],
  policy: {
    read_only: true,
    required_scope: "repo:read",
    blocked_scopes: ["git:merge", "git:push"],
    github_egress_allowed: false,
    token_configured: false,
    api_base_url: "https://api.github.com",
  },
  correlation_id: "cid-gh-1",
};

describe("github-client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("validates safe github.com HTTPS links only", () => {
    expect(safeGitHubUrl("https://github.com/One0/AgentForge")).toBe(
      "https://github.com/One0/AgentForge",
    );
    expect(safeGitHubUrl("javascript:alert(1)")).toBeNull();
    expect(safeGitHubUrl("http://github.com/One0/AgentForge")).toBeNull();
    expect(safeGitHubUrl("https://evil.example/One0/AgentForge")).toBeNull();
    expect(safeGitHubUrl("https://user:pass@github.com/One0/AgentForge")).toBeNull();
    expect(safeGitHubUrl(null)).toBeNull();
  });

  it("fetches overview with credentials included and optional mode query", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(SAMPLE_OVERVIEW), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const data = await fetchGitHubOverview("demo");
    expect(data.repository.full_name).toBe("One0/AgentForge");
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/github/overview?mode=demo"),
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("throws GitHubApiError on HTTP error envelopes", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "github_egress_denied",
              message: "Cloud egress disabled.",
            },
          }),
          { status: 403 },
        ),
      ),
    );

    await expect(fetchGitHubOverview("live")).rejects.toMatchObject({
      name: "GitHubApiError",
      code: "github_egress_denied",
      status: 403,
    } satisfies Partial<GitHubApiError>);
  });
});
