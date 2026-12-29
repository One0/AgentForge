# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-29)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `bc84129`, `apache-2.0`, 20 topics).
- Latest signed release: **`v0.4.0`** (`c2e334621f2d41073b0ccce251b2224a6c5793a2`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.4.0`).
- Previous signed releases (immutable): **`v0.3.0`** (`67bfd36`), **`v0.2.0`** (`4c8d4fb`), **`v0.1.0`** (`c28ffe8`).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#31` (`9aac7e0`): **Security Center** (`/security`, `main` CI run `52310958637` PASS).
  - `#32` (`ad031da`): Split **`AGENTFORGE_ALLOW_GITHUB_EGRESS`** from `AGENTFORGE_ALLOW_CLOUD_EGRESS` (`main` CI run `52348587106` PASS).
  - `#33` (`c2e3346`): Release prep **`v0.4.0`** (`main` CI run `52351481833` PASS; tag `v0.4.0` signed & released).
  - `#34` (`f97825a`): Close-out continuity docs for Mission 031 (`main` CI run `52377081670` PASS).
  - `#35` (`bc84129`): **Developer Journey** (`/journey`, standalone-safe data snapshot, parity test vs `PROGRESS.md`, `Level 20 • 6200 XP`, `main` CI run `52501961076` PASS).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`); `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `auth/cli.py` lines `61, 65` uncovered (`92%`); `225 XP` historical rollup delta between collapsed `001–024` table rows (`5975 XP`) and verified header (`6450 XP` after Mission 032); explicit owner visual review not yet logged for `/journey`, `/security`, `/github`, `/teams`.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`). License: Apache-2.0 (`ADR-0002`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic head `0005_agent_teams_tables` (`ADR-0004`).
- Cloud-First AI & VPS Hosting (`ADR-0007`), SSRF/egress policy (`ADR-0006`), `DESIGN V2` visual system.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and PR bodies (via `--body-file`) in **English**.
- Avoid standalone `#` comments inside interactive `zsh` snippets, avoid nested triple backticks in markdown bash blocks, and never combine a `|` pipe with `<<'PY'` in `zsh` (use `python3 -c` instead).
- Keep inline `python3` snippets compatible with macOS `Python 3.9.6`.
- Active milestone: **Mission 033 — `Settings` (`/settings`)** (`feature/settings-page`, PR #36 planned), activating the final planned navigation item.
