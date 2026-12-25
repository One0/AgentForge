"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CircleCheck,
  CirclePause,
  CircleX,
  Database,
  Play,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  cancelWorkflowRun,
  createWorkflow,
  decideApproval,
  DEFAULT_WORKFLOW_PAYLOAD,
  DEFAULT_WORKFLOW_SLUG,
  fetchWorkflowRunDetail,
  fetchWorkflowRuns,
  fetchWorkflows,
  startWorkflowRun,
  WorkflowApiError,
  type WorkflowRunItem,
} from "@/shared/lib/workflows-client";
import { Badge, type BadgeVariant } from "@/shared/ui/badge";

function runStatusVariant(status: WorkflowRunItem["status"]): BadgeVariant {
  switch (status) {
    case "succeeded":
      return "emerald";
    case "paused":
      return "amber";
    case "cancelled":
    case "failed":
      return "rose";
    case "running":
      return "cyan";
    default:
      return "neutral";
  }
}

export function LiveWorkflowsPanel() {
  const queryClient = useQueryClient();
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [decisionNote, setDecisionNote] = useState("");
  const [actionMessage, setActionMessage] = useState<{
    tone: "ok" | "error";
    text: string;
  } | null>(null);

  const workflowsQuery = useQuery({
    queryKey: ["workflows"],
    queryFn: ({ signal }) => fetchWorkflows(publicEnv.apiBaseUrl, signal),
    retry: false,
  });

  const activeWorkflow =
    workflowsQuery.data?.workflows.find((item) => item.slug === DEFAULT_WORKFLOW_SLUG) ??
    workflowsQuery.data?.workflows[0] ??
    null;

  const activeSlug = activeWorkflow?.slug ?? null;

  const runsQuery = useQuery({
    queryKey: ["workflow-runs", activeSlug],
    queryFn: ({ signal }) =>
      activeSlug ? fetchWorkflowRuns(publicEnv.apiBaseUrl, activeSlug, 8, signal) : null,
    enabled: activeSlug !== null,
    retry: false,
  });

  const runs = runsQuery.data?.runs ?? [];
  const effectiveRunId = selectedRunId ?? runs[0]?.id ?? null;

  const runDetailQuery = useQuery({
    queryKey: ["workflow-run", effectiveRunId],
    queryFn: ({ signal }) =>
      effectiveRunId ? fetchWorkflowRunDetail(publicEnv.apiBaseUrl, effectiveRunId, signal) : null,
    enabled: effectiveRunId !== null,
    retry: false,
  });

  const startRunMutation = useMutation({
    mutationFn: async () => {
      let targetSlug = activeSlug ?? DEFAULT_WORKFLOW_SLUG;
      if (!activeWorkflow) {
        try {
          await createWorkflow(publicEnv.apiBaseUrl, DEFAULT_WORKFLOW_PAYLOAD);
          targetSlug = DEFAULT_WORKFLOW_SLUG;
        } catch (err) {
          if (!(err instanceof WorkflowApiError && err.code === "workflow_slug_conflict")) {
            throw err;
          }
          targetSlug = DEFAULT_WORKFLOW_SLUG;
        }
      }
      const key = `cc-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      return startWorkflowRun(publicEnv.apiBaseUrl, targetSlug, key);
    },
    onSuccess: async (detail) => {
      setSelectedRunId(detail.run.id);
      setActionMessage({
        tone: "ok",
        text: `Persisted run ${detail.run.id.slice(0, 8)} paused at Approval Gate in MySQL 8.4.`,
      });
      await queryClient.invalidateQueries({ queryKey: ["workflows"] });
      await queryClient.invalidateQueries({ queryKey: ["workflow-runs"] });
      await queryClient.invalidateQueries({ queryKey: ["workflow-run", detail.run.id] });
    },
    onError: (err) => {
      setActionMessage({
        tone: "error",
        text: err instanceof Error ? err.message : "Failed to start live workflow run.",
      });
    },
  });

  const decideMutation = useMutation({
    mutationFn: async (params: { approvalId: string; decision: "approved" | "rejected" }) =>
      decideApproval(publicEnv.apiBaseUrl, params.approvalId, params.decision, decisionNote),
    onSuccess: async (res) => {
      setDecisionNote("");
      setActionMessage({
        tone: "ok",
        text: `Decision '${res.approval.status}' persisted (audit_persisted=${String(res.audit_persisted)}).`,
      });
      await queryClient.invalidateQueries({ queryKey: ["workflow-runs"] });
      await queryClient.invalidateQueries({ queryKey: ["workflow-run", res.run.id] });
    },
    onError: (err) => {
      setActionMessage({
        tone: "error",
        text: err instanceof Error ? err.message : "Failed to persist approval decision.",
      });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: async (runId: string) => cancelWorkflowRun(publicEnv.apiBaseUrl, runId),
    onSuccess: async (detail) => {
      setActionMessage({
        tone: "ok",
        text: `Run ${detail.run.id.slice(0, 8)} cancelled and pending approval expired.`,
      });
      await queryClient.invalidateQueries({ queryKey: ["workflow-runs"] });
      await queryClient.invalidateQueries({ queryKey: ["workflow-run", detail.run.id] });
    },
    onError: (err) => {
      setActionMessage({
        tone: "error",
        text: err instanceof Error ? err.message : "Failed to cancel workflow run.",
      });
    },
  });

  const detail = runDetailQuery.data;
  const pendingApproval = detail?.approvals.find((item) => item.status === "pending") ?? null;

  return (
    <section
      aria-label="Live Workflows and Persistent Approval Gates"
      className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="emerald">LIVE (MySQL 8.4)</Badge>
            <Badge variant="blue">Mission 013</Badge>
            <Badge variant="amber">Simulated steps · Live gate</Badge>
          </div>
          <h2 className="flex items-center gap-2 text-lg font-semibold tracking-tight">
            <Database className="h-4 w-4 text-emerald-500" aria-hidden="true" />
            Persistent Workflows &amp; Approval Gates
          </h2>
          <p className="max-w-2xl text-xs leading-5 text-[var(--af-text-muted)]">
            Pre-gate pipeline steps are deterministic simulations. Workflow definitions,
            idempotency keys, approval decisions, and redacted audit events persist atomically in
            MySQL 8.4.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => startRunMutation.mutate()}
            disabled={startRunMutation.isPending || workflowsQuery.isError}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white transition-colors hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-55 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-500"
          >
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            {startRunMutation.isPending ? "Starting..." : "Start Live Run (MySQL)"}
          </button>
          <button
            type="button"
            onClick={() => {
              void queryClient.invalidateQueries({ queryKey: ["workflows"] });
              void queryClient.invalidateQueries({ queryKey: ["workflow-runs"] });
              if (effectiveRunId) {
                void queryClient.invalidateQueries({ queryKey: ["workflow-run", effectiveRunId] });
              }
            }}
            aria-label="Refresh live workflows"
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] px-3 py-2 text-xs font-medium text-[var(--af-text-muted)] hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Refresh
          </button>
        </div>
      </div>

      {actionMessage ? (
        <div
          role="status"
          className={`rounded-lg border px-3 py-2 text-xs ${
            actionMessage.tone === "ok"
              ? "border-emerald-500/35 bg-emerald-500/10 text-[var(--af-text)]"
              : "border-rose-500/35 bg-rose-500/10 text-[var(--af-text)]"
          }`}
        >
          {actionMessage.text}
        </div>
      ) : null}

      {workflowsQuery.isError ? (
        <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-[var(--af-text)]">
          Live workflows API is currently offline at{" "}
          <span className="font-mono">{publicEnv.apiBaseUrl}</span>. Start Docker MySQL 8.4, run{" "}
          <span className="font-mono">make db-migrate</span>, and launch{" "}
          <span className="font-mono">make api-dev</span> to persist approval gates.
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="flex flex-col gap-2">
            <h3 className="text-xs font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
              Recent Persisted Runs ({runs.length})
            </h3>
            {runs.length === 0 ? (
              <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
                No persisted runs yet. Click <span className="font-medium">Start Live Run (MySQL)</span>{" "}
                to create a workflow run paused at an Approval Gate.
              </p>
            ) : (
              <ul className="flex flex-col gap-2">
                {runs.map((run) => {
                  const selected = run.id === effectiveRunId;
                  return (
                    <li key={run.id}>
                      <button
                        type="button"
                        onClick={() => setSelectedRunId(run.id)}
                        aria-pressed={selected}
                        className={`flex w-full flex-col gap-1.5 rounded-xl border p-3 text-left text-xs transition-colors focus-visible:outline-2 focus-visible:outline-[var(--af-blue)] ${
                          selected
                            ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10"
                            : "border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 hover:border-[var(--af-blue)]/40"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[11px] text-[var(--af-text)]">
                            {run.id.slice(0, 8)}
                          </span>
                          <Badge variant={runStatusVariant(run.status)}>{run.status}</Badge>
                        </div>
                        <span className="truncate font-mono text-[10px] text-[var(--af-text-muted)]">
                          key: {run.idempotency_key}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>

          <div className="flex flex-col gap-3 lg:col-span-2">
            {detail ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] px-4 py-3 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
                    <span className="font-mono text-[var(--af-text)]">{detail.run.workflow_slug}</span>
                    <Badge variant={runStatusVariant(detail.run.status)}>{detail.run.status}</Badge>
                  </div>
                  <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                    {String(detail.run.checkpoint_json.summary ?? "")}
                  </span>
                </div>

                {pendingApproval && detail.run.status === "paused" ? (
                  <div
                    role="region"
                    aria-label="Live Approval Gate decision"
                    className="flex flex-col gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 text-sm font-semibold text-[var(--af-text)]">
                        <CirclePause className="h-4 w-4 text-amber-500" aria-hidden="true" />
                        Pending Gate: {pendingApproval.action_type}
                      </div>
                      <Badge variant="amber">risk: {pendingApproval.risk_level}</Badge>
                    </div>

                    <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                      Decision Note (optional, redacted before DB save; excluded from audit details)
                      <input
                        type="text"
                        maxLength={500}
                        value={decisionNote}
                        onChange={(event) => setDecisionNote(event.target.value)}
                        placeholder="e.g. Verified scope and rollback plan"
                        className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] placeholder:text-[var(--af-text-muted)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                      />
                    </label>

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={decideMutation.isPending || cancelMutation.isPending}
                        onClick={() =>
                          decideMutation.mutate({
                            approvalId: pendingApproval.id,
                            decision: "approved",
                          })
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-55 focus-visible:outline-2 focus-visible:outline-emerald-500"
                      >
                        <CircleCheck className="h-3.5 w-3.5" aria-hidden="true" />
                        Approve (MySQL)
                      </button>
                      <button
                        type="button"
                        disabled={decideMutation.isPending || cancelMutation.isPending}
                        onClick={() =>
                          decideMutation.mutate({
                            approvalId: pendingApproval.id,
                            decision: "rejected",
                          })
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-rose-500 disabled:opacity-55 focus-visible:outline-2 focus-visible:outline-rose-500"
                      >
                        <CircleX className="h-3.5 w-3.5" aria-hidden="true" />
                        Reject (MySQL)
                      </button>
                      <button
                        type="button"
                        disabled={decideMutation.isPending || cancelMutation.isPending}
                        onClick={() => cancelMutation.mutate(detail.run.id)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text-muted)] hover:text-[var(--af-text)] disabled:opacity-55 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                      >
                        Cancel Run
                      </button>
                    </div>
                  </div>
                ) : null}

                <div className="flex flex-col gap-2">
                  <h3 className="text-xs font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
                    Persisted Audit Events ({detail.audit_events.length})
                  </h3>
                  <ul className="flex flex-col gap-1.5">
                    {detail.audit_events.map((event) => (
                      <li
                        key={event.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-[var(--af-blue-text)]">
                            {event.event_type}
                          </span>
                          <span className="text-[var(--af-text-muted)]">
                            {event.actor_type}:{event.actor_id}
                          </span>
                        </div>
                        <Badge
                          variant={
                            event.outcome === "approved"
                              ? "emerald"
                              : event.outcome === "rejected" || event.outcome === "cancelled"
                                ? "rose"
                                : event.outcome === "pending"
                                  ? "amber"
                                  : "neutral"
                          }
                        >
                          {event.outcome}
                        </Badge>
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            ) : (
              <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
                Select or start a persisted workflow run to inspect its Approval Gate and real{" "}
                <span className="font-mono">audit_logs</span> records.
              </p>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
