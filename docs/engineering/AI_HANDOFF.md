# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-28)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `a9692a6`, `apache-2.0`, 20 topics).
- Latest signed release: **`v0.3.0`** (`67bfd361e0a9893b4455c19f76e478f9f5e6eb21`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.3.0`).
- Previous signed releases (immutable): **`v0.2.0`** (`4c8d4fb`), **`v0.1.0`** (`c28ffe8`).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#27` (`02ad18c`): **Agent Teams** (Alembic `0005`, `modules/teams/`, `sequential`/`supervisor`, RBAC, `/teams`, CI coverage parity `8232e34`).
  - `#28` (`67bfd36`): Release prep `v0.3.0` (`4` manifests + `uv.lock`, theme-aware `<select>`, `CHANGELOG.md`, `README.md`, `scripts/seed_showcase_teams.py`, `11` Retina PNGs, `13` assets total, `main` CI run `52128288503` PASS).
  - `#29` (`a9692a6`): Close-out continuity docs for Mission 027 (`main` CI run `52299416781` PASS: `MySQL 8.4` `45s`, `Frontend` `44s`, `Backend` `15s`).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`); `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `auth/cli.py` lines `61, 65` uncovered (`92%`); live VPS OS hardening, Let's Encrypt DNS/TLS issuance, and off-site backups remain pending provisioning; explicit owner browser walkthrough confirmation for `/teams` & `agent-teams-light.png` not yet logged.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`). License: Apache-2.0 (`ADR-0002`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic head `0005_agent_teams_tables` (`ADR-0004`).
- Cloud-First AI & VPS Hosting (`ADR-0007`), SSRF/egress policy (`ADR-0006`), `DESIGN V2` visual system.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and PR bodies (via `--body-file`) in **English**.
- Avoid standalone `#` comments inside interactive `zsh` snippets and avoid nested triple backticks in markdown bash blocks.
- Keep inline `python3` snippets compatible with macOS `Python 3.9.6`.
- Active milestone: **Mission 028 — GitHub Center (`/github`, read-only)** (`feature/github-center`, PR #30 planned), followed by **Mission 029 — Security Center (`/security`)**.
