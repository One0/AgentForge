# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-26)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `02ad18c`, `apache-2.0`, updated description & 20 topics).
- Latest signed release: **`v0.2.0`** (`4c8d4fbd0577a08d0cf398842b37071352b44847`, ED25519 SSH-signed tag, GitHub Release live). Never move this tag.
- Previous signed release: `v0.1.0 — Genesis` (`c28ffe8`, ED25519 SSH-signed tag).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#23` (`5808284`): Local hardened `docker build` (`arm64/linux`) & `age v1.4.0` encrypted backup verification.
  - `#24` (`4c8d4fb`): Release prep `v0.2.0` (`main` CI run `51942561296` PASS).
  - `#25` (`f0e33f0`): Showcase refresh (`scripts/seed_showcase_agents.py`, `scripts/capture_screenshots.py`, SVG banners, 8 Retina PNGs, `README.md` Preview, `main` CI run `51947156310` PASS).
  - `#26` (`6e9bafa`): VPS Pre-Rollout Verification Gate (multi-arch `@sha256:` pinning, `caddy validate`, `linux/amd64` buildx checks, hardened HTTP smoke, scratch `age` restore drill across 11 tables, `main` CI run `51949045585` PASS).
  - `#27` (`02ad18c`): **Agent Teams** — Alembic `0005_agent_teams_tables`, `modules/teams/` (`sequential` & `supervisor` via `ModelGatewayService`), RBAC rules, `/teams` UI, `test_teams.py` & `test_teams_mysql_integration.py`, CI coverage parity (`8232e34`, `teams.repository` `76%`, total MySQL `78.18%`), `release-check` `117` API tests (`90.00%`) / `47` Vitest tests / `9/9` routes, `gitleaks` `67 commits` clean, PR run `51951556205` & `main` run `51952001144` (`Backend` `14s`, `MySQL 8.4` `46s`, `Frontend` `39s`) PASS.
- Known non-blocking notes: `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`, kept intentionally without `httpx2`); `auth/cli.py` lines `61, 65` uncovered; `<select>` dark styling (`bg-slate-900 text-white`) in `agent-teams.tsx`; manual walkthrough of `/teams` scheduled inside Mission 027.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`, head `0005_agent_teams_tables`).
- Cloud-First AI & Hosting (`ADR-0007`, supersedes `ADR-0005`): Primary cloud trio **OpenAI**, **Anthropic**, **Google Gemini**; self-managed **VPS / Dedicated Server** target hosting with **Caddy** TLS reverse proxy and **`age`**-encrypted MySQL backups; preserve `DemoAdapter` and `LMStudioAdapter`.
- Model Gateway contract & SSRF/egress policy: `ADR-0006` (amended 2026-12-25).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets, and avoid nested triple backticks inside markdown bash blocks.
- Keep inline `python3` snippets compatible with macOS `Python 3.9.6`.
- Active milestone: **Mission 027 — Release `v0.3.0` Prep, 7-Route Walkthrough & Signed Tag** (`chore/release-v030`, PR #28 planned).
