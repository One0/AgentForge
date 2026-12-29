"use client";

import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  GitBranch,
  GitPullRequest,
  Lock,
  RefreshCw,
  ShieldCheck,
  Star,
  Tag,
  XCircle,
} from "lucide-react";
import Link from "next/link";
import { useState, useSyncExternalStore } from "react";

import {
  getGitHubDefaultModeSnapshot,
  getServerGitHubDefaultModeSnapshot,
  subscribePreferences,
} from "@/shared/lib/preferences-store";

import {
  type GitHubMode,
  fetchGitHubOverview,
  safeGitHubUrl,
} from "@/shared/lib/github-client";

type TabId = "pulls" | "workflows" | "releases";

function formatShortDate(raw: string | null): string {
  if (!raw) {
    return "—";
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return date.toISOString().slice(0, 16).replace("T", " ") + " UTC";
}

function RunStatusIcon({ conclusion, status }: { conclusion: string | null; status: string }) {
  if (status !== "completed") {
    return <Clock className="h-4 w-4 text-amber-500" aria-hidden="true" />;
  }
  if (conclusion === "success") {
    return <CheckCircle2 className="h-4 w-4 text-emerald-500" aria-hidden="true" />;
  }
  return <XCircle className="h-4 w-4 text-rose-500" aria-hidden="true" />;
}

export function GitHubCenter() {
  const defaultMode = useSyncExternalStore(
    subscribePreferences,
    getGitHubDefaultModeSnapshot,
    getServerGitHubDefaultModeSnapshot,
  );
  const [overrideMode, setMode] = useState<GitHubMode | null>(null);
  const mode = overrideMode ?? defaultMode;
  const [activeTab, setActiveTab] = useState<TabId>("pulls");

  const overviewQuery = useQuery({
    queryKey: ["github-overview", mode],
    queryFn: () => fetchGitHubOverview(mode),
    retry: false,
  });

  const data = overviewQuery.data;
  const repoUrl = safeGitHubUrl(data?.repository.html_url);
  const latestRelease = data?.releases[0] ?? null;
  const latestRun = data?.workflow_runs[0] ?? null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[var(--af-border)] pb-5">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[var(--af-cyan-text)]">
            <GitBranch className="h-4 w-4" aria-hidden="true" />
            <span>Engineering</span>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight text-[var(--af-text)]">
              GitHub Center
            </h1>
            {data ? (
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[11px] font-semibold ${
                  data.is_demo
                    ? "border-amber-500/40 bg-amber-500/10 text-amber-500"
                    : "border-emerald-500/40 bg-emerald-500/10 text-emerald-500"
                }`}
              >
                {data.is_demo ? "DEMO SNAPSHOT" : "LIVE GITHUB API"}
              </span>
            ) : null}
          </div>
          <p className="max-w-2xl text-sm text-[var(--af-text-muted)]">
            Strictly read-only repository visibility covering pull requests, signed releases, and
            CI runs. High-risk actions (<span className="font-mono">git:push</span> and{" "}
            <span className="font-mono">git:merge</span>) stay locked by server policy.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="GitHub data source mode"
            className="inline-flex rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] p-0.5 text-xs"
          >
            <button
              type="button"
              onClick={() => setMode("demo")}
              aria-pressed={mode === "demo"}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                mode === "demo"
                  ? "bg-[var(--af-surface-muted)] text-[var(--af-text)]"
                  : "text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
              }`}
            >
              Demo (Offline)
            </button>
            <button
              type="button"
              onClick={() => setMode("live")}
              aria-pressed={mode === "live"}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                mode === "live"
                  ? "bg-[var(--af-surface-muted)] text-[var(--af-text)]"
                  : "text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
              }`}
            >
              Live API
            </button>
          </div>

          <button
            type="button"
            onClick={() => void overviewQuery.refetch()}
            className="inline-flex items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] transition hover:bg-[var(--af-surface-muted)]"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Refresh</span>
          </button>
        </div>
      </header>

      {overviewQuery.isLoading ? (
        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-6 text-sm text-[var(--af-text-muted)]">
          Loading GitHub Center overview...
        </div>
      ) : overviewQuery.isError ? (
        <div
          role="alert"
          className="space-y-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-5 text-sm"
        >
          <div className="flex items-center gap-2 font-semibold text-rose-500">
            <AlertTriangle className="h-4 w-4" aria-hidden="true" />
            <span>GitHub read blocked or unavailable</span>
          </div>
          <p className="text-xs text-[var(--af-text)]">
            {(overviewQuery.error as Error).message}
          </p>
          {mode === "live" ? (
            <button
              type="button"
              onClick={() => setMode("demo")}
              className="mt-1 inline-flex items-center gap-1.5 rounded-md border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-1.5 text-xs font-medium text-[var(--af-text)] hover:bg-[var(--af-surface-muted)]"
            >
              Switch back to Demo (Offline)
            </button>
          ) : null}
        </div>
      ) : data ? (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
                <span>Repository</span>
                <Star className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <div className="mt-2 flex items-center gap-2">
                <span className="truncate font-mono text-sm font-semibold text-[var(--af-text)]">
                  {data.repository.full_name}
                </span>
                {repoUrl ? (
                  <a
                    href={repoUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label="Open repository on GitHub"
                    className="text-[var(--af-blue-text)] hover:opacity-80"
                  >
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                ) : null}
              </div>
              <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
                {data.repository.stars} stars • {data.repository.forks} forks •{" "}
                {data.repository.license_spdx ?? "Unlicensed"}
              </p>
            </div>

            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
                <span>Pull Requests</span>
                <GitPullRequest className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <p className="mt-2 font-mono text-2xl font-semibold text-[var(--af-text)]">
                {data.pull_requests.length}
              </p>
              <p className="mt-1 text-xs text-[var(--af-text-muted)]">
                Default branch: <span className="font-mono">{data.repository.default_branch}</span>
              </p>
            </div>

            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
                <span>Latest Release</span>
                <Tag className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <p className="mt-2 font-mono text-2xl font-semibold text-[var(--af-text)]">
                {latestRelease?.tag_name ?? "—"}
              </p>
              <p className="mt-1 text-xs text-[var(--af-text-muted)]">
                {latestRelease ? formatShortDate(latestRelease.published_at) : "No releases"}
              </p>
            </div>

            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
                <span>Latest CI Run</span>
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <div className="mt-2 flex items-center gap-2">
                {latestRun ? (
                  <>
                    <RunStatusIcon conclusion={latestRun.conclusion} status={latestRun.status} />
                    <span className="font-mono text-lg font-semibold uppercase text-[var(--af-text)]">
                      {latestRun.conclusion ?? latestRun.status}
                    </span>
                  </>
                ) : (
                  <span className="font-mono text-lg font-semibold text-[var(--af-text)]">—</span>
                )}
              </div>
              <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
                {latestRun ? `${latestRun.head_branch} @ ${latestRun.head_sha}` : "No runs"}
              </p>
            </div>
          </section>

          <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs">
            <div className="flex flex-wrap items-center gap-2 text-[var(--af-text)]">
              <Lock className="h-4 w-4 text-amber-500" aria-hidden="true" />
              <span className="font-semibold text-amber-500">Read-Only Policy Active:</span>
              <span>
                scope <span className="font-mono">{data.policy.required_scope}</span> • blocked:{" "}
                <span className="font-mono">{data.policy.blocked_scopes.join(", ")}</span>
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-3 font-mono text-[11px] text-[var(--af-text-muted)]">
              <span>github_egress={String(data.policy.github_egress_allowed)}</span>
              <span>token={data.policy.token_configured ? "configured" : "unset"}</span>
            </div>
          </section>

          <section className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)]">
            <div
              role="tablist"
              aria-label="GitHub Center sections"
              className="flex flex-wrap gap-1 border-b border-[var(--af-border)] px-4 pt-3"
            >
              {(
                [
                  { id: "pulls", label: `Pull Requests (${data.pull_requests.length})` },
                  { id: "workflows", label: `CI Workflows (${data.workflow_runs.length})` },
                  { id: "releases", label: `Releases (${data.releases.length})` },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`border-b-2 px-3 py-2 text-xs font-medium transition ${
                    activeTab === tab.id
                      ? "border-[var(--af-blue)] text-[var(--af-text)]"
                      : "border-transparent text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="p-4">
              {activeTab === "pulls" ? (
                data.pull_requests.length === 0 ? (
                  <p className="text-xs text-[var(--af-text-muted)]">No pull requests found.</p>
                ) : (
                  <ul className="divide-y divide-[var(--af-border)]">
                    {data.pull_requests.map((pr) => {
                      const prUrl = safeGitHubUrl(pr.html_url);
                      return (
                        <li
                          key={pr.number}
                          className="flex flex-wrap items-center justify-between gap-3 py-3 text-xs"
                        >
                          <div className="min-w-0 space-y-0.5">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-mono font-semibold text-[var(--af-text-muted)]">
                                #{pr.number}
                              </span>
                              <span className="font-medium text-[var(--af-text)]">{pr.title}</span>
                              <span className="rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-1.5 py-0.5 font-mono text-[10px] uppercase text-[var(--af-text)]">
                                {pr.state}
                              </span>
                            </div>
                            <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                              {pr.author} • {pr.head_ref} -&gt; {pr.base_ref} •{" "}
                              {formatShortDate(pr.updated_at)}
                            </p>
                          </div>
                          {prUrl ? (
                            <a
                              href={prUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 font-medium text-[var(--af-blue-text)] hover:underline"
                            >
                              <span>View</span>
                              <ExternalLink className="h-3 w-3" aria-hidden="true" />
                            </a>
                          ) : null}
                        </li>
                      );
                    })}
                  </ul>
                )
              ) : activeTab === "workflows" ? (
                data.workflow_runs.length === 0 ? (
                  <p className="text-xs text-[var(--af-text-muted)]">No CI workflow runs found.</p>
                ) : (
                  <ul className="divide-y divide-[var(--af-border)]">
                    {data.workflow_runs.map((run) => {
                      const runUrl = safeGitHubUrl(run.html_url);
                      return (
                        <li
                          key={run.id}
                          className="flex flex-wrap items-center justify-between gap-3 py-3 text-xs"
                        >
                          <div className="flex items-center gap-2.5">
                            <RunStatusIcon conclusion={run.conclusion} status={run.status} />
                            <div>
                              <p className="font-medium text-[var(--af-text)]">
                                {run.name} ({run.event})
                              </p>
                              <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                                {run.head_branch} @ {run.head_sha} •{" "}
                                {formatShortDate(run.updated_at)}
                              </p>
                            </div>
                          </div>
                          {runUrl ? (
                            <a
                              href={runUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 font-medium text-[var(--af-blue-text)] hover:underline"
                            >
                              <span>Logs</span>
                              <ExternalLink className="h-3 w-3" aria-hidden="true" />
                            </a>
                          ) : null}
                        </li>
                      );
                    })}
                  </ul>
                )
              ) : data.releases.length === 0 ? (
                <p className="text-xs text-[var(--af-text-muted)]">No releases published yet.</p>
              ) : (
                <ul className="divide-y divide-[var(--af-border)]">
                  {data.releases.map((rel) => {
                    const relUrl = safeGitHubUrl(rel.html_url);
                    return (
                      <li
                        key={rel.tag_name}
                        className="flex flex-wrap items-center justify-between gap-3 py-3 text-xs"
                      >
                        <div className="space-y-0.5">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono font-semibold text-[var(--af-cyan-text)]">
                              {rel.tag_name}
                            </span>
                            <span className="font-medium text-[var(--af-text)]">{rel.name}</span>
                          </div>
                          <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                            {formatShortDate(rel.published_at)}
                          </p>
                        </div>
                        {relUrl ? (
                          <a
                            href={relUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-medium text-[var(--af-blue-text)] hover:underline"
                          >
                            <span>Release</span>
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        ) : null}
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          </section>

          <footer className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--af-text-muted)]">
            <div className="flex flex-wrap items-center gap-3">
              <Link href="/teams" className="text-[var(--af-blue-text)] hover:underline">
                Agent Teams
              </Link>
              <Link href="/agents" className="text-[var(--af-blue-text)] hover:underline">
                Agent Studio
              </Link>
              <Link href="/audit" className="text-[var(--af-blue-text)] hover:underline">
                Audit Explorer
              </Link>
            </div>
            <span className="font-mono text-[11px]">cid={data.correlation_id}</span>
          </footer>
        </>
      ) : null}
    </div>
  );
}
