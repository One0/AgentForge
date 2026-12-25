"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Lock, Play, Plus, RefreshCw, ShieldAlert, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  type Agent,
  AgentApiError,
  createAgent,
  deleteAgent,
  dryRunAgent,
  fetchAgentRuns,
  fetchAgents,
  updateAgent,
} from "@/shared/lib/agents-client";
import { Badge } from "@/shared/ui/badge";

const DEFAULT_MODELS: Record<string, string> = {
  demo: "demo/deterministic-v1",
  "lm-studio": "nvidia/nemotron-3-nano-4b",
  openai: "gpt-4.1-mini",
};

const FALLBACK_ALLOWED = ["audit:read", "docs:write_draft", "models:generate", "repo:read"];
const FALLBACK_BLOCKED = [
  "cloud:egress_override",
  "fs:delete",
  "git:merge",
  "git:push",
  "shell:exec",
];

function formatError(error: unknown): string {
  if (error instanceof AgentApiError) {
    return `${error.code} (${error.status}): ${error.message}`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Request failed.";
}

export function AgentStudio() {
  const queryClient = useQueryClient();

  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [editingSlug, setEditingSlug] = useState<string | null>(null);
  const [pendingDeleteSlug, setPendingDeleteSlug] = useState<string | null>(null);

  const [slug, setSlug] = useState("security-reviewer");
  const [name, setName] = useState("Security Reviewer");
  const [role, setRole] = useState("reviewer");
  const [providerSlug, setProviderSlug] = useState("demo");
  const [modelName, setModelName] = useState(DEFAULT_MODELS.demo ?? "demo/deterministic-v1");
  const [systemPrompt, setSystemPrompt] = useState(
    "Review engineering plans for secret leaks, SSRF, and missing tests.",
  );
  const [maxTokens, setMaxTokens] = useState(512);
  const [maxSteps, setMaxSteps] = useState(5);
  const [timeoutSeconds, setTimeoutSeconds] = useState(30);
  const [permissions, setPermissions] = useState<string[]>(["repo:read", "models:generate"]);

  const [taskPrompt, setTaskPrompt] = useState("Audit the Model Gateway SSRF guardrail summary.");

  const agentsQuery = useQuery({
    queryKey: ["agents", "list"],
    queryFn: ({ signal }) => fetchAgents(publicEnv.apiBaseUrl, signal),
  });

  const agents = agentsQuery.data?.agents ?? [];
  const allowedPermissions = agentsQuery.data?.allowed_permissions ?? FALLBACK_ALLOWED;
  const blockedPermissions = agentsQuery.data?.blocked_permissions ?? FALLBACK_BLOCKED;

  const activeAgent: Agent | null =
    agents.find((agent) => agent.slug === selectedSlug) ?? agents[0] ?? null;

  const runsQuery = useQuery({
    queryKey: ["agents", "runs", activeAgent?.slug ?? "none"],
    queryFn: ({ signal }) => fetchAgentRuns(publicEnv.apiBaseUrl, activeAgent?.slug ?? "", signal),
    enabled: Boolean(activeAgent?.slug),
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (editingSlug) {
        return updateAgent(publicEnv.apiBaseUrl, editingSlug, {
          name: name.trim(),
          role: role.trim(),
          provider_slug: providerSlug,
          model_name: modelName.trim() || undefined,
          system_prompt: systemPrompt.trim(),
          max_tokens: maxTokens,
          max_steps: maxSteps,
          timeout_seconds: timeoutSeconds,
          permissions,
        });
      }
      return createAgent(publicEnv.apiBaseUrl, {
        slug: slug.trim().toLowerCase(),
        name: name.trim(),
        role: role.trim(),
        provider_slug: providerSlug,
        model_name: modelName.trim() || undefined,
        system_prompt: systemPrompt.trim(),
        max_tokens: maxTokens,
        max_steps: maxSteps,
        timeout_seconds: timeoutSeconds,
        permissions,
      });
    },
    onSuccess: (saved) => {
      setSelectedSlug(saved.slug);
      setEditingSlug(null);
      void queryClient.invalidateQueries({ queryKey: ["agents", "list"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (targetSlug: string) => deleteAgent(publicEnv.apiBaseUrl, targetSlug),
    onSuccess: (_result, targetSlug) => {
      setPendingDeleteSlug(null);
      if (selectedSlug === targetSlug) {
        setSelectedSlug(null);
      }
      if (editingSlug === targetSlug) {
        setEditingSlug(null);
      }
      void queryClient.invalidateQueries({ queryKey: ["agents", "list"] });
    },
  });

  const dryRunMutation = useMutation({
    mutationFn: (targetSlug: string) =>
      dryRunAgent(publicEnv.apiBaseUrl, targetSlug, taskPrompt.trim()),
    onSuccess: (_result, targetSlug) => {
      void queryClient.invalidateQueries({ queryKey: ["agents", "runs", targetSlug] });
    },
  });

  const startCreate = () => {
    setEditingSlug(null);
    setSlug("");
    setName("");
    setRole("planner");
    setProviderSlug("demo");
    setModelName(DEFAULT_MODELS.demo ?? "demo/deterministic-v1");
    setSystemPrompt("Break work into safe, reviewable steps.");
    setMaxTokens(512);
    setMaxSteps(5);
    setTimeoutSeconds(30);
    setPermissions(["repo:read", "models:generate"]);
  };

  const startEdit = (agent: Agent) => {
    setEditingSlug(agent.slug);
    setSelectedSlug(agent.slug);
    setSlug(agent.slug);
    setName(agent.name);
    setRole(agent.role);
    setProviderSlug(agent.provider_slug);
    setModelName(agent.model_name);
    setSystemPrompt(agent.system_prompt);
    setMaxTokens(agent.max_tokens);
    setMaxSteps(agent.max_steps);
    setTimeoutSeconds(agent.timeout_seconds);
    setPermissions(agent.permissions);
  };

  const togglePermission = (scope: string) => {
    setPermissions((current) =>
      current.includes(scope) ? current.filter((item) => item !== scope) : [...current, scope],
    );
  };

  const handleProviderChange = (nextProvider: string) => {
    setProviderSlug(nextProvider);
    const defaultModel = DEFAULT_MODELS[nextProvider];
    if (defaultModel && !editingSlug) {
      setModelName(defaultModel);
    }
  };

  const handleSaveSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    saveMutation.mutate();
  };

  const handleDryRunSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!activeAgent || !taskPrompt.trim()) {
      return;
    }
    dryRunMutation.mutate(activeAgent.slug);
  };

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="blue">Mission 010</Badge>
            <Badge variant="rose">
              <Lock className="h-3 w-3" aria-hidden="true" />
              shell:exec locked
            </Badge>
          </div>
          <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight">
            <Bot className="h-6 w-6 text-[var(--af-cyan-text)]" aria-hidden="true" />
            Agent Studio
          </h1>
          <p className="max-w-3xl text-sm leading-6 text-[var(--af-text-muted)]">
            Persist least-privilege agent templates in MySQL 8.4 with hard token, step, and timeout
            budgets, and preview responses safely via the Model Gateway dry-run endpoint.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={startCreate}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--af-blue)] px-3 py-2 text-xs font-medium text-white hover:opacity-90 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            New Agent
          </button>
          <button
            type="button"
            onClick={() => void agentsQuery.refetch()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Refresh
          </button>
        </div>
      </header>

      {agentsQuery.isError ? (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-xs text-[var(--af-text)]"
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
          <div>
            <p className="font-semibold">Agent Studio storage is unavailable</p>
            <p className="mt-0.5 text-[var(--af-text-muted)]">
              Ensure FastAPI and MySQL 8.4 (with Alembic migration 0002) are running (
              {formatError(agentsQuery.error)}).
            </p>
          </div>
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-12">
        <section
          aria-label="Persisted agents"
          className="flex flex-col gap-3 lg:col-span-5"
        >
          <h2 className="text-xs font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
            Registered Agents ({agents.length})
          </h2>

          {agents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[var(--af-border)] bg-[var(--af-surface)] p-6 text-xs text-[var(--af-text-muted)]">
              No agents saved yet. Use the form on the right to create your first least-privilege
              template.
            </div>
          ) : (
            <ul className="flex flex-col gap-3">
              {agents.map((agent) => {
                const isSelected = activeAgent?.slug === agent.slug;
                const confirmingDelete = pendingDeleteSlug === agent.slug;
                return (
                  <li
                    key={agent.id}
                    className={`flex flex-col gap-3 rounded-2xl border p-4 transition-colors ${
                      isSelected
                        ? "border-[var(--af-blue)] bg-[var(--af-blue)]/8"
                        : "border-[var(--af-border)] bg-[var(--af-surface)]"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-semibold tracking-tight">{agent.name}</p>
                        <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                          {agent.slug} · {agent.role} · v{agent.version}
                        </p>
                      </div>
                      <Badge
                        variant={
                          agent.provider_slug === "demo"
                            ? "amber"
                            : agent.provider_slug === "lm-studio"
                              ? "cyan"
                              : "rose"
                        }
                      >
                        {agent.provider_slug}
                      </Badge>
                    </div>

                    <div className="flex flex-wrap gap-1.5 font-mono text-[10px] text-[var(--af-text-muted)]">
                      <Badge variant="neutral">{agent.model_name}</Badge>
                      <Badge variant="neutral">max {agent.max_tokens} tok</Badge>
                      <Badge variant="neutral">{agent.max_steps} steps</Badge>
                      <Badge variant="neutral">{agent.timeout_seconds}s</Badge>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedSlug(agent.slug)}
                        aria-pressed={isSelected}
                        className="rounded-md bg-[var(--af-blue)] px-2.5 py-1 text-xs font-medium text-white hover:opacity-90"
                      >
                        {isSelected ? "Selected" : "Select"}
                      </button>
                      <button
                        type="button"
                        onClick={() => startEdit(agent)}
                        className="rounded-md border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2.5 py-1 text-xs font-medium hover:border-[var(--af-blue)]/50"
                      >
                        Edit
                      </button>
                      {confirmingDelete ? (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => deleteMutation.mutate(agent.slug)}
                            className="rounded-md bg-rose-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-rose-500"
                          >
                            Confirm delete
                          </button>
                          <button
                            type="button"
                            onClick={() => setPendingDeleteSlug(null)}
                            className="rounded-md border border-[var(--af-border)] px-2 py-1 text-xs text-[var(--af-text-muted)]"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setPendingDeleteSlug(agent.slug)}
                          aria-label={`Delete ${agent.slug}`}
                          className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] px-2.5 py-1 text-xs text-[var(--af-text-muted)] hover:border-rose-500/50 hover:text-rose-500"
                        >
                          <Trash2 className="h-3 w-3" aria-hidden="true" />
                          Delete
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section
          aria-label="Agent configuration form"
          className="rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 lg:col-span-7"
        >
          <h2 className="text-sm font-semibold tracking-tight">
            {editingSlug ? `Edit Agent: ${editingSlug}` : "Create Agent Template"}
          </h2>

          <form onSubmit={handleSaveSubmit} className="mt-4 flex flex-col gap-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Slug (kebab-case)
                <input
                  type="text"
                  value={slug}
                  disabled={Boolean(editingSlug)}
                  required
                  pattern="^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$"
                  onChange={(event) => setSlug(event.target.value)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)] disabled:opacity-60"
                />
              </label>

              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Name
                <input
                  type="text"
                  value={name}
                  required
                  minLength={2}
                  maxLength={120}
                  onChange={(event) => setName(event.target.value)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 text-xs text-[var(--af-text)]"
                />
              </label>

              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Role
                <input
                  type="text"
                  value={role}
                  required
                  minLength={2}
                  maxLength={64}
                  onChange={(event) => setRole(event.target.value)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 text-xs text-[var(--af-text)]"
                />
              </label>

              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Provider
                <select
                  value={providerSlug}
                  onChange={(event) => handleProviderChange(event.target.value)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 text-xs text-[var(--af-text)]"
                >
                  <option value="demo">demo (offline)</option>
                  <option value="lm-studio">lm-studio (local)</option>
                  <option value="openai">openai (opt-in cloud)</option>
                </select>
              </label>
            </div>

            <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
              Model Name
              <input
                type="text"
                value={modelName}
                onChange={(event) => setModelName(event.target.value)}
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)]"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
              System Prompt (max 4000 chars)
              <textarea
                value={systemPrompt}
                required
                maxLength={4000}
                rows={3}
                onChange={(event) => setSystemPrompt(event.target.value)}
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)]"
              />
            </label>

            <div className="grid gap-3 sm:grid-cols-3">
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Max Tokens (1–4096)
                <input
                  type="number"
                  min={1}
                  max={4096}
                  value={maxTokens}
                  onChange={(event) => setMaxTokens(Number(event.target.value) || 512)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)]"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Max Steps (1–20)
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={maxSteps}
                  onChange={(event) => setMaxSteps(Number(event.target.value) || 5)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)]"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Timeout s (1–120)
                <input
                  type="number"
                  min={1}
                  max={120}
                  value={timeoutSeconds}
                  onChange={(event) => setTimeoutSeconds(Number(event.target.value) || 30)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)]"
                />
              </label>
            </div>

            <fieldset className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-3">
              <legend className="px-1 text-[11px] font-semibold text-[var(--af-text-muted)]">
                Least-Privilege Permissions
              </legend>
              <div className="flex flex-wrap gap-3 text-xs">
                {allowedPermissions.map((scope) => (
                  <label key={scope} className="inline-flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={permissions.includes(scope)}
                      onChange={() => togglePermission(scope)}
                    />
                    <span className="font-mono">{scope}</span>
                  </label>
                ))}
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--af-text-muted)]">
                <Lock className="h-3 w-3 text-rose-500" aria-hidden="true" />
                <span>Locked in v0.1.0:</span>
                {blockedPermissions.map((scope) => (
                  <span
                    key={scope}
                    className="rounded border border-rose-500/35 bg-rose-500/10 px-1.5 py-0.5 font-mono text-[10px] text-rose-600 dark:text-rose-300"
                  >
                    {scope}
                  </span>
                ))}
              </div>
            </fieldset>

            {saveMutation.isError ? (
              <div
                role="alert"
                className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs"
              >
                {formatError(saveMutation.error)}
              </div>
            ) : null}

            {deleteMutation.isError ? (
              <div
                role="alert"
                className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs"
              >
                {formatError(deleteMutation.error)}
              </div>
            ) : null}

            <div className="flex flex-wrap justify-end gap-2 pt-1">
              {editingSlug ? (
                <button
                  type="button"
                  onClick={startCreate}
                  className="rounded-lg border border-[var(--af-border)] px-3 py-2 text-xs font-medium text-[var(--af-text-muted)]"
                >
                  Cancel Edit
                </button>
              ) : null}
              <button
                type="submit"
                disabled={saveMutation.isPending}
                className="rounded-lg bg-[var(--af-blue)] px-4 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-60"
              >
                {saveMutation.isPending
                  ? "Saving..."
                  : editingSlug
                    ? "Save Changes"
                    : "Create Agent"}
              </button>
            </div>
          </form>
        </section>
      </div>

      {activeAgent ? (
        <section
          aria-label="Agent dry-run preview"
          className="grid gap-6 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 lg:grid-cols-2"
        >
          <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-sm font-semibold tracking-tight">
                Dry-Run Preview: <span className="font-mono">{activeAgent.slug}</span>
              </h2>
              <Badge variant="neutral">cap {activeAgent.max_tokens} tok</Badge>
            </div>

            <form onSubmit={handleDryRunSubmit} className="flex flex-col gap-3">
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Task Prompt (not stored in audit or run summary)
                <textarea
                  value={taskPrompt}
                  required
                  maxLength={4000}
                  rows={3}
                  onChange={(event) => setTaskPrompt(event.target.value)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)]"
                />
              </label>
              <div>
                <button
                  type="submit"
                  disabled={dryRunMutation.isPending || !taskPrompt.trim()}
                  className="inline-flex items-center gap-2 rounded-lg bg-[var(--af-cyan)] px-4 py-2 text-xs font-semibold text-slate-950 hover:opacity-90 disabled:opacity-60"
                >
                  <Play className="h-3.5 w-3.5" aria-hidden="true" />
                  {dryRunMutation.isPending ? "Running..." : "Run Dry-Run"}
                </button>
              </div>
            </form>

            {dryRunMutation.isError ? (
              <div
                role="alert"
                className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs"
              >
                {formatError(dryRunMutation.error)}
              </div>
            ) : null}

            {dryRunMutation.isSuccess ? (
              <div className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant={dryRunMutation.data.is_demo ? "amber" : "emerald"}>
                    {dryRunMutation.data.is_demo ? "DEMO OUTPUT" : "LIVE OUTPUT"}
                  </Badge>
                  <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                    {dryRunMutation.data.total_tokens} tok · {dryRunMutation.data.latency_ms}ms ·
                    run={dryRunMutation.data.run_persisted ? "db" : "ephemeral"}
                  </span>
                </div>
                <p className="whitespace-pre-wrap text-xs leading-5 text-[var(--af-text)]">
                  {dryRunMutation.data.content}
                </p>
              </div>
            ) : null}
          </div>

          <div className="flex flex-col gap-3">
            <h2 className="text-sm font-semibold tracking-tight">Recent Dry-Run Metadata</h2>
            {(runsQuery.data ?? []).length === 0 ? (
              <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
                No runs recorded for <span className="font-mono">{activeAgent.slug}</span> yet.
              </p>
            ) : (
              <ul className="flex flex-col gap-2">
                {(runsQuery.data ?? []).map((run) => (
                  <li
                    key={run.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant={
                          run.status === "succeeded"
                            ? "emerald"
                            : run.status === "denied"
                              ? "rose"
                              : "amber"
                        }
                      >
                        {run.status}
                      </Badge>
                      {run.is_demo ? <Badge variant="amber">DEMO</Badge> : null}
                      <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                        {run.provider_slug}
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                      p:{run.prompt_tokens ?? "-"} / c:{run.completion_tokens ?? "-"} ·{" "}
                      {run.latency_ms ?? "-"}ms
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      ) : null}
    </div>
  );
}
