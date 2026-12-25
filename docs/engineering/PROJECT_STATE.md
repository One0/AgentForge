# Project State — AgentForge

- **Last Updated:** 2026-12-26
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/auth-rbac-sessions` (base `main` @ `f469cac`)
- **Latest Published Release:** `v0.1.0 — Genesis` (`c28ffe8`, ED25519-signed tag)
- **Current Target Version:** `v0.2.0-dev`
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **AI Strategy (`ADR-0007`):** **Cloud-First, Local-Capable** with **OpenAI**, **Anthropic**, and **Google Gemini** adapters, `outbound_guard.py`, fail-closed daily UTC token/USD budgets (`200000` / `$2.00` approximate reference rates), and transient-only fallback routing (disabled by default), plus preserved `DemoAdapter` and LM Studio `nvidia/nemotron-3-nano-4b` fallback. Runtime defaults remain `AGENTFORGE_DEPLOYMENT_PROFILE=local`, `AGENTFORGE_ALLOW_CLOUD_EGRESS=false`, and `AGENTFORGE_OUTBOUND_SECRET_GUARD=true`.
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); Alembic revision `0003_workflows_and_approvals` (`0004` planned in Mission 018)
- **Completed Missions:** `001`–`017` + hotfix `009.1` (`2875 XP`, Level 14 — Budget & Routing Strategist)
- **Active Mission:** `018 — Auth/RBAC & Hardened Sessions (T-02)` (`300 XP`)
- **Next Horizon:** Model Gateway budget UI (`/models`), Workflow Studio (`/workflows`), VPS deployment hardening (`T-14`) & `v0.2.0` release
