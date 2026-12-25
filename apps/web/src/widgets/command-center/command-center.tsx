"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CircleCheck,
  CirclePause,
  CircleX,
  Clock,
  Play,
  RefreshCw,
  RotateCcw,
  Server,
  ShieldAlert,
  Terminal,
} from "lucide-react";
import { useState, useSyncExternalStore } from "react";

import {
  DEMO_PIPELINE_NODES,
  type NodeStatus,
  ROADMAP_SNAPSHOT,
} from "@/features/demo-pipeline/demo-data";
import { useDemoPipeline } from "@/features/demo-pipeline/use-demo-pipeline";
import { publicEnv } from "@/shared/config/env";
import { fetchApiHealth } from "@/shared/lib/api-health";
import {
  getReducedMotionSnapshot,
  getServerReducedMotionSnapshot,
  subscribePreferences,
} from "@/shared/lib/preferences-store";
import { fetchApiReadiness, fetchSystemStatus } from "@/shared/lib/system-client";
import { Badge, type BadgeVariant } from "@/shared/ui/badge";
import { LiveWorkflowsPanel } from "./live-workflows-panel";

interface CommandCenterProps {
  stepDelayMs?: number;
}

type InspectorTab = "output" | "guardrails" | "audit";

function statusMeta(status: NodeStatus): {
  label: string;
  variant: BadgeVariant;
  Icon: typeof Clock;
} {
  switch (status) {
    case "completed":
      return { label: "Completed", variant: "emerald", Icon: CircleCheck };
    case "running":
      return { label: "Running", variant: "cyan", Icon: RefreshCw };
    case "awaiting_approval":
      return { label: "Awaiting Approval", variant: "amber", Icon: CirclePause };
    case "rejected":
      return { label: "Rejected", variant: "rose", Icon: CircleX };
    default:
      return { label: "Pending", variant: "neutral", Icon: Clock };
  }
}

export function CommandCenter({ stepDelayMs }: CommandCenterProps) {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<InspectorTab>("output");

  const reducedMotion = useSyncExternalStore(
    subscribePreferences,
    getReducedMotionSnapshot,
    getServerReducedMotionSnapshot,
  );

  const pipeline = useDemoPipeline({
    stepDelayMs: stepDelayMs ?? (reducedMotion ? 80 : 380),
  });

  const healthQuery = useQuery({
    queryKey: ["system", "health"],
    queryFn: ({ signal }) => fetchApiHealth(publicEnv.apiBaseUrl, signal),
  });

  const readinessQuery = useQuery({
    queryKey: ["system", "readiness"],
    queryFn: ({ signal }) => fetchApiReadiness(publicEnv.apiBaseUrl, signal),
  });

  const statusQuery = useQuery({
    queryKey: ["system", "status"],
    queryFn: ({ signal }) => fetchSystemStatus(publicEnv.apiBaseUrl, signal),
  });

  const selectedNode =
    DEMO_PIPELINE_NODES.find((node) => node.id === pipeline.selectedNodeId) ??
    DEMO_PIPELINE_NODES[0];

  const isRefreshing =
    healthQuery.isFetching || readinessQuery.isFetching || statusQuery.isFetching;

  const handleRefreshDiagnostics = () => {
    void queryClient.invalidateQueries({ queryKey: ["system"] });
  };

  const healthState = healthQuery.data;
  const readinessState = readinessQuery.data;
  const systemState = statusQuery.data;

  const runBadge = (() => {
    switch (pipeline.runState) {
      case "running":
        return <Badge variant="cyan">Running simulation</Badge>;
      case "awaiting_approval":
        return <Badge variant="amber">Paused at Approval Gate</Badge>;
      case "approved":
        return <Badge variant="emerald">Approved (Demo)</Badge>;
      case "rejected":
        return <Badge variant="rose">Rejected (Demo)</Badge>;
      default:
        return <Badge variant="neutral">Idle</Badge>;
    }
  })();

  if (!selectedNode) {
    return null;
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-sm">
        <div className="flex flex-wrap items-center gap-2.5">
          <Badge variant="amber">DEMO MODE</Badge>
          <span className="font-medium text-[var(--af-text)]">
            Simulated 5-node workflow — no API key, disk write, or external call required.
          </span>
        </div>
        {runBadge}
      </div>

      <section className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="blue">Mission 008</Badge>
              <Badge variant="cyan">DESIGN V2</Badge>
            </div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
              Command Center
            </h1>
            <p className="max-w-2xl text-sm leading-6 text-[var(--af-text-muted)]">
              Preview how AgentForge orchestrates local-first engineering tasks behind explicit
              guardrails and a Human Approval Gate while monitoring live backend health.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={pipeline.startRun}
              disabled={pipeline.runState === "running"}
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--af-blue)] px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
            >
              <Play className="h-4 w-4" aria-hidden="true" />
              Run Demo Workflow
            </button>
            <button
              type="button"
              onClick={pipeline.jumpToApprovalGate}
              disabled={pipeline.runState === "awaiting_approval"}
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-2 text-xs font-medium text-[var(--af-text)] transition-colors hover:border-[var(--af-blue)]/50 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
            >
              <CirclePause className="h-3.5 w-3.5" aria-hidden="true" />
              Jump to Gate
            </button>
            <button
              type="button"
              onClick={pipeline.reset}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] px-3 py-2 text-xs font-medium text-[var(--af-text-muted)] transition-colors hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Reset
            </button>
          </div>
        </div>

        <ol
          aria-label="Demo orchestration pipeline"
          className="grid gap-3 md:grid-cols-5"
        >
          {DEMO_PIPELINE_NODES.map((node) => {
            const nodeStatus = pipeline.nodeStatuses[node.id];
            const meta = statusMeta(nodeStatus);
            const StatusIcon = meta.Icon;
            const isSelected = node.id === selectedNode.id;

            return (
              <li key={node.id}>
                <button
                  type="button"
                  onClick={() => pipeline.setSelectedNodeId(node.id)}
                  aria-pressed={isSelected}
                  className={`flex h-full w-full flex-col gap-2.5 rounded-xl border p-3.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)] ${
                    isSelected
                      ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10"
                      : "border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 hover:border-[var(--af-blue)]/50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                      0{node.order}
                    </span>
                    <StatusIcon
                      className={`h-4 w-4 shrink-0 ${
                        nodeStatus === "running" && !reducedMotion ? "animate-spin" : ""
                      } ${
                        nodeStatus === "completed"
                          ? "text-emerald-500"
                          : nodeStatus === "awaiting_approval"
                            ? "text-amber-500"
                            : nodeStatus === "rejected"
                              ? "text-rose-500"
                              : nodeStatus === "running"
                                ? "text-[var(--af-cyan-text)]"
                                : "text-[var(--af-text-muted)]"
                      }`}
                      aria-hidden="true"
                    />
                  </div>
                  <div>
                    <p className="text-sm font-semibold tracking-tight">{node.title}</p>
                    <p className="mt-0.5 text-xs text-[var(--af-text-muted)]">{node.role}</p>
                  </div>
                  <div className="mt-auto pt-1">
                    <Badge variant={meta.variant}>{meta.label}</Badge>
                  </div>
                </button>
              </li>
            );
          })}
        </ol>
      </section>

      <div className="grid gap-5 lg:grid-cols-3">
        <section
          aria-label="Context and Approval Gate Inspector"
          className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 lg:col-span-2"
        >
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <Terminal className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
                <h2 className="text-sm font-semibold tracking-tight">
                  Inspector: {selectedNode.title}
                </h2>
                <Badge variant="neutral">{selectedNode.simulatedModel}</Badge>
              </div>
              <p className="mt-1 text-xs leading-5 text-[var(--af-text-muted)]">
                {selectedNode.summary}
              </p>
            </div>
            <div className="flex gap-3 font-mono text-[11px] text-[var(--af-text-muted)]">
              <span>~{selectedNode.estimatedTokens} tok (sim)</span>
              <span>~{selectedNode.estimatedLatencyMs} ms (sim)</span>
            </div>
          </div>

          {pipeline.runState === "awaiting_approval" ? (
            <div
              role="region"
              aria-label="Human Approval Gate decision"
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 p-4"
            >
              <div className="flex items-start gap-2.5">
                <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-500" aria-hidden="true" />
                <div>
                  <p className="text-sm font-semibold text-[var(--af-text)]">
                    Approval Gate Paused (Simulation)
                  </p>
                  <p className="text-xs text-[var(--af-text-muted)]">
                    Confirm how the owner controls high-risk actions. No files, Git branches, or DB
                    tables will change.
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={pipeline.approveGate}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-500 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-500"
                >
                  <CircleCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Approve (Demo)
                </button>
                <button
                  type="button"
                  onClick={pipeline.rejectGate}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-rose-500 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-500"
                >
                  <CircleX className="h-3.5 w-3.5" aria-hidden="true" />
                  Reject (Demo)
                </button>
              </div>
            </div>
          ) : null}

          <div
            role="tablist"
            aria-label="Inspector views"
            className="flex gap-1 border-b border-[var(--af-border)]"
          >
            {(
              [
                { id: "output", label: "Artifact Preview" },
                { id: "guardrails", label: "Guardrails" },
                { id: "audit", label: `Audit Log (${pipeline.auditEntries.length})` },
              ] as const
            ).map((tab) => {
              const selected = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  id={`tab-${tab.id}`}
                  role="tab"
                  type="button"
                  aria-selected={selected}
                  aria-controls={`panel-${tab.id}`}
                  onClick={() => setActiveTab(tab.id)}
                  className={`border-b-2 px-3 py-2 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-[var(--af-blue)] ${
                    selected
                      ? "border-[var(--af-blue)] text-[var(--af-blue-text)]"
                      : "border-transparent text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          <div
            id={`panel-${activeTab}`}
            role="tabpanel"
            aria-labelledby={`tab-${activeTab}`}
            className="min-h-36"
          >
            {activeTab === "output" ? (
              <pre className="overflow-x-auto rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-4 font-mono text-xs leading-5 text-[var(--af-text)]">
                {selectedNode.artifactPreview}
              </pre>
            ) : null}

            {activeTab === "guardrails" ? (
              <ul className="flex flex-col gap-2">
                {selectedNode.guardrails.map((item) => (
                  <li
                    key={item}
                    className="flex items-center gap-2.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 px-3 py-2 text-xs"
                  >
                    <CircleCheck className="h-4 w-4 shrink-0 text-emerald-500" aria-hidden="true" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            ) : null}

            {activeTab === "audit" ? (
              <ul className="flex flex-col gap-2">
                {pipeline.auditEntries.map((entry) => (
                  <li
                    key={entry.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[var(--af-blue-text)]">
                        {entry.eventType}
                      </span>
                      <span className="text-[var(--af-text-muted)]">{entry.detail}</span>
                    </div>
                    <Badge
                      variant={
                        entry.outcome === "approved"
                          ? "emerald"
                          : entry.outcome === "rejected"
                            ? "rose"
                            : entry.outcome === "pending"
                              ? "amber"
                              : "neutral"
                      }
                    >
                      {entry.outcome}
                    </Badge>
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        </section>

        <section
          aria-label="Live backend diagnostics"
          className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-sm font-semibold tracking-tight">
              <Server className="h-4 w-4 text-[var(--af-blue-text)]" aria-hidden="true" />
              Backend Diagnostics
            </h2>
            <button
              type="button"
              onClick={handleRefreshDiagnostics}
              disabled={isRefreshing}
              aria-label="Refresh backend diagnostics"
              className="inline-flex h-7 items-center gap-1 rounded-md border border-[var(--af-border)] px-2 text-xs text-[var(--af-text-muted)] hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <RefreshCw
                className={`h-3 w-3 ${isRefreshing && !reducedMotion ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Refresh
            </button>
          </div>

          <dl className="flex flex-col gap-3 text-xs">
            <div className="flex items-center justify-between gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 px-3 py-2.5">
              <dt className="text-[var(--af-text-muted)]">GET /health</dt>
              <dd>
                {healthState?.state === "online" ? (
                  <Badge variant="emerald">ok · v{healthState.payload.version}</Badge>
                ) : healthState?.state === "offline" ? (
                  <Badge variant="amber">offline ({healthState.reason})</Badge>
                ) : (
                  <Badge variant="neutral">checking</Badge>
                )}
              </dd>
            </div>

            <div className="flex items-center justify-between gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 px-3 py-2.5">
              <dt className="text-[var(--af-text-muted)]">GET /health/ready</dt>
              <dd>
                {readinessState?.state === "ready" ? (
                  <Badge variant={readinessState.payload.status === "ok" ? "emerald" : "amber"}>
                    {readinessState.payload.status} · db:{readinessState.payload.checks.database}
                  </Badge>
                ) : readinessState?.state === "not_ready" ? (
                  <Badge variant="rose">
                    503 · db:{readinessState.payload.checks.database}
                  </Badge>
                ) : readinessState?.state === "offline" ? (
                  <Badge variant="amber">offline</Badge>
                ) : (
                  <Badge variant="neutral">checking</Badge>
                )}
              </dd>
            </div>

            <div className="flex flex-col gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 px-3 py-2.5">
              <div className="flex items-center justify-between gap-2">
                <dt className="text-[var(--af-text-muted)]">Cloud Egress</dt>
                <dd>
                  {systemState?.state === "ok" ? (
                    <Badge variant={systemState.payload.cloud_egress_allowed ? "rose" : "emerald"}>
                      {systemState.payload.cloud_egress_allowed ? "enabled" : "blocked"}
                    </Badge>
                  ) : (
                    <Badge variant="neutral">OFF by default</Badge>
                  )}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2">
                <dt className="text-[var(--af-text-muted)]">Local Model Default</dt>
                <dd className="font-mono text-[11px] text-[var(--af-text)]">
                  {systemState?.state === "ok"
                    ? systemState.payload.lm_studio_default_model
                    : "nvidia/nemotron-3-nano-4b"}
                </dd>
              </div>
            </div>
          </dl>

          <p className="mt-auto text-[11px] leading-4 text-[var(--af-text-muted)]">
            Endpoint: <span className="font-mono">{publicEnv.apiBaseUrl}</span>. Start FastAPI with{" "}
            <span className="font-mono">make api-dev</span> (dev CORS allows localhost and 127.0.0.1).
          </p>
        </section>
      </div>

      <LiveWorkflowsPanel />

      <section
        aria-label="Mission progress overview"
        className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4"
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xs font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
            Roadmap Snapshot — v0.1.0 → v0.2.0-dev
          </h2>
          <span className="font-mono text-xs text-[var(--af-text)]">Level 12 • 2375 XP</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {ROADMAP_SNAPSHOT.map((item) => (
            <Badge
              key={item.id}
              variant={
                item.status === "done"
                  ? "emerald"
                  : item.status === "active"
                    ? "blue"
                    : "neutral"
              }
            >
              <span className="font-mono">{item.id}</span> {item.label}
            </Badge>
          ))}
        </div>
      </section>
    </div>
  );
}
