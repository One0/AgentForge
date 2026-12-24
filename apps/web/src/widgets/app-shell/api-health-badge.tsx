"use client";

import { useQuery } from "@tanstack/react-query";

import { publicEnv } from "@/shared/config/env";
import { fetchApiHealth } from "@/shared/lib/api-health";

export function ApiHealthBadge() {
  const { data: health } = useQuery({
    queryKey: ["system", "health"],
    queryFn: ({ signal }) => fetchApiHealth(publicEnv.apiBaseUrl, signal),
  });

  if (health?.state === "online") {
    return (
      <span
        className="inline-flex items-center gap-1.5 font-mono text-xs text-emerald-600 dark:text-emerald-300"
        title={`Connected to ${publicEnv.apiBaseUrl}/health (v${health.payload.version})`}
      >
        <span className="h-2 w-2 rounded-full bg-emerald-500" aria-hidden="true" />
        API: online (v{health.payload.version})
      </span>
    );
  }

  if (health?.state === "offline") {
    return (
      <span
        className="inline-flex items-center gap-1.5 font-mono text-xs text-amber-700 dark:text-amber-300"
        title={`${health.reason} (${publicEnv.apiBaseUrl}/health)`}
      >
        <span className="h-2 w-2 rounded-full bg-amber-500" aria-hidden="true" />
        API: offline ({health.reason})
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 font-mono text-xs text-[var(--af-text-muted)]">
      <span className="h-2 w-2 rounded-full bg-slate-400" aria-hidden="true" />
      API: checking
    </span>
  );
}
