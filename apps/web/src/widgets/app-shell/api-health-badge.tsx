"use client";

import { useEffect, useState } from "react";

import { publicEnv } from "@/shared/config/env";
import { type ApiHealthState, fetchApiHealth } from "@/shared/lib/api-health";

export function ApiHealthBadge() {
  const [health, setHealth] = useState<ApiHealthState>({ state: "checking" });

  useEffect(() => {
    const controller = new AbortController();
    let active = true;

    fetchApiHealth(publicEnv.apiBaseUrl, controller.signal).then((result) => {
      if (active) {
        setHealth(result);
      }
    });

    return () => {
      active = false;
      controller.abort();
    };
  }, []);

  if (health.state === "online") {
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

  if (health.state === "offline") {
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
