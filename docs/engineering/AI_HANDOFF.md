# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-25)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `6e0b4ff`, `apache-2.0`).
- Merged PRs:
  - `#1` (`cf473d7`): Author metadata (`Internet Terminal Advanced Technologies Sp. z o.o.`) & docs links fix.
  - `#2` (`ab65a30`): `apps/api` FastAPI core, redaction, JSON logging, error envelopes, `97.60%` coverage, green CI (`51513394026`).
  - `#3` (`4ea9c3d`): SQLAlchemy 2, Alembic `0001_initial_core_tables`, `providers` & `audit_logs`, `/health/ready`, `96.67%` coverage, green CI (`51517070611`).
  - `#4` (`2a588ef`): Architecture Blueprint (`ARCHITECTURE.md`, `ERD.md`, `ADR-0006`, `THREAT_MODEL.md`), split `secret-check`/`secret-check-dir`, 5 Mermaid diagrams verified.
  - `#5` (`24960d1`): `apps/web` monorepo scaffold (`Next.js 16.5.3`, `React 19.3.1`, `TypeScript 6.0.3`, `Tailwind 4.3.5`, `DESIGN V2` shell, `Vitest 5.1.2`, `eslint@9.39.5` clean peers, 3-job CI `51561574297`).
  - `#6` (`34870d4`): Command Center (`/`) with 5-node Demo pipeline, Approval Gate Inspector, `⌘K` Command Palette, `@tanstack/react-query` diagnostics, manual browser check PASS, 3-job CI (`51565869292`).
  - `#7` (`06155db`): Model Gateway (`DemoAdapter`, `LMStudioAdapter`, opt-in `OpenAICloudAdapter`, SSRF validator, env-var allowlist, `403 cloud_egress_denied`, redacted audit events, `/models` UI, 3-job CI `51571784836`).
  - `#8` (`81d093b`): Hotfix `009.1` — dev loopback CORS pairing (`localhost:3000` + `127.0.0.1:3000` outside production), `nvidia/nemotron-3-nano-4b` default model sync, 3-job CI (`51697714136`).
  - `#9` (`565ae4b`): Agent Studio — Alembic `0002_agent_studio_tables` (`agents`, `agent_runs`), least-privilege permission policy (`shell:exec` locked), CRUD + bounded `dry-run` via `ModelGatewayService`, `/agents` UI, `T-03` updated, 3-job CI (`51768358666`).
  - `#10` (`6e0b4ff`): `v0.1.0` Hardening — CI GitHub Actions pinned to verified 40-char commit SHAs (zero Node.js 20 warnings), `CHANGELOG.md` `[0.1.0]`, `SECURITY.md`, `ERD.md`, UI `v0.1.0` label, runtime FK fix (`NoReferencedTableError`), `ADR-0006` link restored, 3-job CI (`51770439028`).
- Full live E2E verification (`SMOKE 01–12`) passed on 2026-12-25: Docker `agentforge-mysql` (`healthy`), `/health/ready`, `nvidia/nemotron-3-nano-4b`, CORS loopback pair, `403 cloud_egress_denied`, LM Studio (`27ms`, `audit_persisted=True`), `400` on `shell:exec`, and Agent CRUD + `dry-run` + prompt redaction + `DELETE`/`404` cleanup.
- Known non-blocking notes: `eslint@9.39.5` pinned for `eslint-config-next@16.5.3` peer compatibility; `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`); `modules/agents/repository.py` coverage ~`54%` (overall suite ~`89.89%` pre-FK test) — good target for `v0.2.0` MySQL integration tests.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`).
- Local-first AI: Demo Mode + LM Studio (`127.0.0.1:1234/v1`, `nvidia/nemotron-3-nano-4b`); `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` (`ADR-0005`).
- Model Gateway contract & SSRF/egress policy: `ADR-0006`.
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets.
- Current action: merge `docs/release-v010-record` (PR #11), then cut ED25519-signed tag `v0.1.0` and GitHub Release `v0.1.0` (`Genesis`).
