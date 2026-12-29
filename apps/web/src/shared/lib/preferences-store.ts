export type ThemeMode = "dark" | "light";
export type GitHubDefaultMode = "demo" | "live";

export const THEME_STORAGE_KEY = "agentforge.theme";
export const MOTION_STORAGE_KEY = "agentforge.reduced-motion";
export const GITHUB_MODE_STORAGE_KEY = "agentforge.github-default-mode";

const listeners = new Set<() => void>();

function notify(): void {
  for (const listener of listeners) {
    listener();
  }
}

export function subscribePreferences(listener: () => void): () => void {
  listeners.add(listener);
  const handleStorage = (event: StorageEvent) => {
    if (
      event.key === null ||
      event.key === THEME_STORAGE_KEY ||
      event.key === MOTION_STORAGE_KEY ||
      event.key === GITHUB_MODE_STORAGE_KEY
    ) {
      listener();
    }
  };
  window.addEventListener("storage", handleStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", handleStorage);
  };
}

export function getThemeSnapshot(): ThemeMode {
  try {
    const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
    return stored === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

export function getServerThemeSnapshot(): ThemeMode {
  return "dark";
}

export function setThemePreference(next: ThemeMode): void {
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    // Ignore storage write errors in restricted browsing contexts.
  }
  notify();
}

export function getReducedMotionSnapshot(): boolean {
  try {
    const stored = window.localStorage.getItem(MOTION_STORAGE_KEY);
    if (stored === "true") {
      return true;
    }
    if (stored === "false") {
      return false;
    }
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch {
    return false;
  }
}

export function getServerReducedMotionSnapshot(): boolean {
  return false;
}

export function setReducedMotionPreference(next: boolean): void {
  try {
    window.localStorage.setItem(MOTION_STORAGE_KEY, next ? "true" : "false");
  } catch {
    // Ignore storage write errors in restricted browsing contexts.
  }
  notify();
}

export function getGitHubDefaultModeSnapshot(): GitHubDefaultMode {
  try {
    const stored = window.localStorage.getItem(GITHUB_MODE_STORAGE_KEY);
    return stored === "live" ? "live" : "demo";
  } catch {
    return "demo";
  }
}

export function getServerGitHubDefaultModeSnapshot(): GitHubDefaultMode {
  return "demo";
}

export function setGitHubDefaultModePreference(next: GitHubDefaultMode): void {
  try {
    window.localStorage.setItem(GITHUB_MODE_STORAGE_KEY, next);
  } catch {
    // Ignore storage write errors in restricted browsing contexts.
  }
  notify();
}

export function resetPreferences(): void {
  try {
    window.localStorage.removeItem(THEME_STORAGE_KEY);
    window.localStorage.removeItem(MOTION_STORAGE_KEY);
    window.localStorage.removeItem(GITHUB_MODE_STORAGE_KEY);
  } catch {
    // Ignore storage removal errors in restricted browsing contexts.
  }
  notify();
}
