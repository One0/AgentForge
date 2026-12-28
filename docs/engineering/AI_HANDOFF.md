# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-28)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `9aac7e0`, `apache-2.0`, 20 topics).
- Latest signed release: **`v0.3.0`** (`67bfd361e0a9893b4455c19f76e478f9f5e6eb21`, ED25519 SSH-signed tag, GitHub Release live).
- Previous signed releases (immutable): **`v0.2.0`** (`4c8d4fb`), **`v0.1.0`** (`c28ffe8`).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#28` (`67bfd36`): Release prep `v0.3.0` (`main` CI run `52128288503` PASS).
  - `#29` (`a9692a6`): Close-out continuity docs for Mission 027 (`main` CI run `52299416781` PASS).
  - `#30` (`527b2e1`): **GitHub Center** (`/github`, read-only `demo` + opt-in `live` `api.github.com`, `main` CI run `52306381284` PASS).
  - `#31` (`9aac7e0`): **Security Center** (`/security`, posture checks, redacted MySQL telemetry `95%`, in-memory `scan-preview`, `.env.example` GitHub vars, CI coverage parity, `main` CI run `52310958637` PASS). Live smoke verified: `pass=5, warn=3, fail=0, info=0`, `alerts_24h=6`, `scan-preview` blocked `github_token` without persisting or echoing.
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`); `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `auth/cli.py` lines `61, 65` uncovered (`92%`); manual browser walkthrough confirmation pending for `/security`, `/github`, and `/teams`.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`). License: Apache-2.0 (`ADR-0002`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic head `0005_agent_teams_tables` (`ADR-0004`).
- Cloud-First AI & VPS Hosting (`ADR-0007`), SSRF/egress policy (`ADR-0006`), `DESIGN V2` visual system.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and PR bodies (via `--body-file`) in **English**.
- Avoid standalone `#` comments inside interactive `zsh` snippets, avoid nested triple backticks in markdown bash blocks, and never combine a `|` pipe with `<<'PY'` in `zsh` (use `python3 -c` instead).
- Keep inline `python3` snippets compatible with macOS `Python 3.9.6`.
- Active milestone: **Mission 030 — Split `AGENTFORGE_ALLOW_GITHUB_EGRESS`** (`feature/split-github-egress`, PR #32 planned).
