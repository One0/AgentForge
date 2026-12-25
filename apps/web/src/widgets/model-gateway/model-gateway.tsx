"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  CircleCheck,
  Cpu,
  Database,
  Gauge,
  List,
  Lock,
  PlugZap,
  RefreshCw,
  Send,
  ShieldAlert,
} from "lucide-react";
import Link from "next/link";
import { type FormEvent, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import {
  type BudgetStatusResponse,
  type GeneratePayload,
  GatewayApiError,
  fetchBudgetStatus,
  fetchProviderModels,
  fetchProviders,
  generateCompletion,
  testProviderConnection,
} from "@/shared/lib/models-client";
import { Badge, type BadgeVariant } from "@/shared/ui/badge";

const INT_FORMATTER = new Intl.NumberFormat("en-US");

function formatInt(value: number): string {
  return INT_FORMATTER.format(value);
}

function formatUsd(value: number): string {
  if (!Number.isFinite(value) || value <= 0) {
    return "$0.00";
  }
  if (value < 0.01) {
    return `$${value.toFixed(6).replace(/0+$/, "").replace(/\.$/, "")}`;
  }
  return `$${value.toFixed(2)}`;
}

function progressPercent(used: number, limit: number): number {
  if (limit <= 0) {
    return 0;
  }
  return Math.min(100, Math.max(0, Math.round((used / limit) * 100)));
}

function formatError(error: unknown): string {
  if (error instanceof GatewayApiError) {
    return `${error.code} (${error.status}): ${error.message}`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Request failed.";
}

function budgetSourceMeta(source: BudgetStatusResponse["source"]): {
  variant: BadgeVariant;
  label: string;
} {
  switch (source) {
    case "mysql_audit_logs":
      return { variant: "emerald", label: "MySQL audit_logs" };
    case "unavailable_db_unconfigured":
      return { variant: "amber", label: "DB unconfigured" };
    case "unavailable_db_error":
      return { variant: "rose", label: "DB unavailable" };
  }
}

function barColorClass(percent: number): string {
  if (percent >= 90) {
    return "bg-rose-500";
  }
  if (percent >= 70) {
    return "bg-amber-500";
  }
  return "bg-[var(--af-blue)]";
}

function errorActionHint(error: unknown): string | null {
  if (!(error instanceof GatewayApiError)) {
    return null;
  }
  if (error.status === 401) {
    return "Your session is required or expired.";
  }
  if (error.status === 429) {
    return "Budget or token cap reached. Adjust limits or select a local/demo provider.";
  }
  if (error.code === "outbound_secret_detected") {
    return "Remove sensitive credentials or .env assignments before sending to a cloud provider.";
  }
  return null;
}

export function ModelGateway() {
  const queryClient = useQueryClient();
  const [selectedSlug, setSelectedSlug] = useState("demo");
  const [prompt, setPrompt] = useState("Summarize the AgentForge security invariants.");
  const [maxTokens, setMaxTokens] = useState(256);
  const [fallbackProviders, setFallbackProviders] = useState<string[]>([]);
  const [maxCostUsd, setMaxCostUsd] = useState("");
  const [formValidationError, setFormValidationError] = useState<string | null>(null);

  const providersQuery = useQuery({
    queryKey: ["gateway", "providers"],
    queryFn: ({ signal }) => fetchProviders(publicEnv.apiBaseUrl, signal),
  });

  const budgetQuery = useQuery({
    queryKey: ["gateway", "budget-status"],
    queryFn: ({ signal }) => fetchBudgetStatus(publicEnv.apiBaseUrl, signal),
    retry: false,
  });

  const testMutation = useMutation({
    mutationFn: (slug: string) => testProviderConnection(publicEnv.apiBaseUrl, slug),
  });

  const modelsMutation = useMutation({
    mutationFn: (slug: string) => fetchProviderModels(publicEnv.apiBaseUrl, slug),
  });

  const generateMutation = useMutation({
    mutationFn: (payload: GeneratePayload) =>
      generateCompletion(publicEnv.apiBaseUrl, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["gateway", "budget-status"] });
    },
  });

  const providers = providersQuery.data?.providers ?? [];
  const selectedProvider = providers.find((provider) => provider.slug === selectedSlug) ?? null;
  const isCloudSelected = selectedProvider !== null && !selectedProvider.is_local;
  const eligibleFallbacks = isCloudSelected
    ? providers.filter(
        (provider) =>
          !provider.is_local && !provider.is_demo && provider.slug !== selectedSlug,
      )
    : [];
  const activeFallbacks = isCloudSelected
    ? fallbackProviders.filter((slug) =>
        eligibleFallbacks.some((candidate) => candidate.slug === slug),
      )
    : [];

  const handleSelectProvider = (slug: string) => {
    setSelectedSlug(slug);
    setFallbackProviders((prev) => prev.filter((item) => item !== slug));
    setFormValidationError(null);
  };

  const handleToggleFallback = (slug: string) => {
    setFallbackProviders((prev) => {
      if (prev.includes(slug)) {
        return prev.filter((item) => item !== slug);
      }
      if (prev.length >= 3) {
        return prev;
      }
      return [...prev, slug];
    });
  };

  const handleRefreshAll = () => {
    void providersQuery.refetch();
    void budgetQuery.refetch();
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleanedPrompt = prompt.trim();
    if (!cleanedPrompt) {
      return;
    }

    const payload: GeneratePayload = {
      provider_slug: selectedSlug,
      prompt: cleanedPrompt,
      max_tokens: maxTokens,
      temperature: 0.2,
    };

    if (isCloudSelected) {
      if (activeFallbacks.length > 0) {
        payload.fallback_providers = activeFallbacks;
      }
      const trimmedCap = maxCostUsd.trim();
      if (trimmedCap) {
        const numericCap = Number(trimmedCap);
        if (!Number.isFinite(numericCap) || numericCap <= 0 || numericCap > 100) {
          setFormValidationError(
            "Max estimated cost per request must be between 0.0001 and 100 USD.",
          );
          return;
        }
        payload.max_estimated_cost_usd = numericCap;
      }
    }

    setFormValidationError(null);
    generateMutation.mutate(payload);
  };

  const budget = budgetQuery.data;
  const tokenPercent = budget
    ? progressPercent(budget.tokens_used, budget.daily_token_limit)
    : 0;
  const costPercent = budget
    ? progressPercent(budget.estimated_cost_usd, budget.daily_budget_usd)
    : 0;
  const sourceBadge = budget ? budgetSourceMeta(budget.source) : null;
  const generateHint = generateMutation.isError
    ? errorActionHint(generateMutation.error)
    : null;

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="blue">Mission 019</Badge>
            <Badge variant="cyan">ADR-0006 • ADR-0007</Badge>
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
            Unified Cloud-First and local-capable provider routing (OpenAI, Anthropic, Google
            Gemini, LM Studio, and Demo Mode) with SSRF protection, outbound secret scanning,
            fail-closed spend budgets, and redacted usage auditing.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRefreshAll}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] hover:bg-[var(--af-surface-muted)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${
              providersQuery.isFetching || budgetQuery.isFetching ? "animate-spin" : ""
            }`}
            aria-hidden="true"
          />
          Refresh Gateway
        </button>
      </header>

      <section
        aria-label="Daily cloud budget status"
        className="flex flex-col gap-4 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5"
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex flex-col gap-1">
            <h2 className="flex items-center gap-2 text-sm font-semibold tracking-tight">
              <Gauge className="h-4 w-4 text-[var(--af-cyan-text)]" aria-hidden="true" />
              Daily Cloud Budget (UTC)
            </h2>
            <p className="text-xs text-[var(--af-text-muted)]">
              Fail-closed spend and token guardrails applied before outbound cloud model calls.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {budget ? (
              <>
                <Badge variant="neutral">
                  <span className="font-mono">{budget.date_utc}</span>
                </Badge>
                {sourceBadge ? (
                  <Badge variant={sourceBadge.variant}>
                    <Database className="h-3 w-3" aria-hidden="true" />
                    {sourceBadge.label}
                  </Badge>
                ) : null}
              </>
            ) : null}
          </div>
        </div>

        {budgetQuery.isError ? (
          <div
            role="status"
            className="rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-[var(--af-text)]"
          >
            Budget telemetry unavailable ({formatError(budgetQuery.error)}).
          </div>
        ) : budget ? (
          <>
            <div className="grid gap-4 md:grid-cols-2">
              <div className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/50 p-4">
                <div className="flex items-baseline justify-between gap-2 text-xs">
                  <span className="font-medium text-[var(--af-text-muted)]">Daily Tokens</span>
                  <span className="font-mono font-semibold text-[var(--af-text)]">
                    {formatInt(budget.tokens_used)} / {formatInt(budget.daily_token_limit)}
                  </span>
                </div>
                <div
                  role="progressbar"
                  aria-label="Daily token usage"
                  aria-valuemin={0}
                  aria-valuemax={budget.daily_token_limit}
                  aria-valuenow={budget.tokens_used}
                  className="h-2 w-full overflow-hidden rounded-full bg-[var(--af-bg)]"
                >
                  <div
                    className={`h-full rounded-full transition-all ${barColorClass(tokenPercent)}`}
                    style={{ width: `${tokenPercent}%` }}
                  />
                </div>
                <div className="flex items-center justify-between text-[11px] text-[var(--af-text-muted)]">
                  <span className="font-mono">{formatInt(budget.tokens_remaining)} remaining</span>
                  <span className="font-mono">{tokenPercent}% used</span>
                </div>
              </div>

              <div className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/50 p-4">
                <div className="flex items-baseline justify-between gap-2 text-xs">
                  <span className="font-medium text-[var(--af-text-muted)]">
                    Estimated Spend (USD)
                  </span>
                  <span className="font-mono font-semibold text-[var(--af-text)]">
                    {formatUsd(budget.estimated_cost_usd)} / {formatUsd(budget.daily_budget_usd)}
                  </span>
                </div>
                <div
                  role="progressbar"
                  aria-label="Daily estimated cloud spend"
                  aria-valuemin={0}
                  aria-valuemax={budget.daily_budget_usd}
                  aria-valuenow={budget.estimated_cost_usd}
                  className="h-2 w-full overflow-hidden rounded-full bg-[var(--af-bg)]"
                >
                  <div
                    className={`h-full rounded-full transition-all ${barColorClass(costPercent)}`}
                    style={{ width: `${costPercent}%` }}
                  />
                </div>
                <div className="flex items-center justify-between text-[11px] text-[var(--af-text-muted)]">
                  <span className="font-mono">
                    {formatUsd(budget.budget_remaining_usd)} remaining
                  </span>
                  <span className="font-mono">{costPercent}% used</span>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 text-[11px] text-[var(--af-text-muted)]">
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                <span>
                  Cloud calls today:{" "}
                  <strong className="font-mono text-[var(--af-text)]">
                    {formatInt(budget.request_count)}
                  </strong>
                </span>
                <span>
                  Default fallback chain:{" "}
                  <strong className="font-mono text-[var(--af-text)]">
                    {budget.cloud_fallback_providers.length > 0
                      ? budget.cloud_fallback_providers.join(" -> ")
                      : "disabled (opt-in)"}
                  </strong>
                </span>
                <span>
                  Persistence:{" "}
                  <strong className="font-mono text-[var(--af-text)]">
                    {budget.persistent ? "persistent" : "non-persistent"}
                  </strong>
                </span>
              </div>
              <p className="max-w-xl leading-4">{budget.pricing_note}</p>
            </div>
          </>
        ) : (
          <p className="text-xs text-[var(--af-text-muted)]">Loading daily cloud budget...</p>
        )}
      </section>

      {providersQuery.isError ? (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-xs text-[var(--af-text)]"
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
          <div>
            <p className="font-semibold">Model Gateway API is currently unreachable</p>
            <p className="mt-0.5 text-[var(--af-text-muted)]">
              Start FastAPI with <span className="font-mono">make api-dev</span> and confirm local
              CORS allows your browser origin ({formatError(providersQuery.error)}).
            </p>
          </div>
        </div>
      ) : null}

      <section
        aria-label="Registered providers"
        className="grid gap-4 md:grid-cols-2 lg:grid-cols-3"
      >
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
                  onClick={() => handleSelectProvider(provider.slug)}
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
            Discovered models for{" "}
            <span className="font-mono">{modelsMutation.data.provider_slug}</span>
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
        <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-4">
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

          {isCloudSelected ? (
            <div className="grid gap-4 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface-muted)]/40 p-4 md:grid-cols-2">
              <fieldset className="flex flex-col gap-2">
                <legend className="text-xs font-medium text-[var(--af-text-muted)]">
                  Fallback Cloud Chain (transient errors only)
                </legend>
                {eligibleFallbacks.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {eligibleFallbacks.map((candidate) => {
                      const orderIndex = activeFallbacks.indexOf(candidate.slug);
                      const checked = orderIndex !== -1;
                      return (
                        <label
                          key={candidate.slug}
                          className={`inline-flex cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs transition-colors ${
                            checked
                              ? "border-[var(--af-blue)] bg-[var(--af-blue)]/12 text-[var(--af-text)]"
                              : "border-[var(--af-border)] bg-[var(--af-bg)] text-[var(--af-text-muted)]"
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() => handleToggleFallback(candidate.slug)}
                            aria-label={`Fallback to ${candidate.slug}`}
                            className="h-3.5 w-3.5 accent-[var(--af-blue)]"
                          />
                          <span className="font-mono">
                            {checked ? `${orderIndex + 1}. ` : ""}
                            {candidate.slug}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                ) : (
                  <p className="text-[11px] text-[var(--af-text-muted)]">
                    No other cloud adapters registered for fallback.
                  </p>
                )}
                <p className="text-[11px] text-[var(--af-text-muted)]">
                  {activeFallbacks.length > 0
                    ? `Active route: ${selectedSlug} -> ${activeFallbacks.join(" -> ")}`
                    : budget && budget.cloud_fallback_providers.length > 0
                      ? `Using server default: ${budget.cloud_fallback_providers.join(" -> ")}`
                      : "Leave unchecked to stay pinned to the selected provider."}
                </p>
              </fieldset>

              <label className="flex flex-col gap-1 text-xs font-medium text-[var(--af-text-muted)]">
                Max cost per request (USD, optional)
                <input
                  type="number"
                  min="0.0001"
                  max="100"
                  step="any"
                  value={maxCostUsd}
                  onChange={(event) => {
                    setMaxCostUsd(event.target.value);
                    setFormValidationError(null);
                  }}
                  placeholder="e.g. 0.05"
                  className="w-40 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] px-3 py-1.5 font-mono text-xs text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
                />
                <span className="text-[11px] font-normal text-[var(--af-text-muted)]">
                  Enforced fail-closed before invoking the cloud endpoint (429 if exceeded).
                </span>
              </label>
            </div>
          ) : (
            <p className="text-[11px] text-[var(--af-text-muted)]">
              Cloud fallback chains and per-request USD caps apply only when a cloud provider is
              selected.
            </p>
          )}

          {formValidationError ? (
            <div
              role="alert"
              className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs"
            >
              {formValidationError}
            </div>
          ) : null}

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
            className="mt-4 flex flex-col gap-1 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs"
          >
            <span>{formatError(generateMutation.error)}</span>
            {generateHint ? (
              <span className="text-[var(--af-text-muted)]">
                {generateHint}{" "}
                {generateMutation.error instanceof GatewayApiError &&
                generateMutation.error.status === 401 ? (
                  <Link href="/login" className="underline hover:text-[var(--af-text)]">
                    Sign in
                  </Link>
                ) : null}
              </span>
            ) : null}
          </div>
        ) : null}

        {generateMutation.isSuccess ? (
          <div className="mt-4 flex flex-col gap-3 rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={generateMutation.data.is_demo ? "amber" : "emerald"}>
                  {generateMutation.data.is_demo ? "DEMO OUTPUT" : "LIVE OUTPUT"}
                </Badge>
                <span className="font-mono text-xs text-[var(--af-text-muted)]">
                  {generateMutation.data.provider_slug} / {generateMutation.data.model}
                </span>
                {generateMutation.data.routed_from ? (
                  <Badge variant="amber">
                    <span className="inline-flex items-center gap-1 font-mono">
                      {generateMutation.data.routed_from}
                      <ArrowRight className="h-3 w-3" aria-hidden="true" />
                      {generateMutation.data.provider_slug}
                    </span>
                  </Badge>
                ) : null}
              </div>
              <span className="font-mono text-[11px] text-[var(--af-text-muted)]">
                tokens={generateMutation.data.usage.total_tokens} ·{" "}
                {generateMutation.data.latency_ms}ms · audit=
                {generateMutation.data.audit_persisted ? "persisted" : "log-only"}
              </span>
            </div>

            <dl className="grid gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-[11px] sm:grid-cols-3">
              <div className="flex items-center justify-between gap-2 sm:flex-col sm:items-start sm:gap-0.5">
                <dt className="text-[var(--af-text-muted)]">Estimated Cost</dt>
                <dd className="font-mono font-semibold text-[var(--af-text)]">
                  {formatUsd(generateMutation.data.estimated_cost_usd)}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 sm:flex-col sm:items-start sm:gap-0.5">
                <dt className="text-[var(--af-text-muted)]">Pricing Source</dt>
                <dd className="font-mono text-[var(--af-text)]">
                  {generateMutation.data.pricing_source}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2 sm:flex-col sm:items-start sm:gap-0.5">
                <dt className="text-[var(--af-text-muted)]">Routing</dt>
                <dd className="font-mono text-[var(--af-text)]">
                  attempt={generateMutation.data.routing_attempt}
                  {generateMutation.data.fallback_reason
                    ? ` · reason=${generateMutation.data.fallback_reason}`
                    : ""}
                </dd>
              </div>
            </dl>

            <p className="whitespace-pre-wrap text-sm leading-6 text-[var(--af-text)]">
              {generateMutation.data.content}
            </p>
          </div>
        ) : null}
      </section>
    </div>
  );
}
