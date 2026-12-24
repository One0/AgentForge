# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-24)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `2a588ef`, `apache-2.0`).
- Merged PRs:
  - `#1` (`cf473d7`): Author metadata (`Internet Terminal Advanced Technologies Sp. z o.o.`) & docs links fix.
  - `#2` (`ab65a30`): `apps/api` FastAPI core, redaction, JSON logging, error envelopes, `97.60%` coverage, green CI (`51513394026`).
  - `#3` (`4ea9c3d`): SQLAlchemy 2, Alembic `0001_initial_core_tables`, `providers` & `audit_logs`, `/health/ready`, `96.67%` coverage, green CI (`51517070611`, `Backend` `19s` + `MySQL 8.4` `28s`).
  - `#4` (`2a588ef`): Architecture Blueprint (`ARCHITECTURE.md`, `ERD.md`, `ADR-0006`, `THREAT_MODEL.md`), split `secret-check`/`secret-check-dir`, `DOCS_CHECK: PASS`, 5 Mermaid diagrams visually verified, green CI (`Backend` `18s` + `MySQL 8.4` `44s`).
- Local DB on maintainer workstation: Docker `mysql:8.4` running on `127.0.0.1:3309` via gitignored `.env` (`chmod 600`) to avoid colliding with `/opt/homebrew/var/mysql` (`261000`, `acore_*`).
- Known non-blocking warnings: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`) and GitHub Actions Node.js 20 deprecation notice (`actions/checkout@v4`, `astral-sh/setup-uv@v6`).

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`).
- Local-first AI: Demo Mode + LM Studio (`127.0.0.1:1234/v1`, Bionic Flint 24B); `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` (`ADR-0005`).
- Model Gateway contract & SSRF/egress policy: `ADR-0006`.
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets.
- Key security backlog before `Mission 009` (`Model Gateway`): implement SSRF validation and `api_key_env_var` allowlisting per `ADR-0006` and `THREAT_MODEL.md` (`T-10`).
- Current milestone: **Mission 007 — The Forge Foundation** (`apps/web` with root `pnpm-workspace.yaml`, verified npm versions, Next.js App Router, TypeScript `strict`, Tailwind CSS, `DESIGN V2` shell, `Vitest`, frontend CI job).
