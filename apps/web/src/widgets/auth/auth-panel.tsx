"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Lock, LogOut, ShieldCheck, ShieldAlert } from "lucide-react";
import { type FormEvent, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  AuthApiError,
  fetchAuthMe,
  loginUser,
  logoutAllSessions,
  logoutUser,
} from "@/shared/lib/auth-client";
import { Badge, type BadgeVariant } from "@/shared/ui/badge";

function roleBadgeVariant(role: string): BadgeVariant {
  switch (role) {
    case "admin":
      return "amber";
    case "operator":
      return "cyan";
    default:
      return "neutral";
  }
}

function formatAuthError(error: unknown): string {
  if (error instanceof AuthApiError) {
    return `${error.code} (HTTP ${error.status}): ${error.message}`;
  }
  return `Authentication API is unreachable at ${publicEnv.apiBaseUrl}. Ensure Docker MySQL 8.4 is healthy and run make api-dev.`;
}

export function AuthPanel() {
  const queryClient = useQueryClient();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  const authQuery = useQuery({
    queryKey: ["auth-me"],
    queryFn: ({ signal }) => fetchAuthMe(publicEnv.apiBaseUrl, signal),
    retry: false,
  });

  const loginMutation = useMutation({
    mutationFn: (creds: { username: string; password: string }) =>
      loginUser(publicEnv.apiBaseUrl, creds),
    onSuccess: (data) => {
      setPassword("");
      setFeedback(`Signed in as ${data.user.username} (${data.user.role}).`);
      void queryClient.invalidateQueries({ queryKey: ["auth-me"] });
    },
    onError: () => {
      setPassword("");
      setFeedback(null);
    },
  });

  const logoutMutation = useMutation({
    mutationFn: () => logoutUser(publicEnv.apiBaseUrl),
    onSuccess: () => {
      setFeedback("Session revoked and cookie cleared.");
      void queryClient.invalidateQueries({ queryKey: ["auth-me"] });
    },
    onError: () => {
      setFeedback(null);
    },
  });

  const logoutAllMutation = useMutation({
    mutationFn: () => logoutAllSessions(publicEnv.apiBaseUrl),
    onSuccess: (count) => {
      setFeedback(`Revoked ${count} active session(s).`);
      void queryClient.invalidateQueries({ queryKey: ["auth-me"] });
    },
    onError: () => {
      setFeedback(null);
    },
  });

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleanedUser = username.trim();
    if (!cleanedUser || !password) {
      return;
    }
    loginMutation.mutate({ username: cleanedUser, password });
  };

  const me = authQuery.data;
  const activeError =
    loginMutation.error ?? logoutMutation.error ?? logoutAllMutation.error ?? authQuery.error;

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-5">
      <section className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={me?.deployment_profile === "cloud" ? "emerald" : "cyan"}>
            {me ? `PROFILE: ${me.deployment_profile.toUpperCase()}` : "PROFILE: UNKNOWN"}
          </Badge>
          <Badge variant={me?.auth_required ? "amber" : "neutral"}>
            {me?.auth_required ? "AUTH REQUIRED" : "LOCAL LOOPBACK"}
          </Badge>
          <Badge variant="blue">T-02 • Mission 018</Badge>
        </div>

        <div>
          <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight sm:text-3xl">
            <Lock className="h-6 w-6 text-[var(--af-cyan-text)]" aria-hidden="true" />
            Access &amp; Session
          </h1>
          <p className="mt-1.5 text-sm leading-6 text-[var(--af-text-muted)]">
            Manage your HttpOnly session cookie backed by MySQL 8.4 (SHA-256 session tokens, scrypt
            credentials, CSRF origin checks, and RBAC roles). Credentials are never stored in
            browser storage.
          </p>
        </div>

        {me ? (
          <dl className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
              <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
                Auth Mode
              </dt>
              <dd className="mt-1 font-mono text-sm font-semibold text-[var(--af-text)]">
                {me.auth_mode}
              </dd>
            </div>
            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
              <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
                Session Cookie
              </dt>
              <dd className="mt-1 font-mono text-sm font-semibold text-[var(--af-text)]">
                {me.cookie_secure ? "HttpOnly + Secure" : "HttpOnly (HTTP dev)"}
              </dd>
            </div>
            <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 p-3.5">
              <dt className="text-[11px] font-medium tracking-wider text-[var(--af-text-muted)] uppercase">
                Status
              </dt>
              <dd className="mt-1 font-mono text-sm font-semibold text-[var(--af-text)]">
                {me.authenticated && me.user ? `${me.user.username}` : "Not signed in"}
              </dd>
            </div>
          </dl>
        ) : null}
      </section>

      {feedback ? (
        <div
          role="status"
          className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-4 text-xs text-[var(--af-text)]"
        >
          {feedback}
        </div>
      ) : null}

      {activeError ? (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-[var(--af-text)]"
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
          <span>{formatAuthError(activeError)}</span>
        </div>
      ) : null}

      {me && !me.auth_required && !me.authenticated ? (
        <section className="rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5 text-xs leading-5 text-[var(--af-text-muted)]">
          <p className="font-semibold text-[var(--af-text)]">
            Local loopback convenience mode is active.
          </p>
          <p className="mt-1">
            Requests on <span className="font-mono">127.0.0.1</span> operate without requiring a
            cookie session. To enforce mandatory sign-in locally, bootstrap an admin account via{" "}
            <span className="font-mono">python -m agentforge_api.modules.auth.cli bootstrap-admin</span>{" "}
            and set <span className="font-mono">AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=true</span>.
          </p>
        </section>
      ) : null}

      {me?.authenticated && me.user ? (
        <section
          aria-label="Active authenticated session"
          className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-5 w-5 text-emerald-500" aria-hidden="true" />
              <div>
                <h2 className="text-sm font-semibold">{me.user.display_name}</h2>
                <p className="font-mono text-xs text-[var(--af-text-muted)]">@{me.user.username}</p>
              </div>
            </div>
            <Badge variant={roleBadgeVariant(me.user.role)}>{me.user.role}</Badge>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => logoutMutation.mutate()}
              disabled={logoutMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--af-blue)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              Sign out
            </button>
            <button
              type="button"
              onClick={() => logoutAllMutation.mutate()}
              disabled={logoutAllMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] px-3.5 py-2 text-xs font-medium text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              Revoke all sessions
            </button>
          </div>
        </section>
      ) : (
        <section
          aria-label="Sign in form"
          className="rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
        >
          <h2 className="flex items-center gap-2 text-sm font-semibold tracking-tight">
            <KeyRound className="h-4 w-4 text-[var(--af-blue-text)]" aria-hidden="true" />
            Sign in to AgentForge
          </h2>

          <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3">
            <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
              Username
              <input
                type="text"
                autoComplete="username"
                maxLength={64}
                required
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="owner"
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 font-mono text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs text-[var(--af-text-muted)]">
              Password
              <input
                type="password"
                autoComplete="current-password"
                maxLength={256}
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Minimum 12 characters"
                className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
              />
            </label>

            <button
              type="submit"
              disabled={loginMutation.isPending || !username.trim() || !password}
              className="mt-1 inline-flex w-fit items-center gap-1.5 rounded-lg bg-[var(--af-blue)] px-4 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              {loginMutation.isPending ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <p className="mt-4 text-[11px] leading-4 text-[var(--af-text-muted)]">
            Public self-signup is disabled. Accounts are provisioned by an administrator via the
            bootstrap CLI or <span className="font-mono">POST /api/v1/auth/users</span>.
          </p>
        </section>
      )}
    </div>
  );
}
