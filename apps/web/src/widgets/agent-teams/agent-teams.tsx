"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  Crown,
  Play,
  Plus,
  RefreshCw,
  ShieldAlert,
  Trash2,
  Users,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { AgentListResponseSchema } from "@/shared/lib/agents-client";
import {
  type OrchestrationMode,
  type TeamMemberPayload,
  type TeamRole,
  type TeamRunResponse,
  createTeam,
  deleteTeam,
  fetchTeamRuns,
  fetchTeams,
  runTeam,
} from "@/shared/lib/teams-client";

const ROLE_OPTIONS: ReadonlyArray<TeamRole> = ["lead", "reviewer", "specialist", "verifier"];

function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (configured) {
    return configured.replace(/\/+$/, "");
  }
  return "http://127.0.0.1:8000";
}

async function fetchAvailableAgents() {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/agents`, {
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Unable to load agents (HTTP ${response.status}).`);
  }
  const data = await response.json();
  return AgentListResponseSchema.parse(data).agents;
}

export function AgentTeams() {
  const queryClient = useQueryClient();
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [confirmDeleteSlug, setConfirmDeleteSlug] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [description, setDescription] = useState("");
  const [mode, setMode] = useState<OrchestrationMode>("sequential");
  const [maxTurns, setMaxTurns] = useState(6);
  const [maxTokensPerTurn, setMaxTokensPerTurn] = useState(512);
  const [timeoutSeconds, setTimeoutSeconds] = useState(30);
  const [draftMembers, setDraftMembers] = useState<TeamMemberPayload[]>([]);
  const [formError, setFormError] = useState<string | null>(null);

  const [taskPrompt, setTaskPrompt] = useState("");
  const [runTemperature, setRunTemperature] = useState(0.2);
  const [lastRun, setLastRun] = useState<TeamRunResponse | null>(null);
  const [runError, setRunError] = useState<string | null>(null);

  const teamsQuery = useQuery({
    queryKey: ["teams"],
    queryFn: fetchTeams,
  });

  const agentsQuery = useQuery({
    queryKey: ["agents", "for-teams"],
    queryFn: fetchAvailableAgents,
  });

  const teams = teamsQuery.data?.teams ?? [];
  const agents = agentsQuery.data ?? [];
  const activeTeam = teams.find((team) => team.slug === selectedSlug) ?? teams[0] ?? null;

  const runsQuery = useQuery({
    queryKey: ["teams", "runs", activeTeam?.slug ?? "none"],
    queryFn: () => fetchTeamRuns(activeTeam!.slug),
    enabled: activeTeam !== null,
  });

  const createMutation = useMutation({
    mutationFn: createTeam,
    onSuccess: (created) => {
      setFormError(null);
      setName("");
      setSlug("");
      setDescription("");
      setDraftMembers([]);
      setSelectedSlug(created.slug);
      void queryClient.invalidateQueries({ queryKey: ["teams"] });
    },
    onError: (err: Error) => {
      setFormError(err.message);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteTeam,
    onSuccess: (_result, deletedSlug) => {
      setConfirmDeleteSlug(null);
      if (selectedSlug === deletedSlug) {
        setSelectedSlug(null);
        setLastRun(null);
      }
      void queryClient.invalidateQueries({ queryKey: ["teams"] });
    },
  });

  const runMutation = useMutation({
    mutationFn: (vars: { slug: string; taskPrompt: string; temperature: number }) =>
      runTeam(vars.slug, {
        task_prompt: vars.taskPrompt,
        temperature: vars.temperature,
      }),
    onSuccess: (result) => {
      setRunError(null);
      setLastRun(result);
      void queryClient.invalidateQueries({ queryKey: ["teams", "runs", result.team_slug] });
    },
    onError: (err: Error, vars) => {
      setRunError(err.message);
      void queryClient.invalidateQueries({ queryKey: ["teams", "runs", vars.slug] });
    },
  });

  function handleAddMember() {
    const used = new Set(draftMembers.map((member) => member.agent_slug));
    const nextAgent = agents.find((agent) => !used.has(agent.slug));
    if (!nextAgent) {
      setFormError("No unused agents left in Agent Studio.");
      return;
    }
    setFormError(null);
    const defaultRole: TeamRole = draftMembers.length === 0 ? "lead" : "specialist";
    setDraftMembers((prev) => [
      ...prev,
      {
        agent_slug: nextAgent.slug,
        team_role: defaultRole,
        step_order: prev.length + 1,
        is_required: true,
      },
    ]);
  }

  function handleUpdateMember(index: number, patch: Partial<TeamMemberPayload>) {
    setDraftMembers((prev) =>
      prev.map((member, idx) => (idx === index ? { ...member, ...patch } : member)),
    );
  }

  function handleRemoveMember(index: number) {
    setDraftMembers((prev) =>
      prev
        .filter((_, idx) => idx !== index)
        .map((member, idx) => ({ ...member, step_order: idx + 1 })),
    );
  }

  function handleCreateSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    if (draftMembers.length === 0) {
      setFormError("Add at least one Agent Studio member before creating a team.");
      return;
    }
    createMutation.mutate({
      slug: slug.trim().toLowerCase(),
      name: name.trim(),
      description: description.trim() || undefined,
      orchestration_mode: mode,
      max_turns: maxTurns,
      max_tokens_per_turn: maxTokensPerTurn,
      timeout_seconds: timeoutSeconds,
      members: draftMembers,
    });
  }

  function handleRunSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeTeam) {
      return;
    }
    const trimmed = taskPrompt.trim();
    if (!trimmed) {
      setRunError("Enter a task prompt before starting a team run.");
      return;
    }
    setRunError(null);
    runMutation.mutate({
      slug: activeTeam.slug,
      taskPrompt: trimmed,
      temperature: runTemperature,
    });
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-500/20 pb-5">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-sky-500">
            <Users className="h-4 w-4" aria-hidden="true" />
            <span>Orchestration</span>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">Agent Teams</h1>
          <p className="max-w-2xl text-sm opacity-75">
            Assemble least-privilege Agent Studio specialists into{" "}
            <span className="font-mono">sequential</span> or{" "}
            <span className="font-mono">supervisor</span> teams. Runs route through Model Gateway
            with outbound secret guards, daily UTC spend caps, and redacted metadata history.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            void queryClient.invalidateQueries({ queryKey: ["teams"] });
            void queryClient.invalidateQueries({ queryKey: ["agents", "for-teams"] });
          }}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-500/25 px-3 py-2 text-xs font-medium transition hover:bg-slate-500/10"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Refresh</span>
        </button>
      </header>

      <div className="grid gap-6 xl:grid-cols-[360px_1fr]">
        <section
          aria-label="Saved agent teams"
          className="space-y-3 rounded-xl border border-slate-500/20 bg-slate-500/5 p-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold tracking-tight">Saved Teams ({teams.length})</h2>
            <span className="font-mono text-[11px] opacity-65">MySQL 8.4</span>
          </div>

          {teamsQuery.isLoading ? (
            <p className="text-xs opacity-70">Loading teams...</p>
          ) : teamsQuery.isError ? (
            <p className="text-xs text-rose-500">
              Unable to load teams: {(teamsQuery.error as Error).message}
            </p>
          ) : teams.length === 0 ? (
            <p className="rounded-lg border border-dashed border-slate-500/25 p-4 text-xs opacity-75">
              No agent teams configured yet. Assemble your first squad using the builder on the
              right.
            </p>
          ) : (
            <ul className="space-y-2">
              {teams.map((team) => {
                const isSelected = activeTeam?.slug === team.slug;
                return (
                  <li
                    key={team.id}
                    className={`rounded-lg border p-3 transition ${
                      isSelected
                        ? "border-sky-500/60 bg-sky-500/10"
                        : "border-slate-500/20 hover:bg-slate-500/10"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedSlug(team.slug);
                        setLastRun(null);
                        setRunError(null);
                      }}
                      className="w-full text-left"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold">{team.name}</span>
                        <span className="rounded border border-slate-500/30 px-1.5 py-0.5 font-mono text-[10px] uppercase">
                          {team.orchestration_mode}
                        </span>
                      </div>
                      <p className="mt-0.5 font-mono text-[11px] opacity-70">{team.slug}</p>
                      <div className="mt-2 flex items-center justify-between text-[11px] opacity-75">
                        <span>{team.members.length} members</span>
                        <span className="font-mono">v{team.version}</span>
                      </div>
                    </button>

                    <div className="mt-2 flex items-center justify-end gap-2 border-t border-slate-500/15 pt-2">
                      {confirmDeleteSlug === team.slug ? (
                        <>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteSlug(null)}
                            className="rounded border border-slate-500/30 px-2 py-1 text-[11px]"
                          >
                            Cancel
                          </button>
                          <button
                            type="button"
                            onClick={() => deleteMutation.mutate(team.slug)}
                            disabled={deleteMutation.isPending}
                            className="rounded bg-rose-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-rose-500"
                          >
                            Confirm Delete
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteSlug(team.slug)}
                          aria-label={`Delete team ${team.slug}`}
                          className="inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] text-rose-500 hover:bg-rose-500/10"
                        >
                          <Trash2 className="h-3 w-3" aria-hidden="true" />
                          <span>Delete</span>
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}

          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-[11px]">
            <div className="flex items-center gap-1.5 font-semibold text-amber-500">
              <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Inherited Least-Privilege</span>
            </div>
            <p className="mt-1 opacity-80">
              High-risk scopes (<span className="font-mono">shell:exec</span>,{" "}
              <span className="font-mono">git:push</span>,{" "}
              <span className="font-mono">fs:delete</span>) stay locked across every team member.
            </p>
          </div>
        </section>

        <div className="space-y-6">
          <section
            aria-label="Create agent team"
            className="rounded-xl border border-slate-500/20 bg-slate-500/5 p-5"
          >
            <h2 className="text-sm font-semibold tracking-tight">Create Agent Team</h2>
            {agents.length === 0 && !agentsQuery.isLoading ? (
              <p className="mt-2 text-xs opacity-75">
                No agents found yet. Create agents in{" "}
                <Link href="/agents" className="text-sky-500 underline">
                  Agent Studio
                </Link>{" "}
                first.
              </p>
            ) : null}

            <form onSubmit={handleCreateSubmit} className="mt-4 space-y-4">
              <div className="grid gap-3 md:grid-cols-2">
                <label className="space-y-1 text-xs">
                  <span className="font-medium opacity-80">Team Name</span>
                  <input
                    required
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    placeholder="PR Review Squad"
                    className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-medium opacity-80">Team Slug</span>
                  <input
                    required
                    value={slug}
                    onChange={(event) => setSlug(event.target.value)}
                    placeholder="pr-review-squad"
                    className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 font-mono text-sm"
                  />
                </label>
              </div>

              <label className="block space-y-1 text-xs">
                <span className="font-medium opacity-80">Description</span>
                <input
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  placeholder="Optional mission scope for this team."
                  className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 text-sm"
                />
              </label>

              <div className="grid gap-3 sm:grid-cols-4">
                <label className="space-y-1 text-xs">
                  <span className="font-medium opacity-80">Orchestration Mode</span>
                  <select
                    value={mode}
                    onChange={(event) => setMode(event.target.value as OrchestrationMode)}
                    className="w-full rounded-lg border border-slate-500/25 bg-[var(--af-surface)] text-[var(--af-text)] px-2.5 py-2 text-sm"
                  >
                    <option value="sequential">sequential</option>
                    <option value="supervisor">supervisor</option>
                  </select>
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-medium opacity-80">Max Turns</span>
                  <input
                    type="number"
                    min={1}
                    max={12}
                    value={maxTurns}
                    onChange={(event) => setMaxTurns(Number(event.target.value))}
                    className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 font-mono text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-medium opacity-80">Max Tokens / Turn</span>
                  <input
                    type="number"
                    min={1}
                    max={4096}
                    value={maxTokensPerTurn}
                    onChange={(event) => setMaxTokensPerTurn(Number(event.target.value))}
                    className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 font-mono text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-medium opacity-80">Timeout (s)</span>
                  <input
                    type="number"
                    min={1}
                    max={120}
                    value={timeoutSeconds}
                    onChange={(event) => setTimeoutSeconds(Number(event.target.value))}
                    className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 font-mono text-sm"
                  />
                </label>
              </div>

              <div className="space-y-2 rounded-lg border border-slate-500/20 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-xs font-semibold">Team Roster ({draftMembers.length}/8)</h3>
                    <p className="text-[11px] opacity-70">
                      {mode === "supervisor"
                        ? "Supervisor mode requires exactly 1 lead and at least 1 specialist (plan -> specialists -> synthesis)."
                        : "Sequential mode executes members strictly in ascending step order."}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleAddMember}
                    disabled={agents.length === 0 || draftMembers.length >= 8}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-500/25 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-500/10 disabled:opacity-50"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Add Member</span>
                  </button>
                </div>

                {draftMembers.map((member, index) => (
                  <div
                    key={`${member.agent_slug}-${index}`}
                    className="grid items-center gap-2 sm:grid-cols-[1fr_140px_90px_auto]"
                  >
                    <select
                      aria-label={`Member ${index + 1} agent`}
                      value={member.agent_slug}
                      onChange={(event) =>
                        handleUpdateMember(index, { agent_slug: event.target.value })
                      }
                      className="rounded-lg border border-slate-500/25 bg-[var(--af-surface)] text-[var(--af-text)] px-2.5 py-1.5 font-mono text-xs"
                    >
                      {agents.map((agent) => (
                        <option key={agent.slug} value={agent.slug}>
                          {agent.slug} ({agent.provider_slug})
                        </option>
                      ))}
                    </select>

                    <select
                      aria-label={`Member ${index + 1} role`}
                      value={member.team_role}
                      onChange={(event) =>
                        handleUpdateMember(index, { team_role: event.target.value as TeamRole })
                      }
                      className="rounded-lg border border-slate-500/25 bg-[var(--af-surface)] text-[var(--af-text)] px-2.5 py-1.5 text-xs"
                    >
                      {ROLE_OPTIONS.map((roleOption) => (
                        <option key={roleOption} value={roleOption}>
                          {roleOption}
                        </option>
                      ))}
                    </select>

                    <input
                      aria-label={`Member ${index + 1} order`}
                      type="number"
                      min={1}
                      max={20}
                      value={member.step_order}
                      onChange={(event) =>
                        handleUpdateMember(index, { step_order: Number(event.target.value) })
                      }
                      className="rounded-lg border border-slate-500/25 bg-transparent px-2.5 py-1.5 font-mono text-xs"
                    />

                    <button
                      type="button"
                      onClick={() => handleRemoveMember(index)}
                      aria-label={`Remove member ${index + 1}`}
                      className="rounded border border-slate-500/25 px-2 py-1.5 text-xs text-rose-500 hover:bg-rose-500/10"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>

              {formError ? <p className="text-xs text-rose-500">{formError}</p> : null}

              <button
                type="submit"
                disabled={createMutation.isPending}
                className="inline-flex items-center gap-2 rounded-lg bg-sky-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-sky-500 disabled:opacity-50"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{createMutation.isPending ? "Creating..." : "Create Team"}</span>
              </button>
            </form>
          </section>

          {activeTeam ? (
            <>
              <section
                aria-label="Run selected team"
                className="space-y-4 rounded-xl border border-slate-500/20 bg-slate-500/5 p-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-sm font-semibold tracking-tight">
                      Run Team: <span className="font-mono">{activeTeam.slug}</span>
                    </h2>
                    <p className="text-xs opacity-70">
                      Mode: <span className="font-mono">{activeTeam.orchestration_mode}</span> • Max
                      turns: {activeTeam.max_turns} • Token cap/turn:{" "}
                      {activeTeam.max_tokens_per_turn}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {activeTeam.members.map((member, idx) => (
                    <div key={member.id} className="inline-flex items-center gap-2">
                      <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-500/25 px-2.5 py-1 text-xs">
                        {member.team_role === "lead" ? (
                          <Crown className="h-3 w-3 text-amber-500" aria-hidden="true" />
                        ) : null}
                        <span className="font-mono font-medium">{member.agent_slug}</span>
                        <span className="opacity-65">({member.team_role})</span>
                      </span>
                      {idx < activeTeam.members.length - 1 ? (
                        <ArrowRight className="h-3.5 w-3.5 opacity-50" aria-hidden="true" />
                      ) : null}
                    </div>
                  ))}
                </div>

                <form onSubmit={handleRunSubmit} className="space-y-3">
                  <label className="block space-y-1 text-xs">
                    <span className="font-medium opacity-80">Team Task Prompt</span>
                    <textarea
                      rows={3}
                      value={taskPrompt}
                      onChange={(event) => setTaskPrompt(event.target.value)}
                      placeholder="Review the proposed session cookie hardening changes and return a release verdict."
                      className="w-full rounded-lg border border-slate-500/25 bg-transparent px-3 py-2 text-sm"
                    />
                  </label>
                  <div className="flex flex-wrap items-end justify-between gap-3">
                    <label className="space-y-1 text-xs">
                      <span className="font-medium opacity-80">Temperature</span>
                      <input
                        type="number"
                        step="0.1"
                        min={0}
                        max={2}
                        value={runTemperature}
                        onChange={(event) => setRunTemperature(Number(event.target.value))}
                        className="block w-24 rounded-lg border border-slate-500/25 bg-transparent px-2.5 py-1.5 font-mono text-sm"
                      />
                    </label>
                    <button
                      type="submit"
                      disabled={runMutation.isPending}
                      className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
                    >
                      <Play className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{runMutation.isPending ? "Running..." : "Run Team"}</span>
                    </button>
                  </div>
                </form>

                {runError ? <p className="text-xs text-rose-500">{runError}</p> : null}

                {lastRun && lastRun.team_slug === activeTeam.slug ? (
                  <div className="space-y-3 border-t border-slate-500/20 pt-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded px-2 py-0.5 font-mono text-[11px] font-semibold ${
                            lastRun.is_demo
                              ? "bg-amber-500/15 text-amber-500"
                              : "bg-emerald-500/15 text-emerald-500"
                          }`}
                        >
                          {lastRun.is_demo ? "DEMO OUTPUT" : "LIVE OUTPUT"}
                        </span>
                        <span className="font-mono text-xs opacity-75">
                          {lastRun.turns_executed} turns • {lastRun.total_tokens} tokens •{" "}
                          {lastRun.total_latency_ms}ms
                        </span>
                      </div>
                      <span className="font-mono text-[11px] opacity-65">
                        run_persisted={String(lastRun.run_persisted)}
                      </span>
                    </div>

                    <div className="space-y-2">
                      {lastRun.turns.map((turn) => (
                        <article
                          key={`${turn.turn_index}-${turn.agent_slug}-${turn.stage}`}
                          className="rounded-lg border border-slate-500/20 p-3"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-mono font-semibold">
                                #{turn.turn_index} {turn.stage}
                              </span>
                              <span className="font-mono opacity-80">{turn.agent_slug}</span>
                              <span className="rounded border border-slate-500/25 px-1.5 py-0.5 text-[10px]">
                                {turn.team_role}
                              </span>
                            </div>
                            <span className="font-mono text-[11px] opacity-65">
                              {turn.provider_slug} • {turn.total_tokens} tok • {turn.latency_ms}ms
                            </span>
                          </div>
                          <pre className="mt-2 whitespace-pre-wrap break-words font-mono text-xs opacity-85">
                            {turn.content}
                          </pre>
                        </article>
                      ))}
                    </div>
                  </div>
                ) : null}
              </section>

              <section
                aria-label="Recent team run metadata"
                className="space-y-3 rounded-xl border border-slate-500/20 bg-slate-500/5 p-5"
              >
                <h2 className="text-sm font-semibold tracking-tight">Recent Team Run Metadata</h2>
                {(runsQuery.data ?? []).length === 0 ? (
                  <p className="text-xs opacity-70">
                    No runs recorded for <span className="font-mono">{activeTeam.slug}</span> yet.
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {(runsQuery.data ?? []).map((run) => (
                      <li key={run.id} className="rounded-lg border border-slate-500/20 p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                          <div className="flex items-center gap-2">
                            <span className="font-mono font-semibold uppercase">{run.status}</span>
                            <span className="rounded border border-slate-500/25 px-1.5 py-0.5 font-mono text-[10px]">
                              {run.orchestration_mode}
                            </span>
                            <span className="font-mono text-[10px] opacity-70">
                              {run.is_demo ? "DEMO" : "LIVE"}
                            </span>
                          </div>
                          <span className="font-mono text-[11px] opacity-65">
                            {run.turns_executed} turns • {run.total_tokens} tok •{" "}
                            {run.total_latency_ms}ms
                          </span>
                        </div>
                        {run.transcript_summary_json ? (
                          <pre className="mt-2 overflow-x-auto rounded bg-slate-500/10 p-2 font-mono text-[11px] opacity-80">
                            {JSON.stringify(run.transcript_summary_json, null, 2)}
                          </pre>
                        ) : null}
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
