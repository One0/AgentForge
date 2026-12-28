# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-28)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `c2e3346`, `apache-2.0`, 20 topics).
- Latest signed release: **`v0.4.0`** (`c2e334621f2d41073b0ccce251b2224a6c5793a2`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.4.0`).
- Previous signed releases (immutable): **`v0.3.0`** (`67bfd36`), **`v0.2.0`** (`4c8d4fb`), **`v0.1.0`** (`c28ffe8`).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#30` (`527b2e1`): **GitHub Center** (`/github`, read-only `demo` + opt-in `live` `api.github.com`, `main` CI run `52306381284` PASS).
  - `#31` (`9aac7e0`): **Security Center** (`/security`, posture checks, redacted MySQL telemetry `95%`, in-memory `scan-preview`, `.env.example` GitHub vars, CI coverage parity, `main` CI run `52310958637` PASS).
  - `#32` (`ad031da`): Split **`AGENTFORGE_ALLOW_GITHUB_EGRESS`** from `AGENTFORGE_ALLOW_CLOUD_EGRESS` (`main` CI run `52348587106` PASS).
  - `#33` (`c2e3346`): Release prep **`v0.4.0`** (`4` manifests + `uv.lock`, `15` Retina PNGs + `2` SVG banners, `CHANGELOG.md`, `README.md`, `main` CI run `52351481833` PASS; tag `v0.4.0` signed & released).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`); `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `auth/cli.py` lines `61, 65` uncovered (`92%`); live VPS OS hardening, DNS/TLS issuance, and off-site backups remain pending provisioning; UI footer still shows `Level 19 • 5950 XP` (update in Mission 032); explicit owner visual review of new PNGs & `9`-route walkthrough not yet logged.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`). License: Apache-2.0 (`ADR-0002`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic head `0005_agent_teams_tables` (`ADR-0004`).
- Cloud-First AI & VPS Hosting (`ADR-0007`), SSRF/egress policy (`ADR-0006`), `DESIGN V2` visual system.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and PR bodies (via `--body-file`) in **English**.
- Avoid standalone `#` comments inside interactive `zsh` snippets, avoid nested triple backticks in markdown bash blocks, and never combine a `|` pipe with `<<'PY'` in `zsh` (use `python3 -c` instead).
- Keep inline `python3` snippets compatible with macOS `Python 3.9.6`.
- Active milestone: Close-out **Mission 031** docs (`docs/close-mission-031`, **PR #34**), then select **Mission 032 (`v0.5.0-dev`)**.
