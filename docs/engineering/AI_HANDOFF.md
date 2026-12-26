# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-26)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `35649fb`, `apache-2.0`).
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
  - `#16` (`62d4f3b`): Cloud-First Architecture — `ADR-0007` (superseding `ADR-0005`, amending `ADR-0006`), `ARCHITECTURE.md`, `THREAT_MODEL.md` (`T-02`, `T-08`, `T-11`, `T-14`), `README.md`, `AGENTFORGE_DEPLOYMENT_PROFILE` / `AGENTFORGE_OUTBOUND_SECRET_GUARD`, standalone `outbound_guard.py` + tests, UI synced to `Level 12 • 2150 XP`, CI PASS & `main` push run `51855279452` (`48s`).
  - `#17` (`5b7fa7c`): Cloud-First Gateway Execution — `AnthropicCloudAdapter` (`x-api-key`, `97%`), `GeminiCloudAdapter` (`x-goog-api-key`, regex model ID check, `90%`), `outbound_guard.py` wired into `generate()` and `dry-run` (`400 outbound_secret_detected`), `make api-check` (`98 passed`, `93.56%`), CI run `51858592457` & `main` push run `51859084217` (`48s`) PASS.
  - `#18` (`f469cac`): Cloud Spend/Token Budgets & Model Routing (`T-11`) — `budgets.py` (`200000` tok / `$2.00` UTC daily defaults, reference pricing), `usage_repository.py` (`audit_logs` aggregation), `routing.py` (transient-only fallback, disabled by default), `GET /api/v1/models/budget-status` verified live, `make api-test-mysql` (`80.18%`), CI PASS & `main` push run `51861618552` (`48s`).
  - `#19` (`8e05adc`): Auth/RBAC & Hardened Sessions (`T-02`) — Alembic `0004_auth_users_and_sessions` (`users`, `auth_sessions`, `auth_login_attempts`), stdlib `scrypt`, SHA-256 `HttpOnly` cookie sessions (`Secure` in `cloud`+`prod`), Origin/Referer CSRF check, persistent IP rate limit/lockout (`429`), centralized RBAC (`viewer` < `operator` < `admin`), `bootstrap-admin` CLI, `/login` UI, `SessionStatusBadge`, `credentials: "include"` on `/api/v1/*`, `AUTH_SMOKE 01–07` PASS, full `make release-check` PASS (`108` API tests `91.76%`, `36/36` web tests), CI PASS & `main` push run `51865322811` (`51s`).
  - `#20` (`ef58231`): Model Gateway Budget & Routing UI (`/models`) — live Daily Cloud Budget (UTC) card (`GET /api/v1/models/budget-status`), ordered cloud fallback chain checkboxes, optional per-request USD cap, cost/routing telemetry in generation results, `make release-check` PASS (`39/39` web tests, Turbopack `475ms`), `gitleaks` `52 commits` clean, CI run `51866469980` & `main` push run `51867259235` (`48s`) PASS.
  - `#21` (`35649fb`): Workflow Studio (`/workflows`) — activated `workflow-studio` in `navigation.ts`, added `deleteWorkflow()` and `fetchApprovals()` to `workflows-client.ts`, built sequential DAG template CRUD, run start/cancel, checkpoint/audit `<pre>` trace, and full `approvals` history with status/limit filters and RBAC hints, `make release-check` PASS (`17/17` / `43/43` web tests, Turbopack `169ms`, `8/8` static routes), `gitleaks` `54 commits` clean, CI run `51869702906` PASS (`Backend` `19s`, `MySQL 8.4` `50s`, `Frontend` `30s`).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`, kept intentionally without `httpx2`); `auth/cli.py` at `0%` unit coverage (targeted in Mission 021); `eslint@9.39.5` pinned for `eslint-config-next@16.5.3` peer compatibility; UI XP readout currently shows `Level 15 • 3375 XP` (sync to `Level 16 • 3600 XP` in Mission 021).

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`).
- Cloud-First AI & Hosting (`ADR-0007`, supersedes `ADR-0005`): Primary cloud trio **OpenAI**, **Anthropic**, **Google Gemini**; self-managed **VPS / Dedicated Server** target hosting with full local parity; preserve `DemoAdapter` (zero-key CI) and `LMStudioAdapter` (optional local fallback). Current runtime defaults remain `AGENTFORGE_DEPLOYMENT_PROFILE=local`, `AGENTFORGE_ALLOW_CLOUD_EGRESS=false`, and `AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=false`.
- Model Gateway contract & SSRF/egress policy: `ADR-0006` (amended 2026-12-25).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets.
- Active milestone: **Mission 021 — VPS Production Blueprint & Hardening (`T-14`) + `auth/cli.py` Tests** (`feature/vps-hardening-cli-tests`, PR #22 planned).
