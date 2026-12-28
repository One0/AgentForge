"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Info,
  KeyRound,
  Lock,
  RefreshCw,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import {
  type PostureStatus,
  fetchSecurityOverview,
  runSecretScanPreview,
} from "@/shared/lib/security-client";

function formatShortDate(raw: string): string {
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return date.toISOString().slice(0, 16).replace("T", " ") + " UTC";
}

function StatusBadge({ status }: { status: PostureStatus }) {
  if (status === "pass") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-emerald-500">
        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
        pass
      </span>
    );
  }
  if (status === "warn") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-amber-500">
        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
        warn
      </span>
    );
  }
  if (status === "fail") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-rose-500/40 bg-rose-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-rose-500">
        <XCircle className="h-3 w-3" aria-hidden="true" />
        fail
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-[var(--af-text-muted)]">
      <Info className="h-3 w-3" aria-hidden="true" />
      info
    </span>
  );
}

export function SecurityCenter() {
  const [sampleText, setSampleText] = useState("");

  const overviewQuery = useQuery({
    queryKey: ["security-overview"],
    queryFn: fetchSecurityOverview,
    retry: false,
  });

  const scanMutation = useMutation({
    mutationFn: (text: string) => runSecretScanPreview(text),
  });

  const data = overviewQuery.data;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[var(--af-border)] pb-5">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[var(--af-cyan-text)]">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            <span>Engineering</span>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight text-[var(--af-text)]">
              Security Center
            </h1>
            <span className="rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--af-text)]">
              ZERO-EGRESS
            </span>
          </div>
          <p className="max-w-2xl text-sm text-[var(--af-text-muted)]">
            Live fail-closed posture checks, least-privilege policy matrices, aggregate non-PII
            security telemetry, and an in-memory Outbound Secret Guard tester.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void overviewQuery.refetch()}
          className="inline-flex items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] transition hover:bg-[var(--af-surface-muted)]"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Refresh</span>
        </button>
      </header>

      {overviewQuery.isLoading ? (
        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-6 text-sm text-[var(--af-text-muted)]">
          Loading Security Center posture...
        </div>
      ) : overviewQuery.isError ? (
        <div
          role="alert"
          className="space-y-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-5 text-sm"
        >
          <div className="flex items-center gap-2 font-semibold text-rose-500">
            <AlertTriangle className="h-4 w-4" aria-hidden="true" />
            <span>Unable to load Security Center</span>
          </div>
          <p className="text-xs text-[var(--af-text)]">
            {(overviewQuery.error as Error).message}
          </p>
        </div>
      ) : data ? (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="text-xs text-[var(--af-text-muted)]">Posture Summary</div>
              <p className="mt-2 font-mono text-xl font-semibold text-[var(--af-text)]">
                {data.summary.pass_count} pass • {data.summary.warn_count} warn
              </p>
              <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
                {data.summary.fail_count} fail • {data.summary.info_count} info
              </p>
            </div>

            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="text-xs text-[var(--af-text-muted)]">Cloud LLM Egress</div>
              <p
                className={`mt-2 font-mono text-xl font-semibold ${
                  data.config.cloud_egress_allowed ? "text-amber-500" : "text-emerald-500"
                }`}
              >
                {data.config.cloud_egress_allowed ? "ENABLED" : "OFF"}
              </p>
              <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
                {data.config.daily_cloud_token_limit.toLocaleString()} tok / $
                {data.config.daily_cloud_budget_usd.toFixed(2)} • GH:{" "}
                {data.config.github_egress_allowed ? "RO" : "OFF"}
              </p>
            </div>

            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="text-xs text-[var(--af-text-muted)]">Auth Enforcement</div>
              <p
                className={`mt-2 font-mono text-xl font-semibold ${
                  data.config.auth_required ? "text-emerald-500" : "text-amber-500"
                }`}
              >
                {data.config.auth_required ? "REQUIRED" : "LOCAL DEV"}
              </p>
              <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
                {data.config.deployment_profile} • SameSite={data.config.cookie_samesite}
              </p>
            </div>

            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
              <div className="text-xs text-[var(--af-text-muted)]">Outbound Secret Guard</div>
              <p
                className={`mt-2 font-mono text-xl font-semibold ${
                  data.config.outbound_secret_guard ? "text-emerald-500" : "text-rose-500"
                }`}
              >
                {data.config.outbound_secret_guard ? "ON" : "OFF"}
              </p>
              <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
                {data.policies.secret_guard_rules.length} active credential rules
              </p>
            </div>
          </section>

          <section className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
            <h2 className="text-sm font-semibold text-[var(--af-text)]">Runtime Posture Checks</h2>
            <ul className="mt-3 divide-y divide-[var(--af-border)]">
              {data.checks.map((check) => (
                <li
                  key={check.id}
                  className="flex flex-wrap items-start justify-between gap-3 py-3 text-xs"
                >
                  <div className="space-y-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium text-[var(--af-text)]">{check.label}</span>
                      <StatusBadge status={check.status} />
                    </div>
                    <p className="text-[var(--af-text-muted)]">{check.detail}</p>
                  </div>
                  <span className="rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2 py-0.5 font-mono text-[11px] text-[var(--af-text)]">
                    {check.value}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <div className="grid gap-6 lg:grid-cols-2">
            <section className="space-y-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
              <div className="flex items-center gap-2">
                <Lock className="h-4 w-4 text-amber-500" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-[var(--af-text)]">
                  Least-Privilege Policy Matrix
                </h2>
              </div>

              <div className="space-y-2 text-xs">
                <p className="font-medium text-[var(--af-text-muted)]">Agent Allowed Scopes</p>
                <div className="flex flex-wrap gap-1.5">
                  {data.policies.agent_allowed_scopes.map((scope) => (
                    <span
                      key={scope}
                      className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] text-emerald-500"
                    >
                      {scope}
                    </span>
                  ))}
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <p className="font-medium text-[var(--af-text-muted)]">
                  Agent Locked Scopes (Denied by Policy)
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {data.policies.agent_blocked_scopes.map((scope) => (
                    <span
                      key={scope}
                      className="rounded border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 font-mono text-[11px] text-rose-500"
                    >
                      {scope}
                    </span>
                  ))}
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <p className="font-medium text-[var(--af-text-muted)]">
                  Workflow Action Allowlist / Blocklist
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {data.policies.workflow_allowed_actions.map((action) => (
                    <span
                      key={action}
                      className="rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2 py-0.5 font-mono text-[11px] text-[var(--af-text)]"
                    >
                      {action}
                    </span>
                  ))}
                  {data.policies.workflow_blocked_actions.map((action) => (
                    <span
                      key={action}
                      className="rounded border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 font-mono text-[11px] text-rose-500"
                    >
                      {action}
                    </span>
                  ))}
                </div>
              </div>

              <div className="space-y-2 border-t border-[var(--af-border)] pt-3 text-xs">
                <div className="flex items-center gap-1.5 font-medium text-[var(--af-text-muted)]">
                  <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Allowlisted API Key Env Vars</span>
                </div>
                <p className="font-mono text-[11px] text-[var(--af-text)]">
                  {data.policies.allowed_api_key_env_vars.join(", ")}
                </p>
              </div>
            </section>

            <section className="space-y-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Database className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
                  <h2 className="text-sm font-semibold text-[var(--af-text)]">
                    Redacted Telemetry (MySQL 8.4)
                  </h2>
                </div>
                <span className="font-mono text-[10px] uppercase text-[var(--af-text-muted)]">
                  {data.telemetry.source}
                </span>
              </div>

              {!data.telemetry.available || !data.telemetry.counts ? (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-[var(--af-text)]">
                  {data.telemetry.note ??
                    "Database telemetry is unavailable right now; posture checks remain active."}
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] p-3">
                      <div className="text-[var(--af-text-muted)]">Active Sessions</div>
                      <div className="mt-1 font-mono text-lg font-semibold text-[var(--af-text)]">
                        {data.telemetry.counts.active_sessions}
                      </div>
                    </div>
                    <div className="rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] p-3">
                      <div className="text-[var(--af-text-muted)]">Locked Accounts</div>
                      <div className="mt-1 font-mono text-lg font-semibold text-[var(--af-text)]">
                        {data.telemetry.counts.locked_accounts}
                      </div>
                    </div>
                    <div className="rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] p-3">
                      <div className="text-[var(--af-text-muted)]">Failed Logins (24h)</div>
                      <div className="mt-1 font-mono text-lg font-semibold text-[var(--af-text)]">
                        {data.telemetry.counts.failed_logins_24h}
                      </div>
                    </div>
                    <div className="rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] p-3">
                      <div className="text-[var(--af-text-muted)]">Security Alerts (24h)</div>
                      <div className="mt-1 font-mono text-lg font-semibold text-[var(--af-text)]">
                        {data.telemetry.counts.security_alerts_24h}
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2 text-xs">
                    <p className="font-medium text-[var(--af-text-muted)]">
                      Recent Non-PII Alert Events (max 5)
                    </p>
                    {data.telemetry.recent_alerts.length === 0 ? (
                      <p className="text-[var(--af-text-muted)]">
                        No denied/blocked/error audit events recorded.
                      </p>
                    ) : (
                      <ul className="divide-y divide-[var(--af-border)] rounded-lg border border-[var(--af-border)] px-3">
                        {data.telemetry.recent_alerts.map((alert) => (
                          <li
                            key={`${alert.correlation_id}-${alert.created_at}`}
                            className="flex flex-wrap items-center justify-between gap-2 py-2"
                          >
                            <div>
                              <span className="font-mono font-medium text-[var(--af-text)]">
                                {alert.event_type}
                              </span>
                              <span className="ml-2 rounded border border-rose-500/30 bg-rose-500/10 px-1.5 py-0.5 font-mono text-[10px] uppercase text-rose-500">
                                {alert.outcome}
                              </span>
                            </div>
                            <span className="font-mono text-[10px] text-[var(--af-text-muted)]">
                              {formatShortDate(alert.created_at)}
                            </span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </>
              )}
              <p className="text-[11px] text-[var(--af-text-muted)]">
                Usernames, IP addresses, session hashes, and raw payloads are excluded from this
                endpoint.
              </p>
            </section>
          </div>

          <section className="space-y-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <ScanSearch className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-[var(--af-text)]">
                  Outbound Secret Guard Tester (In-Memory)
                </h2>
              </div>
              <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                {data.policies.secret_guard_rules.length} rules • persisted=false
              </span>
            </div>

            <p className="text-xs text-[var(--af-text-muted)]">
              Test whether outbound prompt text would trigger a secret guard block. Input is
              evaluated in memory and returns matched rule names only — never stored or logged.
              Avoid pasting real production secrets here.
            </p>

            <textarea
              aria-label="Payload text to scan for credential patterns"
              rows={3}
              maxLength={16000}
              value={sampleText}
              onChange={(event) => setSampleText(event.target.value)}
              placeholder="Paste benign text or a synthetic placeholder string to test guard rules..."
              className="w-full rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 font-mono text-xs text-[var(--af-text)] placeholder:text-[var(--af-text-muted)] focus:border-[var(--af-blue)] focus:outline-none"
            />

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={scanMutation.isPending}
                onClick={() => scanMutation.mutate(sampleText)}
                className="inline-flex items-center gap-2 rounded-lg bg-[var(--af-blue)] px-3.5 py-2 text-xs font-medium text-white transition hover:opacity-90 disabled:opacity-60"
              >
                <ScanSearch className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{scanMutation.isPending ? "Scanning..." : "Scan Payload"}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setSampleText("");
                  scanMutation.reset();
                }}
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-2 text-xs font-medium text-[var(--af-text)] transition hover:opacity-90"
              >
                Clear
              </button>
            </div>

            {scanMutation.isError ? (
              <div
                role="alert"
                className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-500"
              >
                {(scanMutation.error as Error).message}
              </div>
            ) : scanMutation.data ? (
              <div
                className={`space-y-2 rounded-lg border p-3 text-xs ${
                  scanMutation.data.blocked
                    ? "border-rose-500/40 bg-rose-500/10"
                    : "border-emerald-500/40 bg-emerald-500/10"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 font-semibold">
                    {scanMutation.data.blocked ? (
                      <>
                        <ShieldAlert className="h-4 w-4 text-rose-500" aria-hidden="true" />
                        <span className="text-rose-500">BLOCKED BY GUARD RULES</span>
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-4 w-4 text-emerald-500" aria-hidden="true" />
                        <span className="text-emerald-500">CLEAR — NO RULE MATCHES</span>
                      </>
                    )}
                  </div>
                  <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                    checked {scanMutation.data.rules_checked} rules •{" "}
                    {scanMutation.data.input_length} chars • persisted=
                    {String(scanMutation.data.persisted)}
                  </span>
                </div>
                {scanMutation.data.matched_rules.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {scanMutation.data.matched_rules.map((rule) => (
                      <span
                        key={rule}
                        className="rounded border border-rose-500/40 bg-[var(--af-surface)] px-2 py-0.5 font-mono text-[11px] text-rose-500"
                      >
                        {rule}
                      </span>
                    ))}
                  </div>
                ) : null}
                {!scanMutation.data.guard_enabled ? (
                  <p className="text-amber-500">
                    Note: AGENTFORGE_OUTBOUND_SECRET_GUARD is currently disabled in runtime config.
                  </p>
                ) : null}
              </div>
            ) : null}
          </section>

          <footer className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--af-text-muted)]">
            <div className="flex flex-wrap items-center gap-3">
              <Link href="/github" className="text-[var(--af-blue-text)] hover:underline">
                GitHub Center
              </Link>
              <Link href="/audit" className="text-[var(--af-blue-text)] hover:underline">
                Audit Explorer
              </Link>
              <Link href="/models" className="text-[var(--af-blue-text)] hover:underline">
                Model Gateway
              </Link>
            </div>
            <span className="font-mono text-[11px]">cid={data.correlation_id}</span>
          </footer>
        </>
      ) : null}
    </div>
  );
}
