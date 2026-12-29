"use client";

import {
  CheckCircle2,
  ExternalLink,
  GitBranch,
  Search,
  ShieldCheck,
  Sparkles,
  Tag,
  Trophy,
} from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";

import {
  type AchievementCategory,
  DEVELOPER_JOURNEY_SNAPSHOT,
  JOURNEY_ACHIEVEMENT_CATEGORIES,
  JOURNEY_ACHIEVEMENTS,
  JOURNEY_ERAS,
  JOURNEY_MISSIONS,
  JOURNEY_RELEASES,
  type JourneyEra,
} from "@/features/developer-journey/journey-data";
import { safeGitHubUrl } from "@/shared/lib/github-client";

type TabId = "missions" | "releases" | "achievements";

const CATEGORY_STYLE: Record<AchievementCategory, string> = {
  Foundation: "border-[var(--af-border)] bg-[var(--af-surface-muted)] text-[var(--af-text)]",
  Security: "border-emerald-500/40 bg-emerald-500/10 text-emerald-500",
  Orchestration: "border-[var(--af-blue)]/40 bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]",
  Engineering: "border-[var(--af-cyan)]/40 bg-[var(--af-cyan)]/10 text-[var(--af-cyan-text)]",
  Ops: "border-amber-500/40 bg-amber-500/10 text-amber-500",
  Release: "border-rose-500/40 bg-rose-500/10 text-rose-500",
};

export function DeveloperJourney() {
  const [activeTab, setActiveTab] = useState<TabId>("missions");
  const [eraFilter, setEraFilter] = useState<"all" | JourneyEra>("all");
  const [categoryFilter, setCategoryFilter] = useState<"all" | AchievementCategory>("all");
  const [query, setQuery] = useState("");

  const rowXpSum = useMemo(
    () => JOURNEY_MISSIONS.reduce((acc, item) => acc + item.verifiedXp, 0),
    [],
  );
  const xpRollupDelta = DEVELOPER_JOURNEY_SNAPSHOT.verifiedXp - rowXpSum;
  const repoUrl = safeGitHubUrl(DEVELOPER_JOURNEY_SNAPSHOT.repoUrl);

  const normalizedQuery = query.trim().toLowerCase();

  const filteredMissions = useMemo(
    () =>
      JOURNEY_MISSIONS.filter((entry) => {
        if (eraFilter !== "all" && entry.era !== eraFilter) {
          return false;
        }
        if (!normalizedQuery) {
          return true;
        }
        return (
          entry.id.toLowerCase().includes(normalizedQuery) ||
          entry.title.toLowerCase().includes(normalizedQuery) ||
          entry.reference.toLowerCase().includes(normalizedQuery)
        );
      }),
    [eraFilter, normalizedQuery],
  );

  const filteredAchievements = useMemo(
    () =>
      JOURNEY_ACHIEVEMENTS.filter((item) => {
        if (categoryFilter !== "all" && item.category !== categoryFilter) {
          return false;
        }
        if (eraFilter !== "all" && item.era !== eraFilter) {
          return false;
        }
        if (!normalizedQuery) {
          return true;
        }
        return (
          item.title.toLowerCase().includes(normalizedQuery) ||
          item.missionRef.toLowerCase().includes(normalizedQuery) ||
          item.category.toLowerCase().includes(normalizedQuery)
        );
      }),
    [categoryFilter, eraFilter, normalizedQuery],
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[var(--af-border)] pb-5">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[var(--af-cyan-text)]">
            <Trophy className="h-4 w-4" aria-hidden="true" />
            <span>Growth</span>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight text-[var(--af-text)]">
              Developer Journey
            </h1>
            <span className="rounded border border-[var(--af-cyan)]/40 bg-[var(--af-cyan)]/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--af-cyan-text)]">
              LEVEL {DEVELOPER_JOURNEY_SNAPSHOT.level} • {DEVELOPER_JOURNEY_SNAPSHOT.verifiedXp} XP
            </span>
          </div>
          <p className="max-w-2xl text-sm text-[var(--af-text-muted)]">
            Verified AgentForge delivery log covering signed releases, completed missions, and
            internal badges synced with{" "}
            <span className="font-mono text-[var(--af-text)]">
              {DEVELOPER_JOURNEY_SNAPSHOT.sourceDoc}
            </span>
            . Distinct from official GitHub Achievements.
          </p>
        </div>

        {repoUrl ? (
          <a
            href={repoUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 rounded-lg border border-[var(--af-border)] bg-[var(--af-surface)] px-3 py-2 text-xs font-medium text-[var(--af-text)] transition hover:bg-[var(--af-surface-muted)]"
          >
            <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
            <span>One0/AgentForge</span>
            <ExternalLink className="h-3 w-3 text-[var(--af-blue-text)]" aria-hidden="true" />
          </a>
        ) : null}
      </header>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
          <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
            <span>Developer Level</span>
            <Sparkles className="h-3.5 w-3.5 text-[var(--af-cyan-text)]" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--af-text)]">
            Level {DEVELOPER_JOURNEY_SNAPSHOT.level}
          </p>
          <p className="mt-1 text-xs text-[var(--af-text-muted)]">
            {DEVELOPER_JOURNEY_SNAPSHOT.rank}
          </p>
        </div>

        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
          <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
            <span>Verified XP</span>
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--af-text)]">
            {DEVELOPER_JOURNEY_SNAPSHOT.verifiedXp.toLocaleString("en-US")} XP
          </p>
          <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
            Missions 001–032 + 009.1
          </p>
        </div>

        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
          <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
            <span>Signed Releases</span>
            <Tag className="h-3.5 w-3.5 text-[var(--af-blue-text)]" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--af-text)]">
            {JOURNEY_RELEASES.length}
          </p>
          <p className="mt-1 font-mono text-xs text-[var(--af-text-muted)]">
            v0.1.0 &rarr; v{DEVELOPER_JOURNEY_SNAPSHOT.currentVersion} (ED25519)
          </p>
        </div>

        <div className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)] p-4">
          <div className="flex items-center justify-between text-xs text-[var(--af-text-muted)]">
            <span>Internal Achievements</span>
            <Trophy className="h-3.5 w-3.5 text-amber-500" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--af-text)]">
            {JOURNEY_ACHIEVEMENTS.length}
          </p>
          <p className="mt-1 text-xs text-[var(--af-text-muted)]">
            Active cycle: <span className="font-mono">{DEVELOPER_JOURNEY_SNAPSHOT.activeHorizon}</span>
          </p>
        </div>
      </section>

      {xpRollupDelta !== 0 ? (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-[var(--af-text)]">
          <ShieldCheck className="h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
          <span>
            <strong className="text-amber-500">Audit Note:</strong> collapsed summary rows sum to{" "}
            <span className="font-mono">{rowXpSum} XP</span> while the verified ledger header in{" "}
            <span className="font-mono">{DEVELOPER_JOURNEY_SNAPSHOT.sourceDoc}</span> tracks{" "}
            <span className="font-mono">{DEVELOPER_JOURNEY_SNAPSHOT.verifiedXp} XP</span> (delta{" "}
            <span className="font-mono">{xpRollupDelta > 0 ? `+${xpRollupDelta}` : xpRollupDelta} XP</span>{" "}
            in historical range rollups 001–024).
          </span>
        </div>
      ) : null}

      <section className="rounded-xl border border-[var(--af-border)] bg-[var(--af-surface)]">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--af-border)] px-4 pt-3">
          <div
            role="tablist"
            aria-label="Developer Journey sections"
            className="flex flex-wrap gap-1"
          >
            {(
              [
                { id: "missions", label: `Mission Timeline (${JOURNEY_MISSIONS.length})` },
                { id: "releases", label: `Releases (${JOURNEY_RELEASES.length})` },
                { id: "achievements", label: `Achievements (${JOURNEY_ACHIEVEMENTS.length})` },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={activeTab === tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`border-b-2 px-3 py-2 text-xs font-medium transition ${
                  activeTab === tab.id
                    ? "border-[var(--af-blue)] text-[var(--af-text)]"
                    : "border-transparent text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {activeTab !== "releases" ? (
            <div className="relative mb-2 w-full sm:w-64">
              <Search
                className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-[var(--af-text-muted)]"
                aria-hidden="true"
              />
              <input
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                aria-label="Filter missions or achievements"
                placeholder="Search ID, title, PR..."
                className="w-full rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] py-1.5 pl-8 pr-3 text-xs text-[var(--af-text)] placeholder:text-[var(--af-text-muted)] focus:border-[var(--af-blue)] focus:outline-none"
              />
            </div>
          ) : null}
        </div>

        <div className="space-y-4 p-4">
          {activeTab !== "releases" ? (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <div role="group" aria-label="Filter by release era" className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => setEraFilter("all")}
                  aria-pressed={eraFilter === "all"}
                  className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition ${
                    eraFilter === "all"
                      ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                      : "border-[var(--af-border)] bg-[var(--af-surface-muted)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                  }`}
                >
                  All Eras
                </button>
                {JOURNEY_ERAS.map((era) => (
                  <button
                    key={era}
                    type="button"
                    onClick={() => setEraFilter(era)}
                    aria-pressed={eraFilter === era}
                    className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition ${
                      eraFilter === era
                        ? "border-[var(--af-blue)] bg-[var(--af-blue)]/10 text-[var(--af-blue-text)]"
                        : "border-[var(--af-border)] bg-[var(--af-surface-muted)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                    }`}
                  >
                    {era}
                  </button>
                ))}
              </div>

              {activeTab === "achievements" ? (
                <div
                  role="group"
                  aria-label="Filter by achievement category"
                  className="flex flex-wrap gap-1.5 sm:ml-auto"
                >
                  <button
                    type="button"
                    onClick={() => setCategoryFilter("all")}
                    aria-pressed={categoryFilter === "all"}
                    className={`rounded-md border px-2 py-1 text-[11px] transition ${
                      categoryFilter === "all"
                        ? "border-[var(--af-cyan)] bg-[var(--af-cyan)]/10 text-[var(--af-cyan-text)]"
                        : "border-[var(--af-border)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                    }`}
                  >
                    All Categories
                  </button>
                  {JOURNEY_ACHIEVEMENT_CATEGORIES.map((category) => (
                    <button
                      key={category}
                      type="button"
                      onClick={() => setCategoryFilter(category)}
                      aria-pressed={categoryFilter === category}
                      className={`rounded-md border px-2 py-1 text-[11px] transition ${
                        categoryFilter === category
                          ? "border-[var(--af-cyan)] bg-[var(--af-cyan)]/10 text-[var(--af-cyan-text)]"
                          : "border-[var(--af-border)] text-[var(--af-text-muted)] hover:text-[var(--af-text)]"
                      }`}
                    >
                      {category}
                    </button>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}

          {activeTab === "missions" ? (
            filteredMissions.length === 0 ? (
              <p className="text-xs text-[var(--af-text-muted)]">
                No missions match the selected filter.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--af-border)] text-[11px] uppercase tracking-wider text-[var(--af-text-muted)]">
                      <th className="py-2 pr-3 font-medium">ID</th>
                      <th className="py-2 pr-3 font-medium">Mission</th>
                      <th className="py-2 pr-3 font-medium">Era</th>
                      <th className="py-2 pr-3 font-medium">Reference</th>
                      <th className="py-2 pr-3 text-right font-medium">Verified XP</th>
                      <th className="py-2 text-right font-medium">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--af-border)]">
                    {filteredMissions.map((entry) => (
                      <tr key={entry.id}>
                        <td className="whitespace-nowrap py-2.5 pr-3 font-mono font-semibold text-[var(--af-text)]">
                          {entry.id}
                        </td>
                        <td className="py-2.5 pr-3 text-[var(--af-text)]">{entry.title}</td>
                        <td className="whitespace-nowrap py-2.5 pr-3">
                          <span className="rounded border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--af-text-muted)]">
                            {entry.era}
                          </span>
                        </td>
                        <td className="whitespace-nowrap py-2.5 pr-3 font-mono text-[11px] text-[var(--af-text-muted)]">
                          {entry.reference}
                        </td>
                        <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono text-[var(--af-text)]">
                          {entry.verifiedXp} XP
                        </td>
                        <td className="whitespace-nowrap py-2.5 text-right">
                          <span className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-500">
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            {entry.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          ) : activeTab === "releases" ? (
            <ol className="space-y-4">
              {JOURNEY_RELEASES.map((rel) => {
                const releaseUrl = safeGitHubUrl(rel.url);
                return (
                  <li
                    key={rel.tag}
                    className="rounded-xl border border-[var(--af-border)] bg-[var(--af-bg)] p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded border border-[var(--af-cyan)]/40 bg-[var(--af-cyan)]/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--af-cyan-text)]">
                          {rel.tag}
                        </span>
                        <span className="font-semibold text-[var(--af-text)]">{rel.title}</span>
                      </div>
                      <div className="flex items-center gap-3 font-mono text-[11px] text-[var(--af-text-muted)]">
                        <span>
                          {rel.date} • {rel.commit}
                        </span>
                        {releaseUrl ? (
                          <a
                            href={releaseUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-medium text-[var(--af-blue-text)] hover:underline"
                          >
                            <span>Release</span>
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        ) : null}
                      </div>
                    </div>
                    <ul className="mt-3 list-disc space-y-1 pl-5 text-[var(--af-text-muted)]">
                      {rel.highlights.map((line) => (
                        <li key={line}>{line}</li>
                      ))}
                    </ul>
                  </li>
                );
              })}
            </ol>
          ) : filteredAchievements.length === 0 ? (
            <p className="text-xs text-[var(--af-text-muted)]">
              No achievements match the selected filter.
            </p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {filteredAchievements.map((badge) => (
                <div
                  key={badge.title}
                  className="flex items-start justify-between gap-3 rounded-lg border border-[var(--af-border)] bg-[var(--af-bg)] p-3 text-xs"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5 font-medium text-[var(--af-text)]">
                      <Trophy className="h-3.5 w-3.5 shrink-0 text-amber-500" aria-hidden="true" />
                      <span>{badge.title}</span>
                    </div>
                    <p className="font-mono text-[11px] text-[var(--af-text-muted)]">
                      Mission {badge.missionRef} • {badge.era}
                    </p>
                  </div>
                  <span
                    className={`shrink-0 rounded border px-1.5 py-0.5 font-mono text-[10px] font-medium ${CATEGORY_STYLE[badge.category]}`}
                  >
                    {badge.category}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--af-text-muted)]">
        <div className="flex flex-wrap items-center gap-3">
          <Link href="/github" className="text-[var(--af-blue-text)] hover:underline">
            GitHub Center
          </Link>
          <Link href="/security" className="text-[var(--af-blue-text)] hover:underline">
            Security Center
          </Link>
          <Link href="/teams" className="text-[var(--af-blue-text)] hover:underline">
            Agent Teams
          </Link>
          <Link href="/audit" className="text-[var(--af-blue-text)] hover:underline">
            Audit Explorer
          </Link>
        </div>
        <span className="font-mono text-[11px]">
          source={DEVELOPER_JOURNEY_SNAPSHOT.sourceDoc} (standalone-safe)
        </span>
      </footer>
    </div>
  );
}
