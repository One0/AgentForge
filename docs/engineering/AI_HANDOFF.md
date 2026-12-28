# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-28)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `67bfd36`, `apache-2.0`, 20 topics).
- Latest signed release: **`v0.3.0`** (`67bfd361e0a9893b4455c19f76e478f9f5e6eb21`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.3.0`).
- Previous signed releases (immutable): **`v0.2.0`** (`4c8d4fb`), **`v0.1.0`** (`c28ffe8`).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#25` (`f0e33f0`): Showcase refresh (`scripts/seed_showcase_agents.py`, `scripts/capture_screenshots.py`, SVG banners, 8 Retina PNGs).
  - `#26` (`6e9bafa`): VPS Pre-Rollout Verification Gate (multi-arch `@sha256:` pinning, `caddy validate`, `linux/amd64` buildx checks, hardened HTTP smoke, scratch `age` restore drill across 11 tables).
  - `#27` (`02ad18c`): **Agent Teams** (Alembic `0005`, `modules/teams/`, `sequential`/`supervisor`, RBAC, `/teams`, CI coverage parity `8232e34`).
  - `#28` (`67bfd36`): Release prep `v0.3.0` (`4` manifests + `uv.lock`, theme-aware `<select>`, `CHANGELOG.md`, `README.md`, `scripts/seed_showcase_teams.py`, `11` Retina PNGs, `13` assets total, `main` CI run `52128288503` PASS).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`); `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `auth/cli.py` lines `61, 65` uncovered (`92%`); live VPS OS hardening, Let's Encrypt DNS/TLS issuance, and off-site backups remain pending provisioning; explicit owner browser walkthrough confirmation for `/teams` & `agent-teams-light.png` not yet logged; UI footer displays `Level 18 • 4950 XP` until the next app bump.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`). License: Apache-2.0 (`ADR-0002`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic head `0005_agent_teams_tables` (`ADR-0004`).
- Cloud-First AI & VPS Hosting (`ADR-0007`), SSRF/egress policy (`ADR-0006`), `DESIGN V2` visual system.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and PR bodies (via `--body-file`) in **English**.
- Avoid standalone `#` comments inside interactive `zsh` snippets and avoid nested triple backticks in markdown bash blocks.
- Next milestone: choose **`v0.4.0-dev`** direction (usage ledger, TOTP MFA, isolated tool sandbox, or live VPS rollout).
