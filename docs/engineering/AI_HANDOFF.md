# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-25)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `5b7fa7c`, `apache-2.0`).
- Latest signed release: `v0.1.0 — Genesis` (`c28ffe8`, ED25519 SSH-signed tag, GitHub Release live).
- Merged PRs:
  - `#1` (`cf473d7`): Author metadata (`Internet Terminal Advanced Technologies Sp. z o.o.`) & docs links fix.
  - `#2` (`ab65a30`): `apps/api` FastAPI core, redaction, JSON logging, error envelopes, `97.60%` coverage.
  - `#3` (`4ea9c3d`): SQLAlchemy 2, Alembic `0001_initial_core_tables`, `providers` & `audit_logs`, `/health/ready`, `96.67%` coverage.
  - `#4` (`2a588ef`): Architecture Blueprint (`ARCHITECTURE.md`, `ERD.md`, `ADR-0006`, `THREAT_MODEL.md`), split `secret-check`/`secret-check-dir`.
  - `#5` (`24960d1`): `apps/web` monorepo scaffold (`Next.js 16.5.3`, `React 19.3.1`, `TypeScript 6.0.3`, `Tailwind 4.3.5`, `DESIGN V2` shell, `Vitest 5.1.2`).
  - `#6` (`34870d4`): Command Center (`/`) with 5-node Demo pipeline, Approval Gate Inspector, `⌘K` Command Palette, `@tanstack/react-query` diagnostics.
  - `#7` (`06155db`): Model Gateway (`DemoAdapter`, `LMStudioAdapter`, opt-in `OpenAICloudAdapter`, SSRF validator, env-var allowlist, `403 cloud_egress_denied`, `/models` UI).
  - `#8` (`81d093b`): Hotfix `009.1` — dev loopback CORS pairing, `nvidia/nemotron-3-nano-4b` default model sync.
  - `#9` (`565ae4b`): Agent Studio — Alembic `0002_agent_studio_tables`, least-privilege policy (`shell:exec` locked), CRUD + `dry-run`, `/agents` UI.
  - `#10` (`6e0b4ff`): `v0.1.0` Hardening — SHA-pinned GitHub Actions, `CHANGELOG.md` `[0.1.0]`, `SECURITY.md`, `ERD.md`, runtime FK fix (`NoReferencedTableError`), `ADR-0006` link restored.
  - `#11` (`c28ffe8`): Final `v0.1.0` docs sync, restored `THREAT_MODEL.md` & `DESIGN_V2_SUMMARY.md` links (`f7256db`); tagged `v0.1.0`.
  - `#12` (`318f571`): Upgraded `README.md` with adaptive dark/light SVG hero banners, Mermaid diagram, security table, Quickstart, and 5 Retina screenshots (`docs/assets/`).
  - `#13` (`4e62e3b`): `v0.2.0` Foundation — MySQL `8.4` integration tests (`repository.py` `79.34%`), `scripts/verify_release.py` + `make release-check`/`docs-check`/`api-test-mysql`, UI synced to `Level 10 • 1525 XP` & `v0.2.0-dev`.
  - `#14` (`4168895`): Workflows & Persistent Approval Gates — Alembic `0003_workflows_and_approvals` (`workflows`, `workflow_runs`, `approvals`), Kahn DAG validator, action allowlist, `SELECT ... FOR UPDATE` atomic decisions, PyMySQL `3819` handling, `LiveWorkflowsPanel` on `/`, CI run `51822637243` & `main` push run `51823263845` PASS.
  - `#15` (`4a905fb`): Audit Logs Explorer — strictly read-only `GET /api/v1/audit-logs` with filters, pagination, facets, read-time redaction, `/audit` UI (XSS regression covered), `Level 11 • 1950 XP`, CI PASS & `main` push run `51827471456` (`49s`).
  - `#16` (`62d4f3b`): Cloud-First Architecture — `ADR-0007` (superseding `ADR-0005`, amending `ADR-0006`), `ARCHITECTURE.md`, `THREAT_MODEL.md` (`T-02`, `T-08`, `T-11`, `T-14`), `README.md`, `AGENTFORGE_DEPLOYMENT_PROFILE` / `AGENTFORGE_OUTBOUND_SECRET_GUARD`, standalone `modules/providers/outbound_guard.py` + tests, UI synced to `Level 12 • 2150 XP`, CI PASS & `main` push run `51855279452` (`48s`).
  - `#17` (`5b7fa7c`): Cloud-First Gateway Execution — `AnthropicCloudAdapter` (`x-api-key`, `97%`), `GeminiCloudAdapter` (`x-goog-api-key`, regex model ID check, `90%`), `outbound_guard.py` wired into `ModelGatewayService.generate()` and `AgentService.dry_run()` (`400 outbound_secret_detected` + `matched_rules` audit), `make api-check` (`98 passed`, `93.56%`), CI run `51858592457` PASS (`Backend` `15s`, `MySQL 8.4` `39s`, `Frontend` `39s`).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`, kept intentionally without `httpx2`); `eslint@9.39.5` pinned for `eslint-config-next@16.5.3` peer compatibility; UI XP readout currently shows `Level 12 • 2375 XP` (sync to `Level 13 • 2625 XP` in Mission 017).

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`).
- Cloud-First AI & Hosting (`ADR-0007`, supersedes `ADR-0005`): Primary cloud trio **OpenAI**, **Anthropic**, **Google Gemini**; self-managed **VPS / Dedicated Server** target hosting with full local parity; preserve `DemoAdapter` (zero-key CI) and `LMStudioAdapter` (optional local fallback). Current runtime defaults remain `AGENTFORGE_DEPLOYMENT_PROFILE=local` and `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` until budgets (`T-11`) and auth/RBAC/TLS (`T-02`) complete.
- Model Gateway contract & SSRF/egress policy: `ADR-0006` (amended 2026-12-25).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets.
- Active milestone: **Mission 017 — Cloud Spend/Token Budgets & Model Routing (`ADR-0007`, Phase 2 — `T-11`)** (`feature/cloud-budgets-routing`, PR #18 planned).
