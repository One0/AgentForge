# Project State — AgentForge

- **Last Updated:** 2026-12-24
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/web-foundation` (base `main` @ `2a588ef`)
- **Current Target Version:** `v0.1.0-dev` (`Genesis`)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web` planned in Mission `007`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` for this workstation (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); native MySQL 8.4 remains supported via `.env`; Alembic revision `0001_initial_core_tables`
- **Completed Missions:** `001`–`006` (`600 XP`, Level 5)
- **Active Mission:** `007 — The Forge Foundation` (`150 XP`)
- **Next Mission:** `008 — The Command Center` (interactive Demo Mode dashboard, 5-node pipeline, Approval Gate inspector, live API status)
- **Pending Approval Gate:** None currently (PR #5 after `apps/web` scaffold and CI)
