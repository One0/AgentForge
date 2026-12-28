# Project State — AgentForge

- **Last Updated:** 2026-12-28
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`, 20 topics configured)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/developer-journey` (base `main` @ `f97825a`)
- **Latest Published Release:** **`v0.4.0 — Engineering Workspace, Egress Isolation & Retina Showcase`** (`c2e3346`, ED25519-signed tag, GitHub Release live)
- **Previous Releases:** `v0.3.0` (`67bfd36`), `v0.2.0` (`4c8d4fb`), `v0.1.0` (`c28ffe8`) — immutable
- **Current Version:** `0.4.0` (`v0.5.0-dev` cycle in progress)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3` `output: "standalone"`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **Active Web Routes:** `/`, `/models`, `/agents`, `/workflows`, `/teams`, `/github`, `/security`, `/audit`, `/login` (`/journey` in Mission 032; `/settings` planned in Mission 033)
- **Showcase Assets & Scripts:** `docs/assets/` (`17` assets: `2` SVG banners + `15` Retina `2880x1800` PNGs), `scripts/seed_showcase_agents.py`, `scripts/seed_showcase_teams.py`, `scripts/capture_screenshots.py`
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309`; Alembic revision `0005_agent_teams_tables (head)`
- **Completed Missions:** `001`–`031` + hotfix `009.1` (`6200 XP`, Level 20 — Engineering Release Captain)
- **Active Mission:** `032 — Growth: Developer Journey (/journey)` (`250 XP`)
- **Next Horizon (`v0.5.0-dev`):** `Settings` (`/settings`, Mission 033), dedicated usage ledger (`T-11`), TOTP MFA (`T-02`), isolated tool execution sandbox (`T-03`/`T-12`), live VPS rollout when provisioned
