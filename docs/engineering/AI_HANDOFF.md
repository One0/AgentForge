# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-26)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `4c8d4fb`, `apache-2.0`, updated description & 20 topics).
- Latest signed release: **`v0.2.0`** (`4c8d4fbd0577a08d0cf398842b37071352b44847`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.2.0`).
- Previous signed release: `v0.1.0 — Genesis` (`c28ffe8`, ED25519 SSH-signed tag).
- Merged PRs:
  - `#1`–`#12`: `v0.1.0` genesis stack, `ModelGatewayService`, Agent Studio (`0002`), SHA-pinned CI, `README.md` v1 banners/screenshots.
  - `#13` (`4e62e3b`): MySQL `8.4` integration suite (`make api-test-mysql`) + `scripts/verify_release.py` (`make release-check`).
  - `#14` (`4168895`): Workflows & Persistent Approval Gates (`0003_workflows_and_approvals`, Kahn DAG, atomic `SELECT ... FOR UPDATE`, `LiveWorkflowsPanel`).
  - `#15` (`4a905fb`): Read-only Audit Logs Explorer (`/audit`, XSS regression covered).
  - `#16` (`62d4f3b`): Cloud-First Architecture (`ADR-0007`, `outbound_guard.py`).
  - `#17` (`5b7fa7c`): `AnthropicCloudAdapter`, `GeminiCloudAdapter`, `outbound_guard.py` wired into `generate()` and `dry-run`.
  - `#18` (`f469cac`): Cloud Spend/Token Budgets & Model Routing (`T-11`, `GET /api/v1/models/budget-status`).
  - `#19` (`8e05adc`): Auth/RBAC & Hardened Sessions (`T-02`, `0004_auth_users_and_sessions`, stdlib `scrypt`, `HttpOnly` sessions, CSRF, lockout `429`, `/login`).
  - `#20` (`ef58231`): Model Gateway Budget & Routing UI (`/models`).
  - `#21` (`35649fb`): Workflow Studio (`/workflows` DAG CRUD, run start/cancel, approvals history).
  - `#22` (`b8d47cc`): VPS Production Blueprint (`T-14`: `compose.prod.yaml`, Dockerfiles, Caddy, `.env.prod.example`, `age` backup/restore scripts, `auth/cli.py` tests `92%`).
  - `#23` (`5808284`): Local hardened `docker build` (`arm64/linux`, `uid=10001`, `read_only`) & `age v1.4.0` encrypted backup/verify/tamper verification.
  - `#24` (`4c8d4fb`): Release prep `v0.2.0` (4 manifests + `uv.lock` bumped to `0.2.0`, `CHANGELOG.md`, `README.md`, 6-route browser walkthrough, `main` CI run `51942561296` PASS, `make api-test-mysql` `78.58%`, `make release-check` `112` API tests `93.07%` / `43` Vitest tests, `gitleaks` `61 commits` clean).
- Active branch `docs/v020-showcase-screenshots` (PR #25 planned): adds `scripts/seed_showcase_agents.py`, `scripts/capture_screenshots.py`, refreshes both SVG hero banners (`v0.2.0 · CLOUD-FIRST`), captures 8 Retina `2880x1800` screenshots covering all 6 routes + Light mode + `Cmd+K`, and updates `README.md` Preview showcase (`DOCS_CHECK`: `25` `.md`, `10` assets, `0` issues).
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
- Active milestone: **Mission 024 — Agent Studio Showcase Seed, Retina Screenshots & README Refresh** (`docs/v020-showcase-screenshots`, PR #25 planned).
