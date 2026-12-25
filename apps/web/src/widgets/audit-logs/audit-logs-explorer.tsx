"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ChevronLeft,
  ChevronRight,
  Database,
  FilterX,
  RefreshCw,
  ScrollText,
  ShieldCheck,
} from "lucide-react";
import { type FormEvent, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  AuditApiError,
  type AuditLogItem,
  fetchAuditLogs,
} from "@/shared/lib/audit-client";
import { Badge, type BadgeVariant } from "@/shared/ui/badge";

function outcomeVariant(outcome: string): BadgeVariant {
  switch (outcome) {
    case "ok":
    case "approved":
    case "succeeded":
      return "emerald";
    case "pending":
      return "amber";
    case "denied":
    case "rejected":
    case "failed":
    case "cancelled":
      return "rose";
    default:
      return "neutral";
  }
}

function formatUtcTimestamp(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) {
    return iso;
  }
  return parsed.toISOString().replace("T", " ").replace(/\.\d{3}Z$/, " UTC");
}

function domainBadgeVariant(resourceType: string): BadgeVariant {
  switch (resourceType) {
    case "provider":
      return "cyan";
    case "agent":
      return "blue";
    case "workflow_run":
    case "approval":
      return "amber";
    default:
      return "neutral";
  }
}

export function AuditLogsExplorer() {
  const queryClient = useQueryClient();

  const [eventType, setEventType] = useState("");
  const [resourceType, setResourceType] = useState("");
  const [outcome, setOutcome] = useState("");
  const [correlationInput, setCorrelationInput] = useState("");
  const [appliedCorrelation, setAppliedCorrelation] = useState("");
  const [limit, setLimit] = useState(25);
  const [offset, setOffset] = useState(0);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const auditQuery = useQuery({
    queryKey: [
      "audit-logs",
      {
        eventType,
        resourceType,
        outcome,
        appliedCorrelation,
        limit,
        offset,
      },
    ],
    queryFn: ({ signal }) =>
      fetchAuditLogs(
        publicEnv.apiBaseUrl,
        {
          event_type: eventType || undefined,
          resource_type: resourceType || undefined,
          outcome: outcome || undefined,
          correlation_id: appliedCorrelation || undefined,
          limit,
          offset,
        },
        signal,
      ),
    retry: false,
    refetchInterval: autoRefresh ? 10_000 : false,
  });

  const data = auditQuery.data;
  const items: ReadonlyArray<AuditLogItem> = data?.items ?? [];
  const selectedItem = items.find((item) => item.id === selectedId) ?? items[0] ?? null;

  const hasActiveFilters = Boolean(
    eventType || resourceType || outcome || appliedCorrelation,
  );

  const rangeStart = data && data.total > 0 ? data.offset + 1 : 0;
  const rangeEnd = data ? data.offset + items.length : 0;

  const handleApplyCorrelation = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setAppliedCorrelation(correlationInput.trim());
    setOffset(0);
  };

  const handleDrillDownCorrelation = (correlationId: string) => {
    setCorrelationInput(correlationId);
    setAppliedCorrelation(correlationId);
    setOffset(0);
  };

  const handleResetFilters = () => {
    setEventType("");
    setResourceType("");
    setOutcome("");
    setCorrelationInput("");
    setAppliedCorrelation("");
    setOffset(0);
  };

  const errorText = (() => {
    if (!auditQuery.isError) {
      return null;
    }
    const err = auditQuery.error;
    if (err instanceof AuditApiError) {
      return `${err.code} (HTTP ${err.status}): ${err.message}`;
    }
    return `Audit logs API is unreachable at ${publicEnv.apiBaseUrl}. Ensure Docker MySQL 8.4 is healthy and run make api-dev.`;
  })();

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-5">
      <section className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="emerald">LIVE (MySQL 8.4)</Badge>
              <Badge variant="cyan">READ-ONLY</Badge>
              <Badge variant="blue">Mission 014</Badge>
            </div>
            <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight sm:text-3xl">
              <ScrollText className="h-6 w-6 text-[var(--af-cyan-text)]" aria-hidden="true" />
              Audit Logs Explorer
            </h1>
            <p className="max-w-2xl text-sm leading-6 text-[var(--af-text-muted)]">
              Inspect redacted security, Model Gateway, Agent Studio, and workflow approval events
              directly from MySQL 8.4 with correlation-ID tracing and server-side pagination.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-2 text-xs text-[var(--af-text)]">
              <input
                type="checkbox"
                checked={autoRefresh}
                onChange={(event) => setAutoRefresh(event.target.checked)}
                className="h-3.5 w-3.5 accent-[var(--af-blue)]"
              />
              Auto-refresh (10s)
            </label>
            <button
              type="button"
              onClick={() => void queryClient.invalidateQueries({ queryKey: ["audit-logs"] })}
              disabled={auditQuery.isFetching}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-2 text-xs font-medium text-[var(--af-text)] hover:border-[var(--af-blue)]/50 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${auditQuery.isFetching ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Refresh
            </button>
          </div>
        </div>

        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Matching Events
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {data ? data.total : "—"}
            </dd>
          </div>
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Event Types
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {data ? data.facets.event_types.length : "—"}
            </dd>
          </div>
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Resource Domains
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {data ? data.facets.resource_types.length : "—"}
            </dd>
          </div>
          <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
            <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
              Distinct Outcomes
            </dt>
            <dd className="mt-1 font-mono text-xl font-semibold text-[var(--af-text)]">
              {data ? data.facets.outcomes.length : "—"}
            </dd>
          </div>
        </dl>
      </section>

      <section
        aria-label="Audit log filters"
        className="flex flex-col gap-3 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
      >
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
          <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
            Event Type
            <select
              aria-label="Filter by event type"
              value={eventType}
              onChange={(event) => {
                setEventType(event.target.value);
                setOffset(0);
              }}
              className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <option value="">All event types</option>
              {(data?.facets.event_types ?? []).map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
            Resource Type
            <select
              aria-label="Filter by resource type"
              value={resourceType}
              onChange={(event) => {
                setResourceType(event.target.value);
                setOffset(0);
              }}
              className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <option value="">All resources</option>
              {(data?.facets.resource_types ?? []).map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
            Outcome
            <select
              aria-label="Filter by outcome"
              value={outcome}
              onChange={(event) => {
                setOutcome(event.target.value);
                setOffset(0);
              }}
              className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <option value="">All outcomes</option>
              {(data?.facets.outcomes ?? []).map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
            Page Size
            <select
              aria-label="Page size"
              value={String(limit)}
              onChange={(event) => {
                setLimit(Number(event.target.value));
                setOffset(0);
              }}
              className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <option value="10">10 per page</option>
              <option value="25">25 per page</option>
              <option value="50">50 per page</option>
            </select>
          </label>
        </div>

        <form onSubmit={handleApplyCorrelation} className="flex flex-wrap items-end gap-2">
          <label className="flex min-w-60 flex-1 flex-col gap-1 text-xs text-[var(--af-text-muted)]">
            Correlation ID
            <input
              type="text"
              maxLength={64}
              value={correlationInput}
              onChange={(event) => setCorrelationInput(event.target.value)}
              placeholder="Exact match, e.g. corr-gw-1 or click any row ID"
              className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 font-mono text-xs text-[var(--af-text)] placeholder:text-[var(--af-text-muted)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            />
          </label>
          <button
            type="submit"
            className="rounded-lg bg-[var(--af-blue)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          >
            Apply ID
          </button>
          <button
            type="button"
            onClick={handleResetFilters}
            disabled={!hasActiveFilters && !correlationInput}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] px-3 py-2 text-xs font-medium text-[var(--af-text-muted)] hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] disabled:opacity-45 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          >
            <FilterX className="h-3.5 w-3.5" aria-hidden="true" />
            Clear Filters
          </button>
        </form>
      </section>

      {errorText ? (
        <div
          role="alert"
          className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-[var(--af-text)]"
        >
          {errorText}
        </div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-3">
          <section
            aria-label="Audit events list"
            className="flex flex-col gap-3 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 lg:col-span-2"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--af-text-muted)]">
              <span className="flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-emerald-500" aria-hidden="true" />
                {auditQuery.isLoading
                  ? "Loading audit records..."
                  : `Showing ${rangeStart}–${rangeEnd} of ${data?.total ?? 0}`}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setOffset((prev) => Math.max(0, prev - limit))}
                  disabled={offset === 0 || auditQuery.isFetching}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] px-2.5 py-1 text-xs text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] disabled:opacity-40 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                  Prev
                </button>
                <button
                  type="button"
                  onClick={() => setOffset((prev) => prev + limit)}
                  disabled={!data?.has_more || auditQuery.isFetching}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] px-2.5 py-1 text-xs text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] disabled:opacity-40 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  Next
                  <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              </div>
            </div>

            {items.length === 0 && !auditQuery.isLoading ? (
              <p className="rounded-xl border border-dashed border-[var(--af-border)] p-5 text-xs text-[var(--af-text-muted)]">
                No audit events matched the selected filters.
              </p>
            ) : (
              <ul className="flex flex-col gap-2">
                {items.map((item) => {
                  const isSelected = selectedItem?.id === item.id;
                  return (
                    <li
                      key={item.id}
                      className={`flex flex-col gap-2 rounded-xl border p-3.5 text-xs transition-colors ${
                        isSelected
                          ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10"
                          : "border-[var(--af-border)] bg-[var(--af-surface-muted)]/50 hover:border-[var(--af-blue)]/40"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => setSelectedId(item.id)}
                          aria-pressed={isSelected}
                          className="text-left font-mono font-semibold text-[var(--af-blue-text)] hover:underline focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                        >
                          {item.event_type}
                        </button>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant={domainBadgeVariant(item.resource_type)}>
                            {item.resource_type}
                          </Badge>
                          <Badge variant={outcomeVariant(item.outcome)}>{item.outcome}</Badge>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--af-text-muted)]">
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                          <span className="font-mono">{formatUtcTimestamp(item.created_at)}</span>
                          <span>
                            {item.actor_type}:{item.actor_id}
                          </span>
                          {item.resource_id ? (
                            <span className="font-mono">res:{item.resource_id}</span>
                          ) : null}
                        </div>

                        <button
                          type="button"
                          onClick={() => handleDrillDownCorrelation(item.correlation_id)}
                          title="Filter by this correlation ID"
                          className="rounded border border-[var(--af-border)] bg-[var(--af-bg)] px-2 py-0.5 font-mono text-[10px] text-[var(--af-text)] hover:border-[var(--af-blue)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                        >
                          corr:{item.correlation_id}
                        </button>
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          <section
            aria-label="Redacted event details inspector"
            className="flex flex-col gap-3 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
          >
            <div className="flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold tracking-tight">
                <ShieldCheck className="h-4 w-4 text-emerald-500" aria-hidden="true" />
                Event Inspector
              </h2>
              <Badge variant="emerald">redacted</Badge>
            </div>

            {selectedItem ? (
              <div className="flex flex-col gap-3 text-xs">
                <dl className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-3">
                  <div className="flex items-center justify-between gap-2">
                    <dt className="text-[var(--af-text-muted)]">Event</dt>
                    <dd className="font-mono text-[11px] text-[var(--af-text)]">
                      {selectedItem.event_type}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <dt className="text-[var(--af-text-muted)]">Actor</dt>
                    <dd className="font-mono text-[11px] text-[var(--af-text)]">
                      {selectedItem.actor_type}:{selectedItem.actor_id}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <dt className="text-[var(--af-text-muted)]">Resource</dt>
                    <dd className="font-mono text-[11px] text-[var(--af-text)]">
                      {selectedItem.resource_type}
                      {selectedItem.resource_id ? ` / ${selectedItem.resource_id}` : ""}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <dt className="text-[var(--af-text-muted)]">Timestamp</dt>
                    <dd className="font-mono text-[11px] text-[var(--af-text)]">
                      {formatUtcTimestamp(selectedItem.created_at)}
                    </dd>
                  </div>
                </dl>

                <div className="flex flex-col gap-1.5">
                  <span className="text-[11px] font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
                    details_json (escaped &amp; redacted)
                  </span>
                  <pre className="max-h-80 overflow-auto rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-3 font-mono text-[11px] leading-5 text-[var(--af-text)]">
                    {selectedItem.details_json !== null
                      ? JSON.stringify(selectedItem.details_json, null, 2)
                      : "null"}
                  </pre>
                </div>
              </div>
            ) : (
              <p className="rounded-xl border border-dashed border-[var(--af-border)] p-4 text-xs text-[var(--af-text-muted)]">
                Select an audit event to inspect its redacted metadata payload.
              </p>
            )}

            <p className="mt-auto text-[11px] leading-4 text-[var(--af-text-muted)]">
              Payloads are scrubbed on write and re-redacted on read via{" "}
              <span className="font-mono">redact_mapping()</span>. This endpoint exposes no write,
              update, or delete methods.
            </p>
          </section>
        </div>
      )}
    </div>
  );
}
