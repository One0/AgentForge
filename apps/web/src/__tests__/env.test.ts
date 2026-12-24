import { describe, expect, it } from "vitest";

import { parsePublicEnv } from "@/shared/config/env";

describe("parsePublicEnv", () => {
  it("uses local-first safe defaults when unset", () => {
    expect(parsePublicEnv({})).toEqual({
      apiBaseUrl: "http://127.0.0.1:8000",
      demoMode: true,
    });
  });

  it("strips trailing slashes and respects explicit demo mode off", () => {
    expect(
      parsePublicEnv({
        NEXT_PUBLIC_API_BASE_URL: "http://localhost:8000///",
        NEXT_PUBLIC_DEMO_MODE: "false",
      }),
    ).toEqual({
      apiBaseUrl: "http://localhost:8000",
      demoMode: false,
    });
  });

  it("falls back safely on wildcard or non-http URLs", () => {
    expect(parsePublicEnv({ NEXT_PUBLIC_API_BASE_URL: "http://*" }).apiBaseUrl).toBe(
      "http://127.0.0.1:8000",
    );
    expect(parsePublicEnv({ NEXT_PUBLIC_API_BASE_URL: "javascript:alert(1)" }).apiBaseUrl).toBe(
      "http://127.0.0.1:8000",
    );
  });
});
