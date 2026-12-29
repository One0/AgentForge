# Changelog

All notable changes to AgentForge will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.5.0] - 2026-12-29

### Added
- **Developer Journey (`/journey`, `#35`):** Added standalone-safe typed snapshot (`apps/web/src/features/developer-journey/journey-data.ts`) capturing Level 20, verified XP (`6700 XP` across `Missions 001–033 + 009.1`), published ED25519-signed releases, mission timeline, and `32` internal AgentForge achievements (distinct from official GitHub Achievements). Added `DESIGN V2` Dark/Light UI with KPI cards, explicit `Audit Note` surfacing the historical `+225 XP` rollup delta in collapsed `001–024` summary rows, era/category filters, search, `safeGitHubUrl`-validated links, `developer-journey.test.tsx`, and `journey-data.test.ts` parity test against `docs/missions/PROGRESS.md`.
- **Settings (`/settings`, `#36`):** Activated the final planned navigation item (`11/11` navigation items active; `13/13` static routes incl. `/_not-found`). Extended `preferences-store.ts` with `agentforge.github-default-mode` (`"demo" | "live"`, defaulting to `"demo"`), `resetPreferences()`, and cross-tab `localStorage` clear handling (`event.key === null`). Connected `GitHub Center` to read its default mode from `preferences-store.ts` while preserving per-view overrides. Added read-only runtime diagnostics (`fetchApiReadiness`, `fetchSystemStatus`, `fetchSecurityOverview`, `publicEnv` with boolean-only key presence and independent offline fallback), server-side `.env` boundary notice, `preferences-store.test.ts`, and `settings-panel.test.tsx`.
- **Retina Showcase Refresh (`#37`):** Extended `scripts/capture_screenshots.py` with Dark/Light Retina screenshots for `/journey` and `/settings` (`19` PNGs + `2` updated `v0.5.0` SVG hero banners = `21` assets covering all `11` active routes).

### Changed
- Updated `GitHub Center` `User-Agent` to `AgentForge-GitHubCenter/0.5.0`, synced UI progress labels (`Level 20 • 6700 XP`), roadmap snapshot (`v0.1.0 → v0.5.0`), and `demo-data.ts` (`031` -> `done`, adds `034` active), and bumped version across all 4 manifests and `apps/api/uv.lock` from `0.4.0` to `0.5.0`.

### Security
- Maintained strict read-only configuration boundaries in `/settings`: no `.env`, API keys, GitHub PATs, database passwords, or egress flags can be modified from the browser; credential presence is displayed as boolean indicators only.

## [0.4.0] - 2026-12-28

### Added
- **GitHub Center (`/github`, `#30`):** Added strictly read-only `modules/github/` (`GET /api/v1/github/overview`) supporting deterministic offline `DEMO SNAPSHOT` mode and opt-in `live` reads against `https://api.github.com` (`follow_redirects=False`, SSRF allowlist, `owner/repo` slug validation, `https://github.com` link sanitization, HTTP error mapping), RBAC (`viewer`; mutations fail closed to `admin`), Zod-validated `github-client.ts`, `/github` UI (`Pull Requests`, `CI Workflows`, `Releases`), and read-only policy banner (`git:push` and `git:merge` remain locked).
- **Security Center (`/security`, `#31`):** Added zero-egress `modules/security/` exposing `GET /api/v1/security/overview` (fail-closed posture checks, least-privilege allowlist/blocklist matrices across agents, workflows, `ALLOWED_API_KEY_ENV_VARS`, and secret guard rules, plus redacted aggregate MySQL `8.4` telemetry with graceful DB-unavailable degradation) and in-memory `POST /api/v1/security/scan-preview` (`persisted=false`, matched rule names only, max `16,000` chars). Added `test_security.py`, `test_security_mysql_integration.py` (with `--cov=agentforge_api.modules.security.repository` parity in `Makefile` and `.github/workflows/ci.yml`), `security-client.ts`, and `/security` UI.
- **Retina Showcase Refresh (`#33`):** Extended `scripts/capture_screenshots.py` to capture Dark/Light Retina screenshots for `/github` and `/security` (`15` PNGs + `2` updated `v0.4.0` SVG hero banners across all `9` active routes).

### Changed
- **Independent GitHub vs. Cloud LLM Egress (`#32`):** Added `AGENTFORGE_ALLOW_GITHUB_EGRESS=false` in `core/config.py` and `.env.example`, decoupling live `api.github.com` reads (`403 github_egress_denied`) from `AGENTFORGE_ALLOW_CLOUD_EGRESS` (dedicated to cloud LLM adapters). Updated `Security Center` to report `Cloud LLM Egress Gate` separately from `GitHub Live Egress` (`pass` / `info READ-ONLY`), verified in both cross-flag directions.
- Documented optional `AGENTFORGE_GITHUB_*` settings in `.env.example` and exported `list_secret_guard_rules()` from `modules/providers/outbound_guard.py`.
- Updated `GitHub Center` `User-Agent` to `AgentForge-GitHubCenter/0.4.0`, synced UI progress labels (`Level 19 • 5950 XP`) and roadmap snapshot (`v0.1.0 → v0.4.0`), and bumped version across all 4 manifests and `apps/api/uv.lock` from `0.3.0` to `0.4.0`.

### Security
- Verified zero secret exposure in `GitHub Center` (`token_configured` boolean only) and `Security Center` (`scan-preview` returns rule names only without persisting or echoing input; telemetry excludes usernames, IPs, `actor_id`, and `details_json`), alongside `gitleaks` history scans.

## [0.3.0] - 2026-12-26

### Added
- **Agent Teams (`0005_agent_teams_tables`, `/teams`):** Added reversible MySQL `8.4` tables `agent_teams`, `agent_team_members` (`UNIQUE(team_id, agent_id)`, `FK CASCADE`), and `agent_team_runs` with `CHECK` constraints for modes, roles, turn/token/timeout bounds, and status values.
- **Multi-Agent Orchestration & RBAC (`modules/teams/`):** Added `sequential` (ascending `step_order`) and `supervisor` (`plan` -> `specialists` -> `synthesis`) execution routed through `ModelGatewayService` (inheriting `outbound_guard.py`, SSRF guards, cloud egress gates, and UTC spend budgets), centralized RBAC (`viewer` / `operator` / `admin`), redacted `transcript_summary_json` metadata, and REST endpoints `/api/v1/teams*`.
- **Agent Teams UI & Test Parity:** Activated `/teams` in navigation with Zod-validated `teams-client.ts` (`credentials: "include"`), `AgentTeams` workspace widget, `test_teams.py`, `test_teams_mysql_integration.py` (added to both `Makefile` and `.github/workflows/ci.yml` `--cov` gates), `teams-client.test.ts`, and `agent-teams.test.tsx`.
- **Showcase Scripts & Retina Assets (`#25`, `#28`):** Added stdlib-only idempotent seed scripts (`scripts/seed_showcase_agents.py`, `scripts/seed_showcase_teams.py`), reproducible Playwright screenshot generator (`scripts/capture_screenshots.py`), updated dark/light hero SVG banners (`v0.3.0 · CLOUD-FIRST`), and 11 Retina screenshots covering all 7 active routes, Light mode, sequential team runs, and `⌘K`.

### Changed
- **Multi-Arch `@sha256:` Base-Image Pinning (`#26`, `T-14`):** Pinned all 7 image references (`python:3.14-slim`, `ghcr.io/astral-sh/uv:0.13`, `node:24-slim`, `mysql:8.4`, `caddy:2`) across `apps/api/Dockerfile`, `apps/web/Dockerfile`, and `compose.prod.yaml` to verified `linux/amd64` + `linux/arm64` manifest index digests.
- Updated `<select>` elements in `apps/web/src/widgets/agent-teams/agent-teams.tsx` to use theme-aware `DESIGN V2` tokens across Dark and Light modes.
- Bumped version across all 4 manifests and `apps/api/uv.lock` from `0.2.0` to `0.3.0`.

### Security
- Completed local VPS pre-rollout verification gate (`#26`): pinned `caddy:2` `caddy validate`, `linux/amd64` `docker buildx` builds (`api` and `web`), hardened HTTP container smoke (`--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges`, `cloud` + `production`: `401` APIs, `404` `/docs`, origin-scoped CSP, all 6 `v0.2.0` web routes `200`), and a scratch `age` restore drill matching `0004` across all 11 MySQL `8.4` tables.
- Live VPS OS hardening, Let's Encrypt DNS/TLS issuance, and off-site backups remain pre-deployment gates in `docs/deployment/VPS_HARDENING_CHECKLIST.md`.

## [0.2.0] - 2026-12-26

### Added
- **MySQL 8.4 Integration Tests & Release Automation:** Added `mysql_integration` test suite (`make api-test-mysql` with >= 75% branch coverage gate) and stdlib `scripts/verify_release.py` (`make release-check`, `make docs-check`).
- **Workflows & Persistent Approval Gates (`0003_workflows_and_approvals`):** Added `workflows`, `workflow_runs`, and `approvals` tables, Kahn DAG validation, least-privilege workflow action allowlists, atomic `SELECT ... FOR UPDATE` approval decisions, PyMySQL `3819` handling, `LiveWorkflowsPanel` on `/`, and full **Workflow Studio** (`/workflows`) with DAG CRUD, run start/cancel, checkpoint/audit traces, and filterable approvals history.
- **Audit Logs Explorer (`/audit`):** Added strictly read-only `GET /api/v1/audit-logs` with filters, pagination, facets, and read-time redaction, plus an XSS-tested `/audit` UI.
- **Cloud-First AI Trio (`ADR-0007`):** Added `AnthropicCloudAdapter` (`x-api-key`) and `GeminiCloudAdapter` (`x-goog-api-key`, validated model IDs) alongside `OpenAICloudAdapter`, `DemoAdapter`, and `LMStudioAdapter`.
- **Cloud Spend Budgets & Routing (`T-11`):** Added fail-closed daily UTC token/USD budgets (`200000` tokens / `$2.00` approximate reference rates backed by `audit_logs`), `GET /api/v1/models/budget-status`, transient-only fallback routing (disabled by default), and live `/models` budget card, fallback selector, per-request USD cap, and cost/routing telemetry.
- **Auth/RBAC & Hardened Sessions (`T-02`, `0004_auth_users_and_sessions`):** Added `users`, `auth_sessions`, and `auth_login_attempts`, stdlib `scrypt` password hashing, opaque SHA-256 `HttpOnly` cookie sessions (`Secure` in `cloud` + `production`), Origin/Referer CSRF validation, persistent throttling/lockout (`429`), centralized RBAC (`viewer` < `operator` < `admin`), `bootstrap-admin` CLI with unit tests (`92%` coverage), `/login` UI, `SessionStatusBadge`, and `credentials: "include"` on `/api/v1/*`.
- **VPS Production Blueprint (`T-14`):** Added `.dockerignore`, multi-stage non-root (UID `10001`) Dockerfiles (`apps/api/Dockerfile`, `apps/web/Dockerfile` with Next.js `output: "standalone"`), isolated `compose.prod.yaml` (`db_net`, `edge_net`, `egress_net`, Caddy-only `80`/`443`), `deploy/vps/Caddyfile`, tracked `deploy/vps/.env.prod.example` (`.env.prod` remains ignored), `age`-encrypted MySQL backup/restore scripts (`scripts/backup_mysql.sh`, `scripts/restore_mysql.sh`), `docs/deployment/VPS_HARDENING_CHECKLIST.md`, `make auth-bootstrap`, and `make compose-prod-validate`.
- **README & Visual Assets:** Added adaptive dark/light SVG hero banners and 5 Retina workspace screenshots under `docs/assets/`.

### Changed
- Adopted `ADR-0007` (Cloud-First, Local-Capable AI & self-managed VPS hosting), superseding `ADR-0005` and amending `ADR-0006`; runtime defaults remain `AGENTFORGE_DEPLOYMENT_PROFILE=local`, `AGENTFORGE_ALLOW_CLOUD_EGRESS=false`, `AGENTFORGE_OUTBOUND_SECRET_GUARD=true`, and `AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=false`.
- Updated `apps/web/next.config.ts` with `output: "standalone"` and origin-scoped production `connect-src` CSP (preserving loopback origins in dev/default builds).
- Enabled `allow_credentials=True` on CORS (wildcard `*` remains forbidden) to support cookie-based sessions across web and API.
- Bumped version across all 4 manifests and `apps/api/uv.lock` from `0.1.0` to `0.2.0`.

### Security
- Wired `providers/outbound_guard.py` into cloud `generate()` and agent `dry-run` paths to block high-confidence secrets (`400 outbound_secret_detected`, rule-name-only logging).
- Verified local hardened `docker build` + runtime smoke (`--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges`, `uid=10001`, no `.env` baked in) for both `api` and `web` images (`arm64/linux`), and verified `age v1.4.0` encrypted backup fail-closed checks, live MySQL `8.4` dump, `--verify-only`, and tamper rejection.
- Pre-rollout VPS gates remain documented in `docs/deployment/VPS_HARDENING_CHECKLIST.md`: `amd64` image build/buildx, `@sha256:` base-image digest pinning, full HTTP container startup smoke, live OS hardening, off-site backups, and scratch DB restore drill.

## [0.1.0] - 2026-12-25

### Added
- **Repository & Governance:** Apache-2.0 license (`LICENSE`, `NOTICE`), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, PR template, `AGENTS.md`, `Makefile`, `compose.yaml`, `.env.example`, and ADRs `ADR-0001` through `ADR-0006`.
- **Architecture & Security Blueprint:** `docs/architecture/ARCHITECTURE.md` (C4 Context/Container, component, and Model Gateway sequence diagrams), `docs/architecture/ERD.md`, and STRIDE threat model (`docs/security/THREAT_MODEL.md`).
- **Backend API (`apps/api`, Python 3.14 / FastAPI):** Typed configuration, JSON logging with correlation IDs, secret redaction, structured error envelopes, `/health`, `/health/ready`, and `/api/v1/system/status`.
- **Database Layer (MySQL 8.4 LTS / SQLAlchemy 2 / Alembic):** Reversible migrations `0001_initial_core_tables` (`providers`, `audit_logs`) and `0002_agent_studio_tables` (`agents`, `agent_runs`) with explicit foreign keys, indexes, and `CHECK` constraints.
- **Model Gateway (`ADR-0006`):** `ProviderAdapter` protocol, offline `DemoAdapter`, local `LMStudioAdapter` (default `nvidia/nemotron-3-nano-4b`), opt-in `OpenAICloudAdapter`, SSRF URL validation, allowlisted `api_key_env_var` lookup, `follow_redirects=False`, fail-closed `403 cloud_egress_denied`, redacted usage auditing, and endpoints `/api/v1/providers*` and `/api/v1/models/generate`.
- **Agent Studio:** Least-privilege permission enforcement (`shell:exec`, `git:push`, `git:merge`, `fs:delete`, and `cloud:egress_override` locked with `400 permission_denied_by_policy`), full CRUD (`/api/v1/agents*`), bounded `dry-run` previews routed through `ModelGatewayService`, and redacted run metadata.
- **Frontend (`apps/web`, Next.js 16 / React 19 / TypeScript 6 / Tailwind 4):** **DESIGN V2** app shell with Dark/Light polarity, Reduced Motion toggle, `⌘K` Command Palette, `@tanstack/react-query` caching, interactive Command Center (`/`) with 5-node Demo Mode pipeline and Approval Gate Inspector, live Model Gateway UI (`/models`), and Agent Studio UI (`/agents`).
- **Testing & CI:** GitHub Actions CI covering `Backend` (Ruff, strict `mypy`, `pytest` with branch coverage >= 85%), `MySQL 8.4` (migrations and readiness), and `Frontend` (ESLint, `tsc`, Vitest, `next build`).

### Changed
- Updated author and copyright holder metadata to `Internet Terminal Advanced Technologies Sp. z o.o.` in `NOTICE`, `LICENSE` appendix, `README.md`, `ADR-0002`, and continuity docs.
- Split `Makefile` `secret-check` (`gitleaks git . --no-banner --redact`) from working-directory `secret-check-dir` (`gitleaks dir . --no-banner --redact`).
- Enabled loopback dev CORS pairing (`http://localhost:3000` and `http://127.0.0.1:3000` outside production only) and updated default local model to `nvidia/nemotron-3-nano-4b` (`009.1`).
- Pinned GitHub Actions in `.github/workflows/ci.yml` to verified commit SHAs targeting `actions/checkout` `v7.0.1`, `astral-sh/setup-uv` `v10.4.2`, `actions/setup-node` `v7.2.0`, and `pnpm/action-setup` `v6.1.1`.

### Security
- Closed `T-08` (fail-closed cloud egress gate), `T-10` (SSRF protection & env-var allowlist; DNS rebinding noted as residual risk for any future non-allowlisted hosts), and partially mitigated `T-03` (server-side blocking of high-risk agent permission scopes).
- Verified `pnpm audit --prod` (no known vulnerabilities) and `gitleaks` history scanning across all commits.
