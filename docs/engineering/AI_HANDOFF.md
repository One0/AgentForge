# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-26)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `5808284`, `apache-2.0`).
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
  - `#13` (`4e62e3b`): `v0.2.0` Foundation — MySQL `8.4` integration tests (`repository.py` `79.34%`), `scripts/verify_release.py` + `make release-check`/`docs-check`/`api-test-mysql`.
  - `#14` (`4168895`): Workflows & Persistent Approval Gates — Alembic `0003_workflows_and_approvals`, Kahn DAG validator, action allowlist, `SELECT ... FOR UPDATE` atomic decisions, PyMySQL `3819` handling, `LiveWorkflowsPanel` on `/`.
  - `#15` (`4a905fb`): Audit Logs Explorer — strictly read-only `GET /api/v1/audit-logs`, `/audit` UI (XSS regression covered).
  - `#16` (`62d4f3b`): Cloud-First Architecture — `ADR-0007` (superseding `ADR-0005`, amending `ADR-0006`), `outbound_guard.py`.
  - `#17` (`5b7fa7c`): Cloud-First Gateway Execution — `AnthropicCloudAdapter`, `GeminiCloudAdapter`, `outbound_guard.py` wired into `generate()` and `dry-run`.
  - `#18` (`f469cac`): Cloud Spend/Token Budgets & Model Routing (`T-11`) — `budgets.py`, `usage_repository.py`, `routing.py`, `GET /api/v1/models/budget-status`.
  - `#19` (`8e05adc`): Auth/RBAC & Hardened Sessions (`T-02`) — Alembic `0004_auth_users_and_sessions`, stdlib `scrypt`, SHA-256 `HttpOnly` cookie sessions, CSRF check, persistent lockout (`429`), RBAC (`viewer` < `operator` < `admin`), `/login` UI.
  - `#20` (`ef58231`): Model Gateway Budget & Routing UI (`/models`) — live budget card, ordered fallback chain, per-request USD cap, cost/routing telemetry.
  - `#21` (`35649fb`): Workflow Studio (`/workflows`) — activated route, DAG template CRUD, run start/cancel, checkpoint/audit `<pre>`, full `approvals` history.
  - `#22` (`b8d47cc`): VPS Production Blueprint & Hardening (`T-14`) + `auth/cli.py` Tests (`92%`), `main` push run `51936895594` (`58s`) PASS.
  - `#23` (`5808284`): Local Docker Build & Encrypted Backup (`age v1.4.0`) Verification — `api` (`11.0s`, `303,962,299 B`) & `web` (`22.9s`, `400,817,989 B`) passed hardened `read_only` `uid=10001` smoke checks; fail-closed, live MySQL `8.4` dump (`9064 B` `.age`), `--verify-only`, and tamper rejection passed; `make release-check` PASS (`112 passed`, `93.07%`; `Vitest` `17/17` / `43/43`); `gitleaks` `59 commits` clean; CI run `51938687966` PASS (`Backend` `20s`, `Frontend` `38s`, `MySQL 8.4` `48s`).
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`, kept intentionally without `httpx2`); `auth/cli.py` lines `61, 65` uncovered; `eslint@9.39.5` pinned for `eslint-config-next@16.5.3` peer compatibility; local Docker images built for `arm64/linux` (`amd64` buildx, `@sha256:` pinning, full HTTP container startup, and scratch DB restore drill remain pre-rollout VPS gates).

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`).
- Cloud-First AI & Hosting (`ADR-0007`, supersedes `ADR-0005`): Primary cloud trio **OpenAI**, **Anthropic**, **Google Gemini**; self-managed **VPS / Dedicated Server** target hosting with **Caddy** TLS reverse proxy and **`age`**-encrypted MySQL backups; preserve `DemoAdapter` and `LMStudioAdapter`. Current runtime defaults remain `AGENTFORGE_DEPLOYMENT_PROFILE=local`, `AGENTFORGE_ALLOW_CLOUD_EGRESS=false`, and `AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=false`.
- Model Gateway contract & SSRF/egress policy: `ADR-0006` (amended 2026-12-25).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets.
- Active milestone: **Mission 023 — Release `v0.2.0` Prep, Browser Walkthrough & Signed Tag** (`chore/release-v020`, PR #24 planned).
