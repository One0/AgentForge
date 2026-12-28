# Project State — AgentForge

- **Last Updated:** 2026-12-28
- **Target Repository:** `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`, 20 topics configured)
- **Local Directory:** `/Users/przemek/Developer/AgentForge`
- **Active Branch:** `feature/split-github-egress` (base `main` @ `9aac7e0`)
- **Latest Published Release:** **`v0.3.0 — Agent Teams, @sha256: Pinning & VPS Pre-Rollout Gate`** (`67bfd36`, ED25519-signed tag, GitHub Release live)
- **Previous Releases:** `v0.2.0` (`4c8d4fb`, immutable), `v0.1.0` (`c28ffe8`, immutable)
- **Current Version:** `0.3.0` (`v0.4.0-dev` engineering cycle in progress)
- **License:** Apache-2.0 (`ADR-0002`)
- **Author / Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.
- **Accepted Design:** `DESIGN V2`
- **Python Runtime:** `3.14.7` via `uv` (`apps/api/.python-version`, `apps/api/uv.lock`)
- **Frontend Runtime:** Node.js `v24.22.1`, pnpm `12.25.1` (`apps/web`, Next.js `16.5.3` `output: "standalone"`, React `19.3.1`, TypeScript `6.0.3`, Tailwind `4.3.5`, Vitest `5.1.2`, `@tanstack/react-query`)
- **Active Web Routes:** `/`, `/models`, `/agents`, `/workflows`, `/teams`, `/github`, `/security`, `/audit`, `/login` (`11/11` static routes incl. `/_not-found`)
- **Engineering Section:** Read-only `GitHub Center` (`/github`, `PR #30`) and zero-egress `Security Center` (`/security`, `PR #31`) both live on `main`
- **Database:** `compose.yaml` Docker `mysql:8.4` on `127.0.0.1:3309`; Alembic revision `0005_agent_teams_tables (head)`
- **Completed Missions:** `001`–`029` + hotfix `009.1` (`5750 XP`, Level 19 — Orchestration Release Captain)
- **Active Mission:** `030 — Split AGENTFORGE_ALLOW_GITHUB_EGRESS from Cloud LLM Egress` (`200 XP`)
- **Next Horizon (`v0.4.0-dev`):** `v0.4.0` release & Retina showcase refresh (`/github` + `/security`), dedicated usage ledger, TOTP MFA, isolated tool execution sandbox, live VPS rollout when provisioned
