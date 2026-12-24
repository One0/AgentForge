import { ArrowRight, Bot, Cpu, Database, Lock, ShieldCheck } from "lucide-react";
import Link from "next/link";

import { Badge } from "@/shared/ui/badge";

const FOUNDATION_CARDS = [
  {
    title: "Backend API Core",
    value: "Implemented",
    detail: "FastAPI, Pydantic v2, secret redaction, JSON logging, /health & /health/ready",
    badge: "Mission 004",
    variant: "emerald" as const,
    icon: ShieldCheck,
  },
  {
    title: "Persistence Layer",
    value: "MySQL 8.4",
    detail: "SQLAlchemy 2 + Alembic revision 0001 (providers & redacted audit_logs)",
    badge: "Mission 005",
    variant: "cyan" as const,
    icon: Database,
  },
  {
    title: "Architecture & STRIDE",
    value: "ADR-0006",
    detail: "C4 Context/Container, target ERD, ProviderAdapter contract & T-01..T-13",
    badge: "Mission 006",
    variant: "blue" as const,
    icon: Lock,
  },
  {
    title: "Web Foundation",
    value: "DESIGN V2",
    detail: "Next.js App Router, strict TypeScript, Dark/Light & Reduced Motion shell",
    badge: "Mission 007",
    variant: "amber" as const,
    icon: Cpu,
  },
];

export default function CommandCenterFoundationPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-sm">
        <div className="flex flex-wrap items-center gap-2.5">
          <Badge variant="amber">DEMO MODE</Badge>
          <span className="font-medium text-[var(--af-text)]">
            No API key required — local-first shell active.
          </span>
        </div>
        <span className="font-mono text-xs text-[var(--af-text-muted)]">
          Interactive pipeline arrives in Mission 008
        </span>
      </div>

      <section className="flex flex-col gap-3 rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] p-6">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="blue">v0.1.0 — Genesis</Badge>
          <Badge variant="cyan">Apache-2.0</Badge>
        </div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          Command Center Foundation
        </h1>
        <p className="max-w-3xl text-sm leading-6 text-[var(--af-text-muted)]">
          AgentForge pairs local-first AI agent orchestration with explicit Human Approval Gates,
          secret redaction, and strict engineering quality gates. This shell establishes the
          accepted <strong className="text-[var(--af-text)]">DESIGN V2</strong> workspace before
          Mission 008 introduces the interactive Demo Workflow pipeline and Context Inspector.
        </p>
        <div className="mt-1 flex flex-wrap gap-3">
          <Link
            href="/models"
            className="inline-flex items-center gap-2 rounded-lg bg-[var(--af-blue)] px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            <Cpu className="h-4 w-4" aria-hidden="true" />
            Model Gateway Plan
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
          <Link
            href="/agents"
            className="inline-flex items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-4 py-2 text-sm font-medium text-[var(--af-text)] transition-colors hover:border-[var(--af-blue)]/50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            <Bot className="h-4 w-4" aria-hidden="true" />
            Agent Studio Plan
          </Link>
        </div>
      </section>

      <section aria-label="Platform foundation status" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {FOUNDATION_CARDS.map((card) => {
          const Icon = card.icon;
          return (
            <article
              key={card.title}
              className="flex flex-col gap-3 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4"
            >
              <div className="flex items-center justify-between gap-2">
                <Icon className="h-4 w-4 text-[var(--af-blue-text)]" aria-hidden="true" />
                <Badge variant={card.variant}>{card.badge}</Badge>
              </div>
              <div>
                <p className="text-xs font-medium text-[var(--af-text-muted)]">{card.title}</p>
                <p className="mt-1 font-mono text-lg font-semibold tracking-tight">{card.value}</p>
              </div>
              <p className="text-xs leading-5 text-[var(--af-text-muted)]">{card.detail}</p>
            </article>
          );
        })}
      </section>

      <section className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-5">
        <h2 className="text-sm font-semibold tracking-tight">Security Defaults Enforced</h2>
        <ul className="mt-3 grid gap-2 text-xs text-[var(--af-text-muted)] sm:grid-cols-2">
          <li>• Loopback-only local binding defaults (`127.0.0.1`)</li>
          <li>• Cloud egress disabled unless explicitly opted in</li>
          <li>• No secrets stored in browser `NEXT_PUBLIC_*` variables</li>
          <li>• Security headers (`nosniff`, `DENY`, `no-referrer`, CSP) active</li>
        </ul>
      </section>
    </div>
  );
}
