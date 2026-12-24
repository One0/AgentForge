import { Cpu } from "lucide-react";

import { Badge } from "@/shared/ui/badge";

const ADAPTER_PLAN = [
  {
    name: "DemoAdapter",
    locality: "Local / Zero Network",
    description: "Deterministic fixture responses clearly tagged as DEMO MODE for CI and onboarding.",
  },
  {
    name: "LMStudioAdapter",
    locality: "Local (127.0.0.1:1234/v1)",
    description: "OpenAI-compatible adapter targeting local models such as Bionic Flint 24B.",
  },
  {
    name: "Opt-in Cloud Adapter",
    locality: "External HTTPS (Gated)",
    description: "Blocked with 403 cloud_egress_denied unless AGENTFORGE_ALLOW_CLOUD_EGRESS=true.",
  },
];

export default function ModelGatewayPlanPage() {
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="blue">Mission 009</Badge>
        <Badge variant="cyan">ADR-0006</Badge>
      </div>
      <header className="flex flex-col gap-2">
        <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight">
          <Cpu className="h-6 w-6 text-[var(--af-blue-text)]" aria-hidden="true" />
          Model Gateway (Planned)
        </h1>
        <p className="max-w-2xl text-sm leading-6 text-[var(--af-text-muted)]">
          Unified Provider Adapter interface with fail-closed cloud egress checks, SSRF validation,
          allowlisted environment variable lookups, and redacted usage auditing. Live adapter calls
          are scheduled for Mission 009.
        </p>
      </header>
      <div className="grid gap-4 md:grid-cols-3">
        {ADAPTER_PLAN.map((adapter) => (
          <article
            key={adapter.name}
            className="flex flex-col gap-2 rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4"
          >
            <h2 className="font-mono text-sm font-semibold">{adapter.name}</h2>
            <Badge variant="neutral">{adapter.locality}</Badge>
            <p className="text-xs leading-5 text-[var(--af-text-muted)]">{adapter.description}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
