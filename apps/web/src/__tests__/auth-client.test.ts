import { afterEach, describe, expect, it, vi } from "vitest";

import {
  AuthApiError,
  fetchAuthMe,
  loginUser,
  logoutAllSessions,
  logoutUser,
} from "@/shared/lib/auth-client";

const BASE = "http://127.0.0.1:8000";

describe("auth-client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sends credentials: include for auth endpoints and parses payloads", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");

    fetchSpy.mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          deployment_profile: "cloud",
          auth_required: true,
          authenticated: false,
          auth_mode: "anonymous",
          cookie_secure: true,
          user: null,
          correlation_id: "c1",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const me = await fetchAuthMe(BASE);
    expect(me.auth_required).toBe(true);
    expect(fetchSpy).toHaveBeenLastCalledWith(
      `${BASE}/api/v1/auth/me`,
      expect.objectContaining({ credentials: "include", method: "GET" }),
    );

    fetchSpy.mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          authenticated: true,
          user: {
            id: "u1",
            username: "owner",
            display_name: "Owner",
            role: "admin",
            is_active: true,
          },
          expires_at: "2026-12-26T12:00:00Z",
          correlation_id: "c2",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const login = await loginUser(BASE, {
      username: "owner",
      password: "SyntheticPassword-42",
    });
    expect(login.user.role).toBe("admin");
    expect(fetchSpy).toHaveBeenLastCalledWith(
      `${BASE}/api/v1/auth/login`,
      expect.objectContaining({ credentials: "include", method: "POST" }),
    );

    fetchSpy.mockResolvedValueOnce(
      new Response(JSON.stringify({ revoked: true, correlation_id: "c3" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    expect(await logoutUser(BASE)).toBe(true);

    fetchSpy.mockResolvedValueOnce(
      new Response(JSON.stringify({ sessions_revoked: 2, correlation_id: "c4" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    expect(await logoutAllSessions(BASE)).toBe(2);
  });

  it("maps structured error responses to AuthApiError", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: "invalid_credentials",
            message: "Invalid username or password.",
            correlation_id: "c-err",
          },
        }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(
      loginUser(BASE, { username: "owner", password: "wrong-value-123" }),
    ).rejects.toMatchObject<Partial<AuthApiError>>({
      code: "invalid_credentials",
      status: 401,
      correlationId: "c-err",
    });
  });
});
