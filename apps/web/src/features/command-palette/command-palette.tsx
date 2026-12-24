"use client";

import { Activity, Bot, Cpu, LayoutDashboard, Moon, Search, Sun, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import type { ThemeMode } from "@/shared/lib/preferences-store";

interface PaletteAction {
  id: string;
  label: string;
  description: string;
  keywords: string;
  icon: typeof LayoutDashboard;
  run: () => void;
}

interface CommandPaletteProps {
  theme: ThemeMode;
  reducedMotion: boolean;
  onClose: () => void;
  onNavigate: (href: string) => void;
  onToggleTheme: () => void;
  onToggleReducedMotion: () => void;
}

export function CommandPalette({
  theme,
  reducedMotion,
  onClose,
  onNavigate,
  onToggleTheme,
  onToggleReducedMotion,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const actions = useMemo<ReadonlyArray<PaletteAction>>(
    () => [
      {
        id: "nav-command-center",
        label: "Go to Command Center",
        description: "Interactive Demo pipeline and live API diagnostics",
        keywords: "home dashboard overview pipeline",
        icon: LayoutDashboard,
        run: () => {
          onNavigate("/");
          onClose();
        },
      },
      {
        id: "nav-models",
        label: "Go to Model Gateway",
        description: "ProviderAdapter plan and egress policy (Mission 009)",
        keywords: "lm studio openai anthropic gemini providers",
        icon: Cpu,
        run: () => {
          onNavigate("/models");
          onClose();
        },
      },
      {
        id: "nav-agents",
        label: "Go to Agent Studio",
        description: "Least-privilege agent templates plan (Mission 010)",
        keywords: "agents prompts templates studio",
        icon: Bot,
        run: () => {
          onNavigate("/agents");
          onClose();
        },
      },
      {
        id: "toggle-theme",
        label: `Switch to ${theme === "dark" ? "Light" : "Dark"} Theme`,
        description: "Update the DESIGN V2 color polarity",
        keywords: "color mode dark light appearance",
        icon: theme === "dark" ? Sun : Moon,
        run: () => {
          onToggleTheme();
          onClose();
        },
      },
      {
        id: "toggle-motion",
        label: reducedMotion ? "Enable Auto Motion" : "Turn Reduced Motion On",
        description: "Adjust animations for accessibility preference",
        keywords: "a11y accessibility animation reduced motion",
        icon: Activity,
        run: () => {
          onToggleReducedMotion();
          onClose();
        },
      },
    ],
    [onClose, onNavigate, onToggleReducedMotion, onToggleTheme, reducedMotion, theme],
  );

  const filteredActions = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) {
      return actions;
    }
    return actions.filter((action) =>
      `${action.label} ${action.description} ${action.keywords}`
        .toLowerCase()
        .includes(normalized),
    );
  }, [actions, query]);

  const safeIndex = Math.min(activeIndex, Math.max(filteredActions.length - 1, 0));

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key === "ArrowDown" && filteredActions.length > 0) {
      event.preventDefault();
      setActiveIndex((safeIndex + 1) % filteredActions.length);
      return;
    }
    if (event.key === "ArrowUp" && filteredActions.length > 0) {
      event.preventDefault();
      setActiveIndex((safeIndex - 1 + filteredActions.length) % filteredActions.length);
      return;
    }
    if (event.key === "Enter" && filteredActions.length > 0) {
      event.preventDefault();
      const selected = filteredActions[safeIndex];
      selected?.run();
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 px-4 pt-20 backdrop-blur-xs"
      onClick={onClose}
      onKeyDown={handleKeyDown}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Command Palette"
        className="w-full max-w-lg overflow-hidden rounded-2xl border border-[var(--af-border)] bg-[var(--af-surface)] shadow-2xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 border-b border-[var(--af-border)] px-4 py-3">
          <Search className="h-4 w-4 text-[var(--af-text-muted)]" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setActiveIndex(0);
            }}
            placeholder="Type a command or navigate..."
            aria-label="Search commands"
            className="w-full bg-transparent text-sm text-[var(--af-text)] placeholder:text-[var(--af-text-muted)] focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close command palette"
            className="inline-flex h-7 w-7 items-center justify-center rounded-md text-[var(--af-text-muted)] hover:bg-[var(--af-surface-muted)] hover:text-[var(--af-text)] focus-visible:outline-2 focus-visible:outline-[var(--af-blue)]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <ul role="listbox" aria-label="Available commands" className="max-h-72 overflow-y-auto p-2">
          {filteredActions.length === 0 ? (
            <li className="px-3 py-6 text-center text-xs text-[var(--af-text-muted)]">
              No matching commands found.
            </li>
          ) : (
            filteredActions.map((action, index) => {
              const Icon = action.icon;
              const isActive = index === safeIndex;
              return (
                <li key={action.id} role="option" aria-selected={isActive}>
                  <button
                    type="button"
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={action.run}
                    className={`flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-[var(--af-blue)] ${
                      isActive
                        ? "bg-[var(--af-blue)]/15 text-[var(--af-text)]"
                        : "text-[var(--af-text-muted)] hover:bg-[var(--af-surface-muted)]"
                    }`}
                  >
                    <Icon
                      className={`mt-0.5 h-4 w-4 shrink-0 ${
                        isActive ? "text-[var(--af-blue-text)]" : "text-[var(--af-text-muted)]"
                      }`}
                      aria-hidden="true"
                    />
                    <span className="flex flex-col">
                      <span className="text-sm font-medium text-[var(--af-text)]">
                        {action.label}
                      </span>
                      <span className="text-xs text-[var(--af-text-muted)]">
                        {action.description}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })
          )}
        </ul>

        <div className="flex items-center justify-between border-t border-[var(--af-border)] bg-[var(--af-surface-muted)]/60 px-4 py-2 text-[11px] text-[var(--af-text-muted)]">
          <span>Use ↑↓ to select, Enter to run, Esc to close</span>
          <span className="font-mono">Allowlisted actions only</span>
        </div>
      </div>
    </div>
  );
}
