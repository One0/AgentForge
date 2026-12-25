# Project State — AgentForge

- **Last Updated:** 2026-12-25
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `fix/dev-cors-and-nemotron-default` (base `main` @ `06155db`)
- **Current Target Version:** `v0.1.0-dev` (`Genesis`)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **Local AI Model:** `nvidia/nemotron-3-nano-4b` via LM Studio / Bionic (`127.0.0.1:1234/v1`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` for this workstation (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); native MySQL 8.4 remains supported via `.env`; Alembic revision `0001_initial_core_tables`
- **Completed Missions:** `001`–`009` (`1125 XP`, Level 8)
- **Active Hotfix:** `009.1` (dev loopback CORS + `nvidia/nemotron-3-nano-4b` default sync)
- **Next Mission:** `010 — Agent Studio` (persistent agent definitions, budgets, least-privilege scopes, dry-run preview)
