"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import {
  CircleCheck,
  Cpu,
  List,
  Lock,
  PlugZap,
  RefreshCw,
  Send,
  ShieldAlert,
} from "lucide-react";
import { type FormEvent, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  GatewayApiError,
  fetchProviderModels,
  fetchProviders,
  generateCompletion,
  testProviderConnection,
} from "@/shared/lib/models-client";
import { Badge } from "@/shared/ui/badge";

function formatError(error: unknown): string {
  if (error instanceof GatewayApiError) {
    return `${error.code} (${error.status}): ${error.message}`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Request failed.";
}

export function ModelGateway() {
  const [selectedSlug, setSelectedSlug] = useState("demo");
  const [prompt, setPrompt] = useState("Summarize the AgentForge security invariants.");
  const [maxTokens, setMaxTokens] = useState(256);

  const providersQuery = useQuery({
    queryKey: ["gateway", "providers"],
    queryFn: ({ signal }) => fetchProviders(publicEnv.apiBaseUrl, signal),
  });

  const testMutation = useMutation({
    mutationFn: (slug: string) => testProviderConnection(publicEnv.apiBaseUrl, slug),
  });

  const modelsMutation = useMutation({
    mutationFn: (slug: string) => fetchProviderModels(publicEnv.apiBaseUrl, slug),
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      generateCompletion(publicEnv.apiBaseUrl, {
        provider_slug: selectedSlug,
        prompt: prompt.trim(),
        max_tokens: maxTokens,
        temperature: 0.2,
      }),
  });

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!prompt.trim()) {
      return;
    }
    generateMutation.mutate();
  };

  const providers = providersQuery.data?.providers ?? [];

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="blue">Mission 009</Badge>
            <Badge variant="cyan">ADR-0006</Badge>
            {providersQuery.data ? (
              <Badge variant={providersQuery.data.cloud_egress_allowed ? "rose" : "emerald"}>
                {providersQuery.data.cloud_egress_allowed
                  ? "Cloud Egress: ENABLED"
                  : "Cloud Egress: BLOCKED"}
              </Badge>
            ) : null}
          </div>
          <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight">
            <Cpu className="h-6 w-6 text-[var(--af-blue-text)]" aria-hidden="true" />
            Model Gateway
          </h1>
          <p className="max-w-3xl text-sm leading-6 text-[var(--af-text-muted)]">
            Unified local-first provider routing with SSRF protection, allowlisted API key env
            lookup, fail-closed cloud egress enforcement, and redacted usage auditing.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void providersQuery.refetch()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Refresh Providers
        </button>
      </header>

      {providersQuery.isError ? (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-xs text-[var(--af-text)]"
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
          <div>
            <p className="font-semibold">Model Gateway API is currently unreachable</p>
            <p className="mt-0.5 text-[var(--af-text-muted)]">
              Start FastAPI with <span className="font-mono">make api-dev</span> and open{" "}
              <span className="font-mono">http://localhost:3000</span> ({formatError(providersQuery.error)}).
            </p>
          </div>
        </div>
      ) : null}

      <section aria-label="Registered providers" className="grid gap-4 md:grid-cols-3">
        {providers.map((provider) => {
          const isSelected = provider.slug === selectedSlug;
          return (
            <article
              key={provider.slug}
              className={`flex flex-col gap-3 rounded-2xl border p-4 transition-colors ${
                isSelected
                  ? "border-[var(--af-blue)] bg-[var(--af-blue)]/8"
                  : "border-[var(--af-border)] bg-[var(--af-surface)]"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold tracking-tight">{provider.display_name}</h2>
                  <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                    {provider.default_model}
                  </p>
                </div>
                {provider.is_demo ? (
                  <Badge variant="amber">DEMO</Badge>
                ) : provider.is_local ? (
                  <Badge variant="cyan">Local</Badge>
                ) : (
                  <Badge variant="rose">Cloud</Badge>
                )}
              </div>

              <div className="flex flex-wrap gap-1.5">
                {provider.egress_blocked ? (
                  <Badge variant="rose">
                    <Lock className="h-3 w-3" aria-hidden="true" />
                    Egress blocked
                  </Badge>
                ) : null}
                {provider.api_key_env_var ? (
                  <Badge variant={provider.key_configured ? "emerald" : "neutral"}>
                    {provider.api_key_env_var}: {provider.key_configured ? "set" : "unset"}
                  </Badge>
                ) : (
                  <Badge variant="emerald">No API key</Badge>
                )}
              </div>

              <div className="mt-auto flex flex-wrap gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedSlug(provider.slug)}
                  aria-pressed={isSelected}
                  className="rounded-md bg-[var(--af-blue)] px-2.5 py-1.5 text-xs font-medium text-white hover:opacity-90 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  {isSelected ? "Selected" : "Select"}
                </button>
                <button
                  type="button"
                  onClick={() => testMutation.mutate(provider.slug)}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2.5 py-1.5 text-xs font-medium hover:border-[var(--af-blue)]/50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  <PlugZap className="h-3 w-3" aria-hidden="true" />
                  Test
                </button>
                <button
                  type="button"
                  onClick={() => modelsMutation.mutate(provider.slug)}
                  className="inline-flex items-center gap-1 rounded-md border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-2.5 py-1.5 text-xs font-medium hover:border-[var(--af-blue)]/50 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                >
                  <List className="h-3 w-3" aria-hidden="true" />
                  Models
                </button>
              </div>
            </article>
          );
        })}
      </section>

      {testMutation.isSuccess ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] px-4 py-3 text-xs">
          <span className="flex items-center gap-2">
            <CircleCheck className="h-4 w-4 text-emerald-500" aria-hidden="true" />
            <strong>{testMutation.data.provider_slug}</strong>: {testMutation.data.message}
          </span>
          <span className="font-mono text-[var(--af-text-muted)]">
            status={testMutation.data.status} · {testMutation.data.latency_ms}ms · audit=
            {testMutation.data.audit_persisted ? "db" : "log"}
          </span>
        </div>
      ) : null}

      {testMutation.isError ? (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs"
        >
          {formatError(testMutation.error)}
        </div>
      ) : null}

      {modelsMutation.isSuccess ? (
        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4 text-xs">
          <p className="mb-2 font-semibold">
            Discovered models for <span className="font-mono">{modelsMutation.data.provider_slug}</span>
          </p>
          <div className="flex flex-wrap gap-2">
            {modelsMutation.data.models.map((m) => (
              <Badge key={m.id} variant="neutral">
                <span className="font-mono">{m.id}</span>
              </Badge>
            ))}
          </div>
        </div>
      ) : null}

      {modelsMutation.isError ? (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs"
        >
          {formatError(modelsMutation.error)}
        </div>
      ) : null}

      <section
        aria-label="Gateway completion playground"
        className="rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
      >
        <h2 className="text-sm font-semibold tracking-tight">
          Gateway Playground — Provider: <span className="font-mono">{selectedSlug}</span>
        </h2>
        <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3">
          <label className="flex flex-col gap-1.5 text-xs font-medium text-[var(--af-text-muted)]">
            Prompt
            <textarea
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              rows={3}
              required
              maxLength={16000}
              className="rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-2 text-sm text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            />
          </label>

          <div className="flex flex-wrap items-end justify-between gap-3">
            <label className="flex flex-col gap-1 text-xs font-medium text-[var(--af-text-muted)]">
              Max tokens (1–4096)
              <input
                type="number"
                min={1}
                max={4096}
                value={maxTokens}
                onChange={(event) => setMaxTokens(Number(event.target.value) || 256)}
                className="w-32 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
              />
            </label>

            <button
              type="submit"
              disabled={generateMutation.isPending || !prompt.trim()}
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--af-blue)] px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
              {generateMutation.isPending ? "Generating..." : "Generate"}
            </button>
          </div>
        </form>

        {generateMutation.isError ? (
          <div
            role="alert"
            className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs"
          >
            {formatError(generateMutation.error)}
          </div>
        ) : null}

        {generateMutation.isSuccess ? (
          <div className="mt-4 flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={generateMutation.data.is_demo ? "amber" : "emerald"}>
                  {generateMutation.data.is_demo ? "DEMO OUTPUT" : "LIVE OUTPUT"}
                </Badge>
                <span className="font-mono text-xs text-[var(--af-text-muted)]">
                  {generateMutation.data.model}
                </span>
              </div>
              <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                tokens={generateMutation.data.usage.total_tokens} ·{" "}
                {generateMutation.data.latency_ms}ms · audit=
                {generateMutation.data.audit_persisted ? "persisted" : "log-only"}
              </span>
            </div>
            <p className="whitespace-pre-wrap text-sm leading-6 text-[var(--af-text)]">
              {generateMutation.data.content}
            </p>
          </div>
        ) : null}
      </section>
    </div>
  );
}
