# Project State — AgentForge

- **Last Updated:** 2026-12-24
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `docs/architecture-blueprint` (base `main` @ `4ea9c3d`)
- **Current Target Version:** `v0.1.0-dev` (`Genesis`)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` for this workstation (preserves `/opt/homebrew/var/mysql` `261000` / `acore_*`); native MySQL 8.4 remains supported via `.env`; Alembic revision `0001_initial_core_tables`
- **Completed Missions:** `001`, `002`, `003`, `004`, `005` (`450 XP`, Level 4)
- **Active Mission:** `006 — The Architecture Blueprint` (`150 XP`)
- **Next Mission:** `007 — The Forge Foundation` (`apps/web` Next.js App Router + TypeScript strict + Tailwind + shadcn/ui shell)
- **Pending Approval Gate:** Verifying and merging PR #4 (`docs/architecture-blueprint` -> `main`)
