"use client";

import { useQuery } from "@tanstack/react-query";
import { Lock } from "lucide-react";
import Link from "next/link";

import { publicEnv } from "@/shared/config/env";
import { fetchAuthMe } from "@/shared/lib/auth-client";

export function SessionStatusBadge() {
  const authQuery = useQuery({
    queryKey: ["auth-me"],
    queryFn: ({ signal }) => fetchAuthMe(publicEnv.apiBaseUrl, signal),
    retry: false,
    staleTime: 30_000,
  });

  let dotClass = "bg-[var(--af-text-muted)]";
  let label = "Auth: checking...";

  if (authQuery.isError) {
    dotClass = "bg-amber-500";
    label = "Auth: offline";
  } else if (authQuery.data) {
    const me = authQuery.data;
    if (me.authenticated && me.user) {
      dotClass = "bg-emerald-500";
      label = `Auth: ${me.user.username} (${me.user.role})`;
    } else if (me.auth_required) {
      dotClass = "bg-amber-500";
      label = "Auth: sign in";
    } else {
      dotClass = "bg-cyan-500";
      label = "Auth: local loopback";
    }
  }

  return (
    <Link
      href="/login"
      className="inline-flex items-center gap-1.5 rounded-md border border-transparent px-1.5 py-0.5 text-[var(--af-text-muted)] transition-colors hover:border-[var(--af-border)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
    >
      <span className={`h-2 w-2 rounded-full ${dotClass}`} aria-hidden="true" />
      <Lock className="h-3 w-3" aria-hidden="true" />
      <span className="font-mono text-xs">{label}</span>
    </Link>
  );
}
