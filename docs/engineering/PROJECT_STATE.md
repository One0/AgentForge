# Project State — AgentForge

- **Last Updated:** 2026-12-25
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `chore/v010-hardening` (base `main` @ `565ae4b`)
- **Current Target Version:** `v0.1.0-dev` (preparing `v0.1.0` `Genesis`)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **Local AI Model:** `nvidia/nemotron-3-nano-4b` via LM Studio / Bionic (`127.0.0.1:1234/v1`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); Alembic revision `0002_agent_studio_tables` (`providers`, `audit_logs`, `agents`, `agent_runs`)
- **Completed Missions:** `001`–`010` + hotfix `009.1` (`1325 XP`, Level 9)
- **Active Mission:** `011 — v0.1.0 Hardening & Release Readiness` (`200 XP`)
- **Next Milestone:** Signed `v0.1.0` (`Genesis`) release tag after PR #10 merge and owner approval
