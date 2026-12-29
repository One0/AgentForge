"use client";

import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  GitBranch,
  Lock,
  Moon,
  RefreshCw,
  RotateCcw,
  Server,
  Settings as SettingsIcon,
  ShieldCheck,
  Sparkles,
  Sun,
} from "lucide-react";
import Link from "next/link";
import { useState, useSyncExternalStore } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  GITHUB_MODE_STORAGE_KEY,
  MOTION_STORAGE_KEY,
  THEME_STORAGE_KEY,
  getGitHubDefaultModeSnapshot,
  getReducedMotionSnapshot,
  getServerGitHubDefaultModeSnapshot,
  getServerReducedMotionSnapshot,
  getServerThemeSnapshot,
  getThemeSnapshot,
  resetPreferences,
  setGitHubDefaultModePreference,
  setReducedMotionPreference,
  setThemePreference,
  subscribePreferences,
} from "@/shared/lib/preferences-store";
import { fetchSecurityOverview } from "@/shared/lib/security-client";
import { fetchApiReadiness, fetchSystemStatus } from "@/shared/lib/system-client";

function BoolPill({ enabled, onLabel, offLabel }: { enabled: boolean; onLabel: string; offLabel: string }) {
  return (
    <span
      className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${
        enabled
          ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-500"
          : "border-[var(--af-border)] bg-[var(--af-surface-muted)] text-[var(--af-text-muted)]"
      }`}
    >
      {enabled ? onLabel : offLabel}
    </span>
  );
}

export function SettingsPanel() {
  const [resetNotice, setResetNotice] = useState(false);

  const theme = useSyncExternalStore(
    subscribePreferences,
    getThemeSnapshot,
    getServerThemeSnapshot,
  );
  const reducedMotion = useSyncExternalStore(
    subscribePreferences,
    getReducedMotionSnapshot,
    getServerReducedMotionSnapshot,
  );
  const githubDefaultMode = useSyncExternalStore(
    subscribePreferences,
    getGitHubDefaultModeSnapshot,
    getServerGitHubDefaultModeSnapshot,
  );

  const readinessQuery = useQuery({
    queryKey: ["settings-api-readiness", publicEnv.apiBaseUrl],
    queryFn: ({ signal }) => fetchApiReadiness(publicEnv.apiBaseUrl, signal),
    retry: false,
  });

  const systemQuery = useQuery({
    queryKey: ["settings-system-status", publicEnv.apiBaseUrl],
    queryFn: ({ signal }) => fetchSystemStatus(publicEnv.apiBaseUrl, signal),
    retry: false,
  });

  const securityQuery = useQuery({
    queryKey: ["settings-security-overview"],
    queryFn: fetchSecurityOverview,
    retry: false,
  });

  const handleRefresh = () => {
    void readinessQuery.refetch();
    void systemQuery.refetch();
    void securityQuery.refetch();
  };

  const handleReset = () => {
    resetPreferences();
    setResetNotice(true);
  };

  const readiness = readinessQuery.data;
  const system = systemQuery.data;
  const security = securityQuery.data;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[var(--af-border)] pb-5">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[var(--af-cyan-text)]">
            <SettingsIcon className="h-4 w-4" aria-hidden="true" />
            <span>Growth</span>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight text-[var(--af-text)]">
              Settings
            </h1>
            <span className="rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--af-text)]">
              LOCAL PREFS &amp; READ-ONLY RUNTIME
            </span>
          </div>
          <p className="max-w-2xl text-sm text-[var(--af-text-muted)]">
            Manage browser-local workspace preferences and inspect non-secret runtime diagnostics.
            Server credentials and environment flags remain strictly read-only from the UI.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRefresh}
          className="inline-flex items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] transition hover:bg-[var(--af-surface-muted)]"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Refresh Diagnostics</span>
        </button>
      </header>

      <section className="space-y-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-[var(--af-text)]">
              Local Workspace Preferences
            </h2>
            <p className="text-xs text-[var(--af-text-muted)]">
              Stored only in this browser&apos;s <span className="font-mono">localStorage</span>; never
              transmitted to the API.
            </p>
          </div>
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-1.5 text-xs font-medium text-[var(--af-text)] transition hover:opacity-90"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Reset Local Preferences</span>
          </button>
        </div>

        {resetNotice ? (
          <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-500">
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>Local preferences cleared back to defaults (dark theme, system motion, Demo mode).</span>
          </div>
        ) : null}

        <div className="grid gap-4 md:grid-cols-3">
          <div className="space-y-3 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-[var(--af-text)]">
              {theme === "dark" ? (
                <Moon className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
              ) : (
                <Sun className="h-4 w-4 text-amber-500" aria-hidden="true" />
              )}
              <span>Theme Polarity</span>
            </div>
            <p className="text-xs text-[var(--af-text-muted)]">
              Synced immediately with the top bar and Command Palette (<span className="font-mono">⌘K</span>).
            </p>
            <div role="group" aria-label="Theme polarity" className="flex gap-2">
              <button
                type="button"
                aria-pressed={theme === "dark"}
                onClick={() => {
                  setResetNotice(false);
                  setThemePreference("dark");
                }}
                className={`flex-1 rounded-md border px-2.5 py-1.5 text-xs font-medium transition ${
                  theme === "dark"
                    ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                    : "border-[var(--af-border)] bg-[var(--af-surface)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                Dark
              </button>
              <button
                type="button"
                aria-pressed={theme === "light"}
                onClick={() => {
                  setResetNotice(false);
                  setThemePreference("light");
                }}
                className={`flex-1 rounded-md border px-2.5 py-1.5 text-xs font-medium transition ${
                  theme === "light"
                    ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                    : "border-[var(--af-border)] bg-[var(--af-surface)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                Light
              </button>
            </div>
          </div>

          <div className="space-y-3 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-[var(--af-text)]">
              <Sparkles className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
              <span>Motion Preference</span>
            </div>
            <p className="text-xs text-[var(--af-text-muted)]">
              Controls CSS transition and animation intensity across workspace views.
            </p>
            <div role="group" aria-label="Motion preference" className="flex gap-2">
              <button
                type="button"
                aria-pressed={!reducedMotion}
                onClick={() => {
                  setResetNotice(false);
                  setReducedMotionPreference(false);
                }}
                className={`flex-1 rounded-md border px-2.5 py-1.5 text-xs font-medium transition ${
                  !reducedMotion
                    ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                    : "border-[var(--af-border)] bg-[var(--af-surface)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                Auto
              </button>
              <button
                type="button"
                aria-pressed={reducedMotion}
                onClick={() => {
                  setResetNotice(false);
                  setReducedMotionPreference(true);
                }}
                className={`flex-1 rounded-md border px-2.5 py-1.5 text-xs font-medium transition ${
                  reducedMotion
                    ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                    : "border-[var(--af-border)] bg-[var(--af-surface)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                Reduced
              </button>
            </div>
          </div>

          <div className="space-y-3 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-[var(--af-text)]">
              <GitBranch className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
              <span>GitHub Center Default Mode</span>
            </div>
            <p className="text-xs text-[var(--af-text-muted)]">
              Initial view for <span className="font-mono">/github</span>. Live mode still requires{" "}
              <span className="font-mono">AGENTFORGE_ALLOW_GITHUB_EGRESS=true</span>.
            </p>
            <div role="group" aria-label="GitHub Center default mode" className="flex gap-2">
              <button
                type="button"
                aria-pressed={githubDefaultMode === "demo"}
                onClick={() => {
                  setResetNotice(false);
                  setGitHubDefaultModePreference("demo");
                }}
                className={`flex-1 rounded-md border px-2.5 py-1.5 text-xs font-medium transition ${
                  githubDefaultMode === "demo"
                    ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                    : "border-[var(--af-border)] bg-[var(--af-surface)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                Demo Snapshot
              </button>
              <button
                type="button"
                aria-pressed={githubDefaultMode === "live"}
                onClick={() => {
                  setResetNotice(false);
                  setGitHubDefaultModePreference("live");
                }}
                className={`flex-1 rounded-md border px-2.5 py-1.5 text-xs font-medium transition ${
                  githubDefaultMode === "live"
                    ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                    : "border-[var(--af-border)] bg-[var(--af-surface)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                Live API
              </button>
            </div>
          </div>
        </div>

        <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
          Keys: {THEME_STORAGE_KEY}, {MOTION_STORAGE_KEY}, {GITHUB_MODE_STORAGE_KEY}
        </p>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="space-y-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-[var(--af-text)]">
              API &amp; Web Runtime Diagnostics
            </h2>
          </div>

          <dl className="divide-y divide-[var(--af-border)] text-xs">
            <div className="flex items-center justify-between gap-2 py-2.5">
              <dt className="text-[var(--af-text-muted)]">Frontend API Base URL</dt>
              <dd className="font-mono text-[var(--af-text)]">{publicEnv.apiBaseUrl}</dd>
            </div>
            <div className="flex items-center justify-between gap-2 py-2.5">
              <dt className="text-[var(--af-text-muted)]">Frontend Demo Flag</dt>
              <dd>
                <BoolPill enabled={publicEnv.demoMode} onLabel="DEMO" offLabel="LOCAL-FIRST" />
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2 py-2.5">
              <dt className="text-[var(--af-text-muted)]">API Readiness (/health/ready)</dt>
              <dd className="font-mono text-[var(--af-text)]">
                {readinessQuery.isLoading || !readiness || readiness.state === "checking"
                  ? "checking..."
                  : readiness.state === "ready"
                    ? `ready • v${readiness.payload.version} • db=${readiness.payload.checks.database}`
                    : readiness.state === "not_ready"
                      ? `not_ready • db=${readiness.payload.checks.database}`
                      : `offline (${readiness.reason})`}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2 py-2.5">
              <dt className="text-[var(--af-text-muted)]">Default Local Model</dt>
              <dd className="font-mono text-[var(--af-text)]">
                {system && system.state === "ok"
                  ? system.payload.lm_studio_default_model
                  : system && system.state === "offline"
                    ? `offline (${system.reason})`
                    : "checking..."}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2 py-2.5">
              <dt className="text-[var(--af-text-muted)]">Database Password</dt>
              <dd>
                {system && system.state === "ok" ? (
                  <BoolPill
                    enabled={system.payload.database_password_configured}
                    onLabel="CONFIGURED"
                    offLabel="UNSET"
                  />
                ) : (
                  <span className="font-mono text-[var(--af-text-muted)]">unavailable</span>
                )}
              </dd>
            </div>
          </dl>

          {system && system.state === "ok" ? (
            <div className="space-y-2 border-t border-[var(--af-border)] pt-3 text-xs">
              <p className="font-medium text-[var(--af-text-muted)]">
                Provider Key Presence (Boolean Only)
              </p>
              <div className="flex flex-wrap gap-2">
                {Object.entries(system.payload.providers_configured).map(([name, configured]) => (
                  <span key={name} className="inline-flex items-center gap-1.5">
                    <span className="font-mono text-[11px] text-[var(--af-text)]">{name}:</span>
                    <BoolPill enabled={configured} onLabel="SET" offLabel="UNSET" />
                  </span>
                ))}
              </div>
            </div>
          ) : null}
        </section>

        <section className="space-y-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-[var(--af-text)]">
              Security &amp; Egress Posture (Read-Only)
            </h2>
          </div>

          {securityQuery.isLoading ? (
            <p className="text-xs text-[var(--af-text-muted)]">Loading runtime security flags...</p>
          ) : securityQuery.isError || !security ? (
            <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-[var(--af-text)]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
              <span>
                Security overview endpoint is currently unreachable. Local UI preferences remain
                fully functional.
              </span>
            </div>
          ) : (
            <dl className="divide-y divide-[var(--af-border)] text-xs">
              <div className="flex items-center justify-between gap-2 py-2.5">
                <dt className="text-[var(--af-text-muted)]">Deployment Profile</dt>
                <dd className="font-mono text-[var(--af-text)]">
                  {security.config.deployment_profile} ({security.config.environment})
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-2.5">
                <dt className="text-[var(--af-text-muted)]">Session &amp; RBAC Enforcement</dt>
                <dd>
                  <BoolPill
                    enabled={security.config.auth_required}
                    onLabel="REQUIRED"
                    offLabel="LOCAL BYPASS"
                  />
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-2.5">
                <dt className="text-[var(--af-text-muted)]">Outbound Secret Guard</dt>
                <dd>
                  <BoolPill
                    enabled={security.config.outbound_secret_guard}
                    onLabel="ENABLED"
                    offLabel="DISABLED"
                  />
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-2.5">
                <dt className="text-[var(--af-text-muted)]">Cloud LLM Egress</dt>
                <dd className="font-mono text-[var(--af-text)]">
                  {security.config.cloud_egress_allowed ? "ENABLED" : "OFF"}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-2.5">
                <dt className="text-[var(--af-text-muted)]">GitHub Live Egress (Read-Only)</dt>
                <dd className="font-mono text-[var(--af-text)]">
                  {security.config.github_egress_allowed ? "READ-ONLY" : "OFF"} •{" "}
                  {security.config.github_repo}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 py-2.5">
                <dt className="text-[var(--af-text-muted)]">GitHub PAT Presence</dt>
                <dd>
                  <BoolPill
                    enabled={security.config.github_token_configured}
                    onLabel="SET"
                    offLabel="UNSET"
                  />
                </dd>
              </div>
            </dl>
          )}
        </section>
      </div>

      <section className="flex flex-wrap items-start gap-3 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 text-xs">
        <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2 font-semibold text-[var(--af-text)]">
            <Server className="h-3.5 w-3.5 text-[var(--af-text-muted)]" aria-hidden="true" />
            <span>Server-Side Configuration Boundary</span>
          </div>
          <p className="max-w-3xl text-[var(--af-text-muted)]">
            Editing <span className="font-mono">.env</span>, API keys, GitHub PATs, database
            passwords, or egress gates from the browser is intentionally disabled. Update local{" "}
            <span className="font-mono">.env</span> (<span className="font-mono">chmod 600</span>)
            and restart <span className="font-mono">make api-dev</span> to apply runtime changes.
          </p>
        </div>
      </section>

      <footer className="flex flex-wrap items-center gap-3 text-xs text-[var(--af-text-muted)]">
        <Link href="/security" className="text-[var(--af-blue-text)] hover:underline">
          Security Center
        </Link>
        <Link href="/github" className="text-[var(--af-blue-text)] hover:underline">
          GitHub Center
        </Link>
        <Link href="/login" className="text-[var(--af-blue-text)] hover:underline">
          Access &amp; Session
        </Link>
        <Link href="/models" className="text-[var(--af-blue-text)] hover:underline">
          Model Gateway
        </Link>
        <Link href="/journey" className="text-[var(--af-blue-text)] hover:underline">
          Developer Journey
        </Link>
      </footer>
    </div>
  );
}
