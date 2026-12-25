# Project State — AgentForge

- **Last Updated:** 2026-12-25
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/cloud-budgets-routing` (base `main` @ `5b7fa7c`)
- **Latest Published Release:** `v0.1.0 — Genesis` (`c28ffe8`, ED25519-signed tag)
- **Current Target Version:** `v0.2.0-dev`
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **AI Strategy (`ADR-0007`):** **Cloud-First, Local-Capable** with **OpenAI**, **Anthropic**, and **Google Gemini** adapters implemented (`outbound_guard.py` wired into `generate()` and agent `dry-run`), plus preserved `DemoAdapter` and LM Studio `nvidia/nemotron-3-nano-4b` fallback. Current runtime defaults remain `AGENTFORGE_DEPLOYMENT_PROFILE=local`, `AGENTFORGE_ALLOW_CLOUD_EGRESS=false`, and `AGENTFORGE_OUTBOUND_SECRET_GUARD=true`.
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); Alembic revision `0003_workflows_and_approvals` (`providers`, `audit_logs`, `agents`, `agent_runs`, `workflows`, `workflow_runs`, `approvals`)
- **Completed Missions:** `001`–`016` + hotfix `009.1` (`2625 XP`, Level 13 — Cloud Gateway Engineer)
- **Active Mission:** `017 — Cloud Spend/Token Budgets & Model Routing (ADR-0007, Phase 2 — T-11)` (`250 XP`)
- **Next Horizon:** Auth/RBAC/TLS gate before VPS rollout (`T-02`), Workflow Studio (`/workflows`) & `v0.2.0` release
