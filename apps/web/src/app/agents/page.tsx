import { Bot, Lock } from "lucide-react";

import { Badge } from "@/shared/ui/badge";

export default function AgentStudioPlanPage() {
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="blue">Mission 010</Badge>
        <Badge variant="rose">
          <Lock className="h-3 w-3" aria-hidden="true" />
          shell:exec locked
        </Badge>
      </div>
      <header className="flex flex-col gap-2">
        <h1 className="flex items-center gap-2.5 text-2xl font-semibold tracking-tight">
          <Bot className="h-6 w-6 text-[var(--af-cyan-text)]" aria-hidden="true" />
          Agent Studio (Planned)
        </h1>
        <p className="max-w-2xl text-sm leading-6 text-[var(--af-text-muted)]">
          Configure least-privilege agent templates, versioned system prompts, hard token/time/step
          budgets, and dry-run previews backed by MySQL 8.4. Implementation begins after Model
          Gateway (Mission 009).
        </p>
      </header>
    </div>
  );
}
