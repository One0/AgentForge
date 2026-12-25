# Project State — AgentForge

- **Last Updated:** 2026-12-25
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/audit-logs-explorer` (base `main` @ `4168895`)
- **Latest Published Release:** `v0.1.0 — Genesis` (`c28ffe8`, ED25519-signed tag)
- **Current Target Version:** `v0.2.0-dev`
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **Local AI Model:** `nvidia/nemotron-3-nano-4b` via LM Studio / Bionic (`127.0.0.1:1234/v1`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); Alembic revision `0003_workflows_and_approvals` (`providers`, `audit_logs`, `agents`, `agent_runs`, `workflows`, `workflow_runs`, `approvals`)
- **Completed Missions:** `001`–`013` + hotfix `009.1` (`1950 XP`, Level 11 — Workflow Orchestrator)
- **Active Mission:** `014 — Audit Logs Explorer & Live Observability` (`200 XP`)
- **Next Horizon:** Workflow Studio (`/workflows`) & `v0.2.0` release hardening
