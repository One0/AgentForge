"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  GitFork,
  Play,
  Plus,
  RefreshCw,
  ShieldAlert,
  ShieldBan,
  Trash2,
  Workflow,
  XCircle,
} from "lucide-react";
import Link from "next/link";
import { type FormEvent, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  type ApprovalItem,
  type ApprovalStatus,
  DEFAULT_WORKFLOW_PAYLOAD,
  DEFAULT_WORKFLOW_SLUG,
  type RiskLevel,
  type WorkflowCreatePayload,
  type WorkflowItem,
  WorkflowApiError,
  cancelWorkflowRun,
  createWorkflow,
  decideApproval,
  deleteWorkflow,
  fetchApprovals,
  fetchWorkflowRunDetail,
  fetchWorkflowRuns,
  fetchWorkflows,
  startWorkflowRun,
} from "@/shared/lib/workflows-client";
import { Badge, type BadgeVariant } from "@/shared/ui/badge";

const SLUG_REGEX = /^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$/;
const NODE_ID_REGEX = /^[a-z0-9][a-z0-9_-]{0,47}$/;
const IDEMPOTENCY_REGEX = /^[A-Za-z0-9._:-]{1,128}$/;

const FALLBACK_ALLOWED_ACTIONS: ReadonlyArray<string> = [
  "docs:draft_review",
  "patch:draft_review",
  "proposal:review",
  "provider:probe_plan",
];

interface DraftStep {
  key: number;
  id: string;
  title: string;
  role: string;
  summary: string;
}

function makeInitialSteps(): DraftStep[] {
  return [
    {
      key: 1,
      id: "planner",
      title: "Planner",
      role: "Scope & Acceptance Criteria",
      summary: "Breaks down the request into scoped steps with rollback criteria.",
    },
    {
      key: 2,
      id: "reviewer",
      title: "Security & QA",
      role: "Policy & Verification",
      summary: "Validates least-privilege guardrails before pausing at the approval gate.",
    },
  ];
}

function formatUtcTimestamp(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) {
    return iso;
  }
  return parsed.toISOString().replace("T", " ").replace(/\.\d{3}Z$/, " UTC");
}

function runStatusVariant(status: string): BadgeVariant {
  switch (status) {
    case "succeeded":
      return "emerald";
    case "paused":
    case "pending":
    case "running":
      return "amber";
    case "failed":
    case "cancelled":
      return "rose";
    default:
      return "neutral";
  }
}

function approvalStatusVariant(status: ApprovalStatus): BadgeVariant {
  switch (status) {
    case "approved":
      return "emerald";
    case "pending":
      return "amber";
    case "rejected":
      return "rose";
    default:
      return "neutral";
  }
}

function riskBadgeVariant(risk: RiskLevel): BadgeVariant {
  switch (risk) {
    case "low":
      return "emerald";
    case "medium":
      return "cyan";
    case "high":
      return "amber";
    case "critical":
      return "rose";
  }
}

function formatError(error: unknown): string {
  if (error instanceof WorkflowApiError) {
    return `${error.code} (HTTP ${error.status}): ${error.message}`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Request failed.";
}

function errorHint(error: unknown): string | null {
  if (!(error instanceof WorkflowApiError)) {
    return null;
  }
  if (error.status === 401) {
    return "Your session is required or expired.";
  }
  if (error.status === 403) {
    return "Check your RBAC role: starting/cancelling runs requires operator+; template changes and approval decisions require admin.";
  }
  if (error.status === 409) {
    return "Conflict detected. Refresh the studio to see the latest persisted state.";
  }
  return null;
}

function findGateNode(workflow: WorkflowItem) {
  return workflow.graph.nodes.find((node) => node.node_type === "approval_gate") ?? null;
}

export function WorkflowStudio() {
  const queryClient = useQueryClient();

  const [selectedSlug, setSelectedSlug] = useState("");
  const [selectedRunId, setSelectedRunId] = useState("");
  const [confirmDeleteSlug, setConfirmDeleteSlug] = useState<string | null>(null);
  const [builderOpen, setBuilderOpen] = useState(false);

  const [draftSlug, setDraftSlug] = useState("");
  const [draftName, setDraftName] = useState("");
  const [draftActionType, setDraftActionType] = useState("patch:draft_review");
  const [draftRiskLevel, setDraftRiskLevel] = useState<RiskLevel>("low");
  const [draftSteps, setDraftSteps] = useState<DraftStep[]>(() => makeInitialSteps());
  const [nextStepKey, setNextStepKey] = useState(3);
  const [builderError, setBuilderError] = useState<string | null>(null);

  const [idempotencyInput, setIdempotencyInput] = useState("");
  const [runError, setRunError] = useState<string | null>(null);

  const [approvalStatusFilter, setApprovalStatusFilter] = useState<ApprovalStatus | "">("");
  const [approvalLimit, setApprovalLimit] = useState(25);
  const [decisionNote, setDecisionNote] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  const workflowsQuery = useQuery({
    queryKey: ["workflows", "list"],
    queryFn: ({ signal }) => fetchWorkflows(publicEnv.apiBaseUrl, signal),
    retry: false,
  });

  const workflows = workflowsQuery.data?.workflows ?? [];
  const allowedActions =
    workflowsQuery.data && workflowsQuery.data.allowed_action_types.length > 0
      ? workflowsQuery.data.allowed_action_types
      : FALLBACK_ALLOWED_ACTIONS;
  const blockedActions = workflowsQuery.data?.blocked_action_types ?? [];

  const activeSlug =
    selectedSlug && workflows.some((item) => item.slug === selectedSlug)
      ? selectedSlug
      : (workflows[0]?.slug ?? "");
  const activeWorkflow = workflows.find((item) => item.slug === activeSlug) ?? null;

  const effectiveActionType = allowedActions.includes(draftActionType)
    ? draftActionType
    : (allowedActions[0] ?? "patch:draft_review");

  const runsQuery = useQuery({
    queryKey: ["workflows", "runs", activeSlug],
    queryFn: ({ signal }) => fetchWorkflowRuns(publicEnv.apiBaseUrl, activeSlug, 15, signal),
    enabled: Boolean(activeSlug),
    retry: false,
  });

  const runs = runsQuery.data?.runs ?? [];
  const activeRunId =
    selectedRunId && runs.some((item) => item.id === selectedRunId)
      ? selectedRunId
      : (runs[0]?.id ?? "");

  const runDetailQuery = useQuery({
    queryKey: ["workflows", "run-detail", activeRunId],
    queryFn: ({ signal }) => fetchWorkflowRunDetail(publicEnv.apiBaseUrl, activeRunId, signal),
    enabled: Boolean(activeRunId),
    retry: false,
  });

  const approvalsQuery = useQuery({
    queryKey: ["workflows", "approvals", { status: approvalStatusFilter, limit: approvalLimit }],
    queryFn: ({ signal }) =>
      fetchApprovals(
        publicEnv.apiBaseUrl,
        {
          ...(approvalStatusFilter ? { status: approvalStatusFilter } : {}),
          limit: approvalLimit,
        },
        signal,
      ),
    retry: false,
  });

  const approvals: ReadonlyArray<ApprovalItem> = approvalsQuery.data?.approvals ?? [];
  const pendingCount = approvals.filter((item) => item.status === "pending").length;

  const invalidateStudio = () => {
    void queryClient.invalidateQueries({ queryKey: ["workflows"] });
  };

  const createMutation = useMutation({
    mutationFn: (payload: WorkflowCreatePayload) => createWorkflow(publicEnv.apiBaseUrl, payload),
    onSuccess: (created) => {
      setSelectedSlug(created.slug);
      setSelectedRunId("");
      setBuilderOpen(false);
      setDraftSlug("");
      setDraftName("");
      setDraftSteps(makeInitialSteps());
      setNextStepKey(3);
      setBuilderError(null);
      setFeedback(`Created workflow template '${created.slug}'.`);
      invalidateStudio();
    },
    onError: () => {
      setFeedback(null);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (slug: string) => deleteWorkflow(publicEnv.apiBaseUrl, slug),
    onSuccess: (deleted) => {
      setConfirmDeleteSlug(null);
      if (selectedSlug === deleted.slug) {
        setSelectedSlug("");
        setSelectedRunId("");
      }
      setFeedback(`Deleted workflow template '${deleted.slug}'.`);
      invalidateStudio();
    },
    onError: () => {
      setConfirmDeleteSlug(null);
      setFeedback(null);
    },
  });

  const startRunMutation = useMutation({
    mutationFn: (params: { slug: string; idempotencyKey?: string }) =>
      startWorkflowRun(publicEnv.apiBaseUrl, params.slug, params.idempotencyKey),
    onSuccess: (detail) => {
      setSelectedRunId(detail.run.id);
      setIdempotencyInput("");
      setRunError(null);
      setFeedback(
        detail.run.idempotent_replay
          ? `Replayed existing run '${detail.run.id.slice(0, 8)}'.`
          : `Started run '${detail.run.id.slice(0, 8)}' (status=${detail.run.status}).`,
      );
      invalidateStudio();
    },
    onError: () => {
      setFeedback(null);
    },
  });

  const cancelRunMutation = useMutation({
    mutationFn: (runId: string) => cancelWorkflowRun(publicEnv.apiBaseUrl, runId),
    onSuccess: (detail) => {
      setFeedback(`Cancelled run '${detail.run.id.slice(0, 8)}'.`);
      invalidateStudio();
    },
    onError: () => {
      setFeedback(null);
    },
  });

  const decideMutation = useMutation({
    mutationFn: (params: { approvalId: string; decision: "approved" | "rejected" }) =>
      decideApproval(
        publicEnv.apiBaseUrl,
        params.approvalId,
        params.decision,
        decisionNote.trim() || undefined,
      ),
    onSuccess: (result) => {
      setDecisionNote("");
      setFeedback(
        `Decision '${result.approval.status}' persisted (audit=${
          result.audit_persisted ? "db" : "log"
        }).`,
      );
      invalidateStudio();
    },
    onError: () => {
      setFeedback(null);
    },
  });

  const handleAddStep = () => {
    if (draftSteps.length >= 19) {
      return;
    }
    const key = nextStepKey;
    setNextStepKey((prev) => prev + 1);
    setDraftSteps((prev) => [
      ...prev,
      {
        key,
        id: `step_${key}`,
        title: `Step ${key}`,
        role: "Analysis & Verification",
        summary: "Executes a bounded policy-checked workflow step.",
      },
    ]);
  };

  const handleRemoveStep = (key: number) => {
    if (draftSteps.length <= 1) {
      return;
    }
    setDraftSteps((prev) => prev.filter((item) => item.key !== key));
  };

  const handleUpdateStep = (
    key: number,
    field: "id" | "title" | "role" | "summary",
    value: string,
  ) => {
    setDraftSteps((prev) =>
      prev.map((item) => (item.key === key ? { ...item, [field]: value } : item)),
    );
    setBuilderError(null);
  };

  const handleCreateSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleanedSlug = draftSlug.trim().toLowerCase();
    const cleanedName = draftName.trim();

    if (!SLUG_REGEX.test(cleanedSlug)) {
      setBuilderError(
        "Slug must be 1-64 chars: lowercase letters, digits, and single internal hyphens.",
      );
      return;
    }
    if (!cleanedName) {
      setBuilderError("Template name is required.");
      return;
    }
    if (draftSteps.length < 1) {
      setBuilderError("At least one agent_step node is required before the approval gate.");
      return;
    }

    const seenIds = new Set<string>();
    for (const step of draftSteps) {
      const nodeId = step.id.trim().toLowerCase();
      if (!NODE_ID_REGEX.test(nodeId)) {
        setBuilderError(`Node ID '${step.id}' does not match ^[a-z0-9][a-z0-9_-]{0,47}$.`);
        return;
      }
      if (nodeId === "approval_gate") {
        setBuilderError("Node ID 'approval_gate' is reserved for the terminal approval gate.");
        return;
      }
      if (seenIds.has(nodeId)) {
        setBuilderError(`Duplicate node ID '${nodeId}' detected.`);
        return;
      }
      if (!step.title.trim() || !step.role.trim() || !step.summary.trim()) {
        setBuilderError(`Step '${nodeId}' requires title, role, and summary.`);
        return;
      }
      seenIds.add(nodeId);
    }

    const edges: Array<{ source: string; target: string }> = [];
    for (let i = 0; i < draftSteps.length; i += 1) {
      const current = draftSteps[i];
      if (!current) {
        continue;
      }
      const next = draftSteps[i + 1];
      edges.push({
        source: current.id.trim().toLowerCase(),
        target: next ? next.id.trim().toLowerCase() : "approval_gate",
      });
    }

    const payload: WorkflowCreatePayload = {
      slug: cleanedSlug,
      name: cleanedName,
      graph: {
        nodes: [
          ...draftSteps.map((step) => ({
            id: step.id.trim().toLowerCase(),
            title: step.title.trim(),
            role: step.role.trim(),
            summary: step.summary.trim(),
            node_type: "agent_step" as const,
            simulated_model: "demo/deterministic-v1",
          })),
          {
            id: "approval_gate",
            title: "Approval Gate",
            role: "Human-in-the-Loop Decision",
            summary: "Persists owner approval or rejection atomically in MySQL 8.4.",
            node_type: "approval_gate" as const,
            action_type: effectiveActionType,
            risk_level: draftRiskLevel,
            simulated_model: "human/owner-gate",
          },
        ],
        edges,
      },
    };

    setBuilderError(null);
    createMutation.mutate(payload);
  };

  const handleStartRun = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!activeSlug) {
      return;
    }
    const key = idempotencyInput.trim();
    if (key && !IDEMPOTENCY_REGEX.test(key)) {
      setRunError("Idempotency key allows letters, digits, '.', '_', ':', and '-' (max 128).");
      return;
    }
    setRunError(null);
    startRunMutation.mutate({
      slug: activeSlug,
      ...(key ? { idempotencyKey: key } : {}),
    });
  };

  const activeError =
    createMutation.error ??
    deleteMutation.error ??
    startRunMutation.error ??
    cancelRunMutation.error ??
    decideMutation.error ??
    workflowsQuery.error ??
    approvalsQuery.error;
  const activeHint = activeError ? errorHint(activeError) : null;
  const hasDefaultTemplate = workflows.some((item) => item.slug === DEFAULT_WORKFLOW_SLUG);
  const activeDetail = runDetailQuery.data;

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-5">
      <section className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="emerald">LIVE (MySQL 8.4)</Badge>
              <Badge variant="cyan">DAG + APPROVAL GATE</Badge>
              <Badge variant="blue">Mission 020</Badge>
            </div>
            <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight sm:text-3xl">
              <Workflow className="h-6 w-6 text-[var(--af-cyan-text)]" aria-hidden="true" />
              Workflow Studio
            </h1>
            <p className="max-w-2xl text-sm leading-6 text-[var(--af-text-muted)]">
              Create, inspect, and delete acyclic workflow DAG templates, launch idempotent runs,
              and review or decide the full MySQL-backed approval history.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setBuilderOpen((open) => !open)}
              aria-expanded={builderOpen}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--af-blue)] px-3 py-2 text-xs font-medium text-white hover:opacity-90 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              {builderOpen ? "Close Builder" : "New Template"}
            </button>
            <button
              type="button"
              onClick={invalidateStudio}
              disabled={workflowsQuery.isFetching || approvalsQuery.isFetching}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-2 text-xs font-medium text-[var(--af-text)] hover:border-[var(--af-blue)]/50 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${
                  workflowsQuery.isFetching || approvalsQuery.isFetching ? "animate-spin" : ""
                }`}
                aria-hidden="true"
              />
              Refresh Studio
            </button>
          </div>
        </div>

        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Saved Templates
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {workflowsQuery.data ? workflows.length : "—"}
            </dd>
          </div>
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Allowed Actions
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {allowedActions.length}
            </dd>
          </div>
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Runs (Selected)
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {activeSlug && runsQuery.data ? runs.length : "—"}
            </dd>
          </div>
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Pending Approvals
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {approvalsQuery.data ? pendingCount : "—"}
            </dd>
          </div>
        </dl>

        {blockedActions.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--af-text-muted)]">
            <span className="inline-flex items-center gap-1 font-medium">
              <ShieldBan className="h-3.5 w-3.5 text-rose-500" aria-hidden="true" />
              Policy-blocked actions:
            </span>
            {blockedActions.map((action) => (
              <Badge key={action} variant="rose">
                <span className="font-mono">{action}</span>
              </Badge>
            ))}
          </div>
        ) : null}
      </section>

      {feedback ? (
        <div
          role="status"
          className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-3 text-xs text-[var(--af-text)]"
        >
          {feedback}
        </div>
      ) : null}

      {activeError ? (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-[var(--af-text)]"
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
          <div className="flex flex-col gap-1">
            <span>{formatError(activeError)}</span>
            {activeHint ? (
              <span className="text-[var(--af-text-muted)]">
                {activeHint}{" "}
                {activeError instanceof WorkflowApiError && activeError.status === 401 ? (
                  <Link href="/login" className="underline hover:text-[var(--af-text)]">
                    Sign in
                  </Link>
                ) : null}
              </span>
            ) : null}
          </div>
        </div>
      ) : null}

      {builderOpen ? (
        <section
          aria-label="Create workflow template"
          className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-sm font-semibold tracking-tight">
              <GitFork className="h-4 w-4 text-[var(--af-blue-text)]" aria-hidden="true" />
              New Sequential DAG Template
            </h2>
            <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
              {draftSteps.map((s) => s.id || "?").join(" -> ")} -&gt; approval_gate
            </span>
          </div>

          <form onSubmit={handleCreateSubmit} className="flex flex-col gap-4">
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Slug
                <input
                  type="text"
                  required
                  maxLength={64}
                  value={draftSlug}
                  onChange={(event) => {
                    setDraftSlug(event.target.value);
                    setBuilderError(null);
                  }}
                  placeholder="release-review-dag"
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 font-mono text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Template Name
                <input
                  type="text"
                  required
                  maxLength={120}
                  value={draftName}
                  onChange={(event) => {
                    setDraftName(event.target.value);
                    setBuilderError(null);
                  }}
                  placeholder="Release Review Pipeline"
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Gate Action Type
                <select
                  aria-label="Gate action type"
                  value={effectiveActionType}
                  onChange={(event) => setDraftActionType(event.target.value)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 font-mono text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  {allowedActions.map((action) => (
                    <option key={action} value={action}>
                      {action}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                Gate Risk Level
                <select
                  aria-label="Gate risk level"
                  value={draftRiskLevel}
                  onChange={(event) => setDraftRiskLevel(event.target.value as RiskLevel)}
                  className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  <option value="low">low</option>
                  <option value="medium">medium</option>
                  <option value="high">high</option>
                  <option value="critical">critical</option>
                </select>
              </label>
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-[var(--af-text-muted)]">
                  Agent Steps ({draftSteps.length}/19 before terminal approval_gate)
                </span>
                <button
                  type="button"
                  onClick={handleAddStep}
                  disabled={draftSteps.length >= 19}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] px-2.5 py-1 text-xs text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] disabled:opacity-45 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  <Plus className="h-3 w-3" aria-hidden="true" />
                  Add Step
                </button>
              </div>

              <div className="flex flex-col gap-2">
                {draftSteps.map((step, index) => (
                  <div
                    key={step.key}
                    className="grid gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/40 p-3 md:grid-cols-12"
                  >
                    <input
                      type="text"
                      aria-label={`Step ${index + 1} ID`}
                      value={step.id}
                      onChange={(event) => handleUpdateStep(step.key, "id", event.target.value)}
                      placeholder="step_id"
                      className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-2.5 py-1.5 font-mono text-xs text-[var(--af-text)] md:col-span-2"
                    />
                    <input
                      type="text"
                      aria-label={`Step ${index + 1} title`}
                      value={step.title}
                      onChange={(event) => handleUpdateStep(step.key, "title", event.target.value)}
                      placeholder="Title"
                      className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-2.5 py-1.5 text-xs text-[var(--af-text)] md:col-span-2"
                    />
                    <input
                      type="text"
                      aria-label={`Step ${index + 1} role`}
                      value={step.role}
                      onChange={(event) => handleUpdateStep(step.key, "role", event.target.value)}
                      placeholder="Role"
                      className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-2.5 py-1.5 text-xs text-[var(--af-text)] md:col-span-3"
                    />
                    <input
                      type="text"
                      aria-label={`Step ${index + 1} summary`}
                      value={step.summary}
                      onChange={(event) =>
                        handleUpdateStep(step.key, "summary", event.target.value)
                      }
                      placeholder="Summary"
                      className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-2.5 py-1.5 text-xs text-[var(--af-text)] md:col-span-4"
                    />
                    <div className="flex items-center justify-end md:col-span-1">
                      <button
                        type="button"
                        onClick={() => handleRemoveStep(step.key)}
                        disabled={draftSteps.length <= 1}
                        aria-label={`Remove step ${index + 1}`}
                        className="rounded-md border border-[var(--af-border)] p-1.5 text-[var(--af-text-muted)] hover:border-rose-500/50 hover:text-rose-500 disabled:opacity-35"
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {builderError ? (
              <div
                role="alert"
                className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs"
              >
                {builderError}
              </div>
            ) : null}

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="submit"
                disabled={createMutation.isPending}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--af-blue)] px-4 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
              >
                {createMutation.isPending ? "Creating..." : "Create Template"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setBuilderOpen(false);
                  setBuilderError(null);
                }}
                className="rounded-lg border border-[var(--af-border)] px-3.5 py-2 text-xs text-[var(--af-text)] hover:bg-[var(--af-surface-muted)]"
              >
                Cancel
              </button>
            </div>
          </form>
        </section>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-5">
        <section
          aria-label="Workflow templates library"
          className="flex flex-col gap-3 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 lg:col-span-2"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold tracking-tight">DAG Templates</h2>
            {!hasDefaultTemplate ? (
              <button
                type="button"
                onClick={() => createMutation.mutate(DEFAULT_WORKFLOW_PAYLOAD)}
                disabled={createMutation.isPending}
                className="rounded-md border border-[var(--af-border)] px-2.5 py-1 text-[11px] font-medium text-[var(--af-text)] hover:border-[var(--af-blue)]/50 disabled:opacity-50"
              >
                Seed Default
              </button>
            ) : null}
          </div>

          {workflows.length === 0 && !workflowsQuery.isLoading ? (
            <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
              No workflow templates stored yet. Create a custom DAG or seed the default review
              pipeline.
            </p>
          ) : (
            <ul className="flex flex-col gap-2">
              {workflows.map((wf) => {
                const isSelected = wf.slug === activeSlug;
                const gate = findGateNode(wf);
                const confirming = confirmDeleteSlug === wf.slug;
                return (
                  <li
                    key={wf.id}
                    className={`flex flex-col gap-2.5 rounded-xl border p-3.5 text-xs transition-colors ${
                      isSelected
                        ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10"
                        : "border-[var(--af-border)] bg-[var(--af-surface-muted)]/45"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold text-[var(--af-text)]">{wf.name}</p>
                        <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                          {wf.slug} · v{wf.version}
                        </p>
                      </div>
                      {gate?.risk_level ? (
                        <Badge variant={riskBadgeVariant(gate.risk_level)}>{gate.risk_level}</Badge>
                      ) : null}
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--af-text-muted)]">
                      <span>{wf.graph.nodes.length} nodes</span>
                      <span>·</span>
                      <span>{wf.graph.edges.length} edges</span>
                      {gate?.action_type ? (
                        <Badge variant="neutral">
                          <span className="font-mono">{gate.action_type}</span>
                        </Badge>
                      ) : null}
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedSlug(wf.slug);
                          setSelectedRunId("");
                          setConfirmDeleteSlug(null);
                        }}
                        aria-pressed={isSelected}
                        className="rounded-md bg-[var(--af-blue)] px-2.5 py-1 text-[11px] font-medium text-white hover:opacity-90"
                      >
                        {isSelected ? "Selected" : "Select"}
                      </button>

                      {confirming ? (
                        <>
                          <button
                            type="button"
                            onClick={() => deleteMutation.mutate(wf.slug)}
                            disabled={deleteMutation.isPending}
                            className="rounded-md bg-rose-600 px-2.5 py-1 text-[11px] font-medium text-white hover:opacity-90 disabled:opacity-50"
                          >
                            Confirm Delete
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteSlug(null)}
                            className="rounded-md border border-[var(--af-border)] px-2.5 py-1 text-[11px] text-[var(--af-text)]"
                          >
                            Cancel
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteSlug(wf.slug)}
                          aria-label={`Delete ${wf.slug}`}
                          className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] px-2.5 py-1 text-[11px] text-[var(--af-text-muted)] hover:border-rose-500/50 hover:text-rose-500"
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
          aria-label="Selected workflow details and runs"
          className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 lg:col-span-3"
        >
          {activeWorkflow ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold tracking-tight">{activeWorkflow.name}</h2>
                  <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                    {activeWorkflow.slug} · created {formatUtcTimestamp(activeWorkflow.created_at)}
                  </p>
                </div>
                <Link
                  href="/audit"
                  className="text-xs text-[var(--af-blue-text)] hover:underline"
                >
                  Open Audit Logs
                </Link>
              </div>

              <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-3 text-xs">
                {activeWorkflow.graph.nodes.map((node, index) => (
                  <div key={node.id} className="flex items-center gap-2">
                    <div className="flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-2.5 py-1.5">
                      <span className="font-medium text-[var(--af-text)]">{node.title}</span>
                      <Badge variant={node.node_type === "approval_gate" ? "amber" : "cyan"}>
                        {node.node_type === "approval_gate" ? "gate" : "step"}
                      </Badge>
                    </div>
                    {index < activeWorkflow.graph.nodes.length - 1 ? (
                      <span className="font-mono text-[var(--af-text-muted)]" aria-hidden="true">
                        -&gt;
                      </span>
                    ) : null}
                  </div>
                ))}
              </div>

              <form onSubmit={handleStartRun} className="flex flex-wrap items-end gap-2">
                <label className="flex min-w-52 flex-1 flex-col gap-1 text-xs text-[var(--af-text-muted)]">
                  Idempotency Key (optional)
                  <input
                    type="text"
                    maxLength={128}
                    value={idempotencyInput}
                    onChange={(event) => {
                      setIdempotencyInput(event.target.value);
                      setRunError(null);
                    }}
                    placeholder="e.g. wf-run-2026-12-26"
                    className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 font-mono text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                  />
                </label>
                <button
                  type="submit"
                  disabled={startRunMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--af-blue)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" aria-hidden="true" />
                  {startRunMutation.isPending ? "Starting..." : "Start Run"}
                </button>
              </form>

              {runError ? (
                <div
                  role="alert"
                  className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs"
                >
                  {runError}
                </div>
              ) : null}

              <div className="flex flex-col gap-2">
                <h3 className="text-xs font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
                  Recent Runs
                </h3>
                {runs.length === 0 && !runsQuery.isLoading ? (
                  <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
                    No runs executed for this template yet.
                  </p>
                ) : (
                  <ul className="flex flex-col gap-2">
                    {runs.map((run) => {
                      const isRunSelected = run.id === activeRunId;
                      const cancellable =
                        run.status === "pending" ||
                        run.status === "running" ||
                        run.status === "paused";
                      return (
                        <li
                          key={run.id}
                          className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border p-3 text-xs ${
                            isRunSelected
                              ? "border-[var(--af-blue)] bg-[var(--af-blue)]/8"
                              : "border-[var(--af-border)] bg-[var(--af-surface-muted)]/40"
                          }`}
                        >
                          <div className="flex flex-col gap-0.5">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-mono font-semibold text-[var(--af-text)]">
                                {run.id.slice(0, 8)}
                              </span>
                              <Badge variant={runStatusVariant(run.status)}>{run.status}</Badge>
                            </div>
                            <span className="font-mono text-[10px] text-[var(--af-text-muted)]">
                              key={run.idempotency_key} · {formatUtcTimestamp(run.started_at)}
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => setSelectedRunId(run.id)}
                              aria-pressed={isRunSelected}
                              className="rounded-md border border-[var(--af-border)] px-2.5 py-1 text-[11px] text-[var(--af-text)] hover:border-[var(--af-blue)]/50"
                            >
                              {isRunSelected ? "Inspecting" : "Inspect"}
                            </button>
                            {cancellable ? (
                              <button
                                type="button"
                                onClick={() => cancelRunMutation.mutate(run.id)}
                                disabled={cancelRunMutation.isPending}
                                aria-label={`Cancel run ${run.id.slice(0, 8)}`}
                                className="rounded-md border border-rose-500/40 px-2.5 py-1 text-[11px] text-rose-500 hover:bg-rose-500/10 disabled:opacity-50"
                              >
                                Cancel Run
                              </button>
                            ) : null}
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>

              {activeDetail ? (
                <div className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-[var(--af-text)]">
                      Run Checkpoint &amp; Audit Trace ({activeDetail.run.id.slice(0, 8)})
                    </span>
                    <span className="font-mono text-[10px] text-[var(--af-text-muted)]">
                      {activeDetail.audit_events.length} audit event(s)
                    </span>
                  </div>
                  <pre className="max-h-40 overflow-auto rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] p-2.5 font-mono text-[11px] leading-5 text-[var(--af-text)]">
                    {JSON.stringify(activeDetail.run.checkpoint_json, null, 2)}
                  </pre>
                  {activeDetail.audit_events.length > 0 ? (
                    <ul className="flex flex-col gap-1">
                      {activeDetail.audit_events.map((evt) => (
                        <li
                          key={evt.id}
                          className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--af-text-muted)]"
                        >
                          <span className="font-mono text-[var(--af-text)]">{evt.event_type}</span>
                          <span className="font-mono">
                            {evt.outcome} · {formatUtcTimestamp(evt.created_at)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </div>
              ) : null}
            </>
          ) : (
            <p className="rounded-xl border border-dashed border-[var(--af-border)] p-5 text-xs text-[var(--af-text-muted)]">
              Select a workflow template to inspect its DAG nodes, run history, and checkpoints.
            </p>
          )}
        </section>
      </div>

      <section
        aria-label="Approvals history"
        className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
      >
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold tracking-tight">Approvals History</h2>
            <p className="text-xs text-[var(--af-text-muted)]">
              Atomic human-in-the-loop gate records persisted in MySQL 8.4 (admin role required to
              decide).
            </p>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex flex-col gap-1 text-[11px] text-[var(--af-text-muted)]">
              Status
              <select
                aria-label="Filter approvals by status"
                value={approvalStatusFilter}
                onChange={(event) =>
                  setApprovalStatusFilter(event.target.value as ApprovalStatus | "")
                }
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-2.5 py-1.5 text-xs text-[var(--af-text)]"
              >
                <option value="">All statuses</option>
                <option value="pending">pending</option>
                <option value="approved">approved</option>
                <option value="rejected">rejected</option>
                <option value="expired">expired</option>
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[11px] text-[var(--af-text-muted)]">
              Limit
              <select
                aria-label="Approvals page limit"
                value={String(approvalLimit)}
                onChange={(event) => setApprovalLimit(Number(event.target.value))}
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-2.5 py-1.5 text-xs text-[var(--af-text)]"
              >
                <option value="25">25</option>
                <option value="50">50</option>
                <option value="100">100</option>
              </select>
            </label>
          </div>
        </div>

        <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
          Decision Note (optional, applied when clicking Approve or Reject)
          <input
            type="text"
            maxLength={500}
            value={decisionNote}
            onChange={(event) => setDecisionNote(event.target.value)}
            placeholder="e.g. Verified scope and rollback plan"
            className="max-w-xl rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          />
        </label>

        {approvals.length === 0 && !approvalsQuery.isLoading ? (
          <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
            No approval records matched the selected filter.
          </p>
        ) : (
          <ul className="flex flex-col gap-2">
            {approvals.map((approval) => (
              <li
                key={approval.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/45 p-3.5 text-xs"
              >
                <div className="flex flex-col gap-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono font-semibold text-[var(--af-text)]">
                      {approval.action_type}
                    </span>
                    <Badge variant={riskBadgeVariant(approval.risk_level)}>
                      {approval.risk_level}
                    </Badge>
                    <Badge variant={approvalStatusVariant(approval.status)}>
                      {approval.status}
                    </Badge>
                  </div>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[11px] text-[var(--af-text-muted)]">
                    <span className="font-mono">run:{approval.workflow_run_id.slice(0, 8)}</span>
                    <span className="font-mono">{formatUtcTimestamp(approval.created_at)}</span>
                    {approval.decided_by ? (
                      <span>by {approval.decided_by}</span>
                    ) : null}
                    {approval.decision_note ? (
                      <span className="text-[var(--af-text)]">&ldquo;{approval.decision_note}&rdquo;</span>
                    ) : null}
                  </div>
                </div>

                {approval.status === "pending" ? (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        decideMutation.mutate({
                          approvalId: approval.id,
                          decision: "approved",
                        })
                      }
                      disabled={decideMutation.isPending}
                      aria-label={`Approve ${approval.action_type} (${approval.id.slice(0, 8)})`}
                      className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Approve
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        decideMutation.mutate({
                          approvalId: approval.id,
                          decision: "rejected",
                        })
                      }
                      disabled={decideMutation.isPending}
                      aria-label={`Reject ${approval.action_type} (${approval.id.slice(0, 8)})`}
                      className="inline-flex items-center gap-1 rounded-md bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50"
                    >
                      <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                      Reject
                    </button>
                  </div>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
