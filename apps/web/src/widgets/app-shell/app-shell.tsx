"use client";

import {
  Activity,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Sparkles,
  Sun,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useEffect, useState, useSyncExternalStore } from "react";

import { CommandPalette } from "@/features/command-palette/command-palette";
import { publicEnv } from "@/shared/config/env";
import { NAV_ITEMS, NAV_SECTIONS } from "@/shared/config/navigation";
import {
  getReducedMotionSnapshot,
  getServerReducedMotionSnapshot,
  getServerThemeSnapshot,
  getThemeSnapshot,
  setReducedMotionPreference,
  setThemePreference,
  subscribePreferences,
} from "@/shared/lib/preferences-store";
import { Badge } from "@/shared/ui/badge";
import { ApiHealthBadge } from "@/widgets/app-shell/api-health-badge";
import { SessionStatusBadge } from "@/widgets/app-shell/session-status-badge";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [paletteOpen, setPaletteOpen] = useState(false);

  const theme = useSyncExternalStore(
    subscribePreferences,
    getThemeSnapshot,
    getServerThemeSnapshot,
  );
  const reducedMotion = useSyncExternalStore(
    subscribePreferences,
    getReducedMotionSnapshot,
    getServerReducedMotionSnapshot,
  );

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.classList.toggle("dark", theme === "dark");
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.reducedMotion = reducedMotion ? "true" : "false";
  }, [reducedMotion]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((open) => !open);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const toggleTheme = () => {
    setThemePreference(theme === "dark" ? "light" : "dark");
  };

  const toggleReducedMotion = () => {
    setReducedMotionPreference(!reducedMotion);
  };

  return (
    <div className="flex min-h-screen flex-col bg-[var(--af-bg)] text-[var(--af-text)]">
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-[var(--af-border)] bg-[var(--af-surface)]/95 px-4 backdrop-blur">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setSidebarOpen((open) => !open)}
            aria-expanded={sidebarOpen}
            aria-controls="agentforge-sidebar"
            aria-label={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
            className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-[var(--af-border)] text-[var(--af-text-muted)] transition-colors hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            {sidebarOpen ? (
              <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
            ) : (
              <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
            )}
          </button>

          <Link
            href="/"
            className="flex items-center gap-2.5 rounded-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            <span
              className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-[#3B82F6] to-[#06B6D4] text-xs font-bold text-white shadow-sm"
              aria-hidden="true"
            >
              AF
            </span>
            <span className="text-sm font-semibold tracking-tight">AgentForge</span>
          </Link>

          <span className="hidden h-5 w-px bg-[var(--af-border)] sm:inline-block" aria-hidden="true" />

          {publicEnv.demoMode ? (
            <Badge variant="amber">DEMO MODE</Badge>
          ) : (
            <Badge variant="cyan">LOCAL-FIRST</Badge>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            aria-haspopup="dialog"
            aria-expanded={paletteOpen}
            aria-label="Open command palette"
            className="inline-flex items-center gap-2 rounded-md border border-[var(--af-border)] bg-[var(--af-surface-muted)] px-3 py-1.5 text-xs text-[var(--af-text-muted)] transition-colors hover:border-[var(--af-blue)]/50 hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            <Search className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden sm:inline">Command Palette</span>
            <kbd className="hidden rounded border border-[var(--af-border)] bg-[var(--af-surface)] px-1.5 py-0.5 font-mono text-[10px] sm:inline">
              ⌘K
            </kbd>
          </button>

          <button
            type="button"
            onClick={toggleReducedMotion}
            aria-pressed={reducedMotion}
            aria-label="Toggle reduced motion"
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-[var(--af-border)] px-2.5 text-xs font-medium text-[var(--af-text-muted)] transition-colors hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            <Activity className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden sm:inline">{reducedMotion ? "Motion: Off" : "Motion: Auto"}</span>
          </button>

          <button
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-[var(--af-border)] px-2.5 text-xs font-medium text-[var(--af-text-muted)] transition-colors hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)]"
          >
            {theme === "dark" ? (
              <>
                <Sun className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Light</span>
              </>
            ) : (
              <>
                <Moon className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Dark</span>
              </>
            )}
          </button>
        </div>
      </header>

      <div className="flex flex-1">
        <aside
          id="agentforge-sidebar"
          aria-label="Primary navigation"
          className={`shrink-0 border-r border-[var(--af-border)] bg-[var(--af-surface)] transition-all ${
            sidebarOpen ? "w-60" : "hidden w-0 overflow-hidden border-r-0"
          }`}
        >
          <nav className="flex flex-col gap-5 p-3">
            {NAV_SECTIONS.map((section) => {
              const items = NAV_ITEMS.filter((item) => item.section === section);
              return (
                <div key={section} className="flex flex-col gap-1">
                  <p className="px-2.5 text-[11px] font-semibold tracking-wider text-[var(--af-text-muted)] uppercase">
                    {section}
                  </p>
                  {items.map((item) => {
                    const Icon = item.icon;
                    const isCurrent = pathname === item.href;

                    if (item.status === "planned") {
                      return (
                        <span
                          key={item.id}
                          aria-disabled="true"
                          className="flex cursor-not-allowed items-center justify-between gap-2 rounded-md px-2.5 py-2 text-xs text-[var(--af-text-muted)] opacity-60"
                        >
                          <span className="flex items-center gap-2.5 truncate">
                            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                            <span className="truncate">{item.label}</span>
                          </span>
                          {item.versionTag ? (
                            <span className="font-mono text-[10px]">{item.versionTag}</span>
                          ) : null}
                        </span>
                      );
                    }

                    return (
                      <Link
                        key={item.id}
                        href={item.href}
                        aria-current={isCurrent ? "page" : undefined}
                        className={`flex items-center justify-between gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--af-blue)] ${
                          isCurrent
                            ? "bg-[var(--af-blue)]/15 text-[var(--af-blue-text)]"
                            : "text-[var(--af-text)] hover:bg-[var(--af-surface-muted)]"
                        }`}
                      >
                        <span className="flex items-center gap-2.5 truncate">
                          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                          <span className="truncate">{item.label}</span>
                        </span>
                        {item.versionTag ? (
                          <span className="font-mono text-[10px] text-[var(--af-text-muted)]">
                            {item.versionTag}
                          </span>
                        ) : null}
                      </Link>
                    );
                  })}
                </div>
              );
            })}
          </nav>
        </aside>

        <main id="main-content" className="min-w-0 flex-1 p-5 sm:p-6">
          {children}
        </main>
      </div>

      <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--af-border)] bg-[var(--af-surface)] px-4 py-2 text-xs text-[var(--af-text-muted)]">
        <div className="flex flex-wrap items-center gap-4">
          <span className="font-mono">v0.2.0-dev</span>
          <ApiHealthBadge />
          <SessionStatusBadge />
          <span className="hidden items-center gap-1.5 sm:inline-flex">
            <Sparkles className="h-3.5 w-3.5 text-[var(--af-cyan-text)]" aria-hidden="true" />
            Cloud Egress: <strong className="font-mono text-[var(--af-text)]">OFF by default</strong>
          </span>
        </div>
        <div className="font-mono text-xs">
          AgentForge Progress: <span className="text-[var(--af-text)]">Level 15 • 3175 XP</span>
        </div>
      </footer>

      {paletteOpen ? (
        <CommandPalette
          theme={theme}
          reducedMotion={reducedMotion}
          onClose={() => setPaletteOpen(false)}
          onNavigate={(href) => router.push(href)}
          onToggleTheme={toggleTheme}
          onToggleReducedMotion={toggleReducedMotion}
        />
      ) : null}
    </div>
  );
}
