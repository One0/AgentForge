# Project State — AgentForge

- **Last Updated:** 2026-12-25
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/cloud-first-architecture` (base `main` @ `4a905fb`)
- **Latest Published Release:** `v0.1.0 — Genesis` (`c28ffe8`, ED25519-signed tag)
- **Current Target Version:** `v0.2.0-dev`
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **Current Runtime AI Mode:** Local-first (`AGENTFORGE_ALLOW_CLOUD_EGRESS=false`, LM Studio `nvidia/nemotron-3-nano-4b` + `DemoAdapter`) — **target shift approved to Cloud-First** (frontier cloud models + future cloud hosting with preserved local execution; formalizing in `ADR-0007`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); Alembic revision `0003_workflows_and_approvals` (`providers`, `audit_logs`, `agents`, `agent_runs`, `workflows`, `workflow_runs`, `approvals`)
- **Completed Missions:** `001`–`014` + hotfix `009.1` (`2150 XP`, Level 12 — Observability & Audit Sentinel)
- **Active Mission:** `015 — Cloud-First Strategy (ADR-0007) & Architecture Alignment` (`225 XP`)
- **Next Horizon:** Multi-provider frontier cloud adapters, outbound secret scrubbing, cost budgets, Auth/RBAC/TLS before cloud hosting, Workflow Studio (`/workflows`) & `v0.2.0` release
