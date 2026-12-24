# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-24)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `ab65a30`, `apache-2.0`).
- Merged PRs: `#1` (`cf473d7`, author metadata & docs), `#2` (`ab65a30`, `apps/api` FastAPI core, security redaction, tests `97.60%` coverage, green CI run `51513394026`).
- Host: macOS `27.4` (`arm64`, Apple Silicon), Homebrew `7.0.21`, Git `2.54.0` (ED25519 SSH signing), `gh 2.108.0`, Node `v24.22.1`, pnpm `12.25.1`, `uv 0.13.14`, Docker `29.8.2`, `gitleaks`.
- MySQL pre-flight finding: both `mysql 26.10.0_1` and `mysql@8.4 8.4.13_1` are installed (`which mysql` resolves to `mysql@8.4`), port `3306` is free, `.env` is missing, and `/opt/homebrew/var/mysql` already exists with `23911` entries (dated `7 Dec`). Do not overwrite or initialize blindly.
- Known minor warning: `StarletteDeprecationWarning` regarding `httpx` in `starlette.testclient` (defer evaluation to maintenance step).

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`); `3.13` fallback.
- Local-first DB: Native Homebrew MySQL `8.4` (`ADR-0004`); `compose.yaml` alternative. On this maintainer workstation, Docker `mysql:8.4` runs on `127.0.0.1:3309` via `.env` to avoid conflicting with `/opt/homebrew/var/mysql` (`261000`, `acore_*`).
- Local-first AI: Demo Mode + LM Studio (`127.0.0.1:1234/v1`, Bionic Flint 24B); `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` (`ADR-0005`).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, and **detailed PR bodies** (via `--body-file`) in **English**.
- Next milestone: verify Mission 005 (`SQLAlchemy 2`, `Alembic`, `providers` & `audit_logs`, `/health/ready`, CI `mysql-migrations`) and safely audit `/opt/homebrew/var/mysql` before starting `mysql@8.4`.
