# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-25)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `565ae4b`, `apache-2.0`).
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
- End-to-end live verification on maintainer workstation (2026-12-25): Docker `agentforge-mysql` (`mysql:8.4`) `healthy` on `127.0.0.1:3309`; `/health/ready` `ready: true`; LM Studio (`Bionic`, `nvidia/nemotron-3-nano-4b`) `status: ok`, `latency_ms: 22`, `audit_persisted: true`; Alembic `0002_agent_studio_tables (head)` indexes verified.
- Known non-blocking notes: GitHub Actions Node.js 20 deprecation notices (`checkout@v4`, `setup-uv@v6`, `setup-node@v4`, `pnpm/action-setup@v4` — targeted in Mission 011), `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`), `eslint@9.39.5` deprecated (intentional for `eslint-config-next@16.5.3` peer compatibility).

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
- Communicate with owner in **Polish**; write all code, docs, UI, commits, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets.
- Active milestone: **Mission 011 — `v0.1.0` Hardening & Release Readiness** (CI SHA pinning + Node 24 actions, dependency/link/security checks, live Agent Studio smoke, release docs prep).
