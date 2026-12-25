import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AuthPanel } from "@/widgets/auth/auth-panel";

function renderPanel() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <AuthPanel />
    </QueryClientProvider>,
  );
}

describe("AuthPanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows honest local_loopback status when auth is optional", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          deployment_profile: "local",
          auth_required: false,
          authenticated: false,
          auth_mode: "local_loopback",
          cookie_secure: false,
          user: null,
          correlation_id: "c1",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    renderPanel();
    await screen.findByText(/Local loopback convenience mode is active/i);
    expect(screen.getByRole("button", { name: /^Sign in$/i })).toBeInTheDocument();
  });

  it("handles sign in, displays role, and signs out", async () => {
    let signedIn = false;

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({
            deployment_profile: "cloud",
            auth_required: true,
            authenticated: signedIn,
            auth_mode: signedIn ? "session" : "anonymous",
            cookie_secure: true,
            user: signedIn
              ? {
                  id: "u1",
                  username: "owner",
                  display_name: "Forge Owner",
                  role: "admin",
                  is_active: true,
                }
              : null,
            correlation_id: "c-me",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/api/v1/auth/login")) {
        signedIn = true;
        return new Response(
          JSON.stringify({
            authenticated: true,
            user: {
              id: "u1",
              username: "owner",
              display_name: "Forge Owner",
              role: "admin",
              is_active: true,
            },
            expires_at: "2026-12-26T12:00:00Z",
            correlation_id: "c-login",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/api/v1/auth/logout")) {
        signedIn = false;
        return new Response(JSON.stringify({ revoked: true, correlation_id: "c-out" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response("{}", { status: 404 });
    });

    renderPanel();
    await screen.findByText(/Sign in to AgentForge/i);

    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: "owner" } });
    fireEvent.change(screen.getByLabelText(/Password/i), {
      target: { value: "SyntheticPass-42" },
    });
    fireEvent.click(screen.getByRole("button", { name: /^Sign in$/i }));

    await screen.findByText(/Forge Owner/i);
    expect(screen.getByText("admin")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Sign out/i }));
    await waitFor(() => {
      expect(screen.getByText(/Session revoked and cookie cleared/i)).toBeInTheDocument();
    });
  });

  it("displays structured 401 alert on invalid credentials", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/auth/me")) {
        return new Response(
          JSON.stringify({
            deployment_profile: "cloud",
            auth_required: true,
            authenticated: false,
            auth_mode: "anonymous",
            cookie_secure: true,
            user: null,
            correlation_id: "c-me",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return new Response(
        JSON.stringify({
          error: {
            code: "invalid_credentials",
            message: "Invalid username or password.",
          },
        }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      );
    });

    renderPanel();
    await screen.findByText(/Sign in to AgentForge/i);

    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: "owner" } });
    fireEvent.change(screen.getByLabelText(/Password/i), {
      target: { value: "wrong-value-123" },
    });
    fireEvent.click(screen.getByRole("button", { name: /^Sign in$/i }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/invalid_credentials/i);
  });
});
