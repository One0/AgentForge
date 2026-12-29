import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  GITHUB_MODE_STORAGE_KEY,
  MOTION_STORAGE_KEY,
  THEME_STORAGE_KEY,
  getGitHubDefaultModeSnapshot,
  getReducedMotionSnapshot,
  getThemeSnapshot,
  resetPreferences,
  setGitHubDefaultModePreference,
  setReducedMotionPreference,
  setThemePreference,
  subscribePreferences,
} from "@/shared/lib/preferences-store";

describe("preferences-store", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("defaults safely and persists theme, reduced motion, and GitHub Center mode", () => {
    expect(getThemeSnapshot()).toBe("dark");
    expect(getGitHubDefaultModeSnapshot()).toBe("demo");

    let notifications = 0;
    const unsubscribe = subscribePreferences(() => {
      notifications += 1;
    });

    setThemePreference("light");
    setReducedMotionPreference(true);
    setGitHubDefaultModePreference("live");

    expect(getThemeSnapshot()).toBe("light");
    expect(getReducedMotionSnapshot()).toBe(true);
    expect(getGitHubDefaultModeSnapshot()).toBe("live");
    expect(notifications).toBe(3);

    resetPreferences();
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBeNull();
    expect(window.localStorage.getItem(MOTION_STORAGE_KEY)).toBeNull();
    expect(window.localStorage.getItem(GITHUB_MODE_STORAGE_KEY)).toBeNull();
    expect(getThemeSnapshot()).toBe("dark");
    expect(getGitHubDefaultModeSnapshot()).toBe("demo");
    expect(notifications).toBe(4);

    unsubscribe();
  });
});
