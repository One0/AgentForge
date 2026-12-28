import { z } from "zod";

export const GitHubModeSchema = z.enum(["demo", "live"]);
export type GitHubMode = z.infer<typeof GitHubModeSchema>;

export const GitHubPolicyPostureSchema = z.object({
  read_only: z.boolean(),
  required_scope: z.string(),
  blocked_scopes: z.array(z.string()),
  github_egress_allowed: z.boolean(),
  token_configured: z.boolean(),
  api_base_url: z.string(),
});

export const GitHubRepositorySummarySchema = z.object({
  full_name: z.string(),
  default_branch: z.string(),
  visibility: z.string(),
  description: z.string().nullable(),
  license_spdx: z.string().nullable(),
  stars: z.number(),
  forks: z.number(),
  open_issues: z.number(),
  topics: z.array(z.string()),
  html_url: z.string().nullable(),
  pushed_at: z.string().nullable(),
});

export const GitHubPullRequestSchema = z.object({
  number: z.number(),
  title: z.string(),
  state: z.string(),
  draft: z.boolean(),
  author: z.string(),
  head_ref: z.string(),
  base_ref: z.string(),
  html_url: z.string().nullable(),
  updated_at: z.string().nullable(),
});

export const GitHubReleaseSchema = z.object({
  tag_name: z.string(),
  name: z.string(),
  prerelease: z.boolean(),
  draft: z.boolean(),
  published_at: z.string().nullable(),
  html_url: z.string().nullable(),
});

export const GitHubWorkflowRunSchema = z.object({
  id: z.number(),
  name: z.string(),
  head_branch: z.string(),
  head_sha: z.string(),
  event: z.string(),
  status: z.string(),
  conclusion: z.string().nullable(),
  html_url: z.string().nullable(),
  updated_at: z.string().nullable(),
});

export const GitHubOverviewResponseSchema = z.object({
  mode: GitHubModeSchema,
  source: z.string(),
  is_demo: z.boolean(),
  repository: GitHubRepositorySummarySchema,
  pull_requests: z.array(GitHubPullRequestSchema),
  releases: z.array(GitHubReleaseSchema),
  workflow_runs: z.array(GitHubWorkflowRunSchema),
  policy: GitHubPolicyPostureSchema,
  correlation_id: z.string(),
});

export type GitHubOverviewResponse = z.infer<typeof GitHubOverviewResponseSchema>;

const ErrorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
});

export class GitHubApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "GitHubApiError";
    this.code = code;
    this.status = status;
  }
}

export function safeGitHubUrl(rawUrl: string | null | undefined): string | null {
  if (!rawUrl) {
    return null;
  }
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol !== "https:" || parsed.hostname.toLowerCase() !== "github.com") {
      return null;
    }
    if (parsed.username || parsed.password) {
      return null;
    }
    return parsed.toString();
  } catch {
    return null;
  }
}

function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (configured) {
    return configured.replace(/\/+$/, "");
  }
  return "http://127.0.0.1:8000";
}

export async function fetchGitHubOverview(mode?: GitHubMode): Promise<GitHubOverviewResponse> {
  const suffix = mode ? `?mode=${encodeURIComponent(mode)}` : "";
  const response = await fetch(`${getApiBaseUrl()}/api/v1/github/overview${suffix}`, {
    credentials: "include",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    let code = `http_${response.status}`;
    let message = `Request failed with status ${response.status}.`;
    try {
      const payload = await response.json();
      const parsed = ErrorEnvelopeSchema.safeParse(payload);
      if (parsed.success) {
        code = parsed.data.error.code;
        message = parsed.data.error.message;
      }
    } catch {
      // keep fallback error envelope
    }
    throw new GitHubApiError(code, message, response.status);
  }

  const data = await response.json();
  return GitHubOverviewResponseSchema.parse(data);
}
