# Project State — AgentForge

- **Last Updated:** 2026-12-24
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/database-foundation` (base `main` @ `ab65a30`)
- **Current Target Version:** `v0.1.0-dev` (`Genesis`)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309` for this workstation (preserves pre-existing `/opt/homebrew/var/mysql` `261000` / `acore_*` data); native MySQL 8.4 remains supported via `.env`
- **Completed Missions:** `001`, `002`, `003`, `004` (`325 XP`, Level 3)
- **Active Mission:** `005 — The Database Keeper` (`125 XP`)
- **Pending Approval Gate:** Starting local MySQL 8.4 and creating local `agentforge` DB/user after datadir audit; merging PR #3
