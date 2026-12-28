import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "@/shared/providers/query-provider";
import { GitHubCenter } from "@/widgets/github-center/github-center";

const DEMO_PAYLOAD = {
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
  pull_requests: [
    {
      number: 29,
      title: "docs(missions): record Mission 027 pass and v0.3.0 release",
      state: "merged",
      draft: false,
      author: "One0",
      head_ref: "docs/close-mission-027",
      base_ref: "main",
      html_url: "https://github.com/One0/AgentForge/pull/29",
      updated_at: "2026-12-28T11:59:00Z",
    },
  ],
  releases: [
    {
      tag_name: "v0.3.0",
      name: "AgentForge v0.3.0",
      prerelease: false,
      draft: false,
      published_at: "2026-12-27T18:00:00Z",
      html_url: "https://github.com/One0/AgentForge/releases/tag/v0.3.0",
    },
  ],
  workflow_runs: [
    {
      id: 52299416781,
      name: "CI",
      head_branch: "main",
      head_sha: "a9692a6",
      event: "push",
      status: "completed",
      conclusion: "success",
      html_url: "https://github.com/One0/AgentForge/actions/runs/52299416781",
      updated_at: "2026-12-28T12:01:00Z",
    },
  ],
  policy: {
    read_only: true,
    required_scope: "repo:read",
    blocked_scopes: ["cloud:egress_override", "fs:delete", "git:merge", "git:push", "shell:exec"],
    github_egress_allowed: false,
    token_configured: false,
    api_base_url: "https://api.github.com",
  },
  correlation_id: "cid-demo",
};

describe("GitHubCenter", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders DEMO SNAPSHOT, switches tabs, and surfaces 403 when switching to Live", async () => {
    const fetchMock = vi.mocked(fetch);
    fetchMock.mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("mode=live")) {
        return new Response(
          JSON.stringify({
            error: {
              code: "github_egress_denied",
              message: "Live GitHub API reads are blocked while AGENTFORGE_ALLOW_GITHUB_EGRESS=false.",
            },
          }),
          { status: 403 },
        );
      }
      return new Response(JSON.stringify(DEMO_PAYLOAD), { status: 200 });
    });

    render(
      <QueryProvider>
        <GitHubCenter />
      </QueryProvider>,
    );

    await screen.findByText("DEMO SNAPSHOT");
    expect(screen.getByText(/docs\(missions\): record Mission 027 pass/i)).toBeInTheDocument();
    expect(
      screen.getByText(/cloud:egress_override, fs:delete, git:merge, git:push, shell:exec/i),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /CI Workflows/i }));
    expect(screen.getByText(/CI \(push\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Releases/i }));
    expect(screen.getByText("AgentForge v0.3.0")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Live API/i }));
    await screen.findByText(/GitHub read blocked or unavailable/i);
    expect(screen.getByText(/AGENTFORGE_ALLOW_GITHUB_EGRESS=false/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Switch back to Demo/i }));
    await screen.findByText("DEMO SNAPSHOT");
  });
});
