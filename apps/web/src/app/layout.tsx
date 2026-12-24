import type { Metadata } from "next";
import type { ReactNode } from "react";

import "@/app/globals.css";
import { QueryProvider } from "@/shared/providers/query-provider";
import { AppShell } from "@/widgets/app-shell/app-shell";

export const metadata: Metadata = {
  title: "AgentForge — Build. Orchestrate. Ship.",
  description:
    "Local-first open-source AI agent orchestration, security command center, and SDLC workspace.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme="dark" className="dark">
      <body>
        <QueryProvider>
          <AppShell>{children}</AppShell>
        </QueryProvider>
      </body>
    </html>
  );
}
