<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/agentforge-banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/agentforge-banner-light.svg" />
  <img alt="AgentForge — Cloud-First, Local-Capable AI agent orchestration, security command center, and SDLC workspace" src="docs/assets/agentforge-banner-dark.svg" width="100%" />
</picture>

<br />

**Cloud-First, Local-Capable AI agent orchestration, security command center, and SDLC workspace.**

Built as a modular monolith with multi-agent **Agent Teams**, fail-closed egress policies, outbound secret scanning, daily spend budgets, RBAC cookie sessions, atomic approval gates, pinned multi-arch containers, and ED25519-signed releases.

[![CI](https://github.com/One0/AgentForge/actions/workflows/ci.yml/badge.svg)](https://github.com/One0/AgentForge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/One0/AgentForge?label=release&color=0ea5e9)](https://github.com/One0/AgentForge/releases/tag/v0.5.0)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](apps/api/pyproject.toml)
[![MySQL](https://img.shields.io/badge/MySQL-8.4%20LTS-4479A1?logo=mysql&logoColor=white)](compose.yaml)
[![Next.js](https://img.shields.io/badge/Next.js-16.5-000000?logo=nextdotjs&logoColor=white)](apps/web/package.json)
[![Cloud Egress](https://img.shields.io/badge/cloud%20egress-OFF%20by%20default-10b981)](docs/security/THREAT_MODEL.md)
[![shell:exec](https://img.shields.io/badge/shell%3Aexec-locked-e11d48)](apps/api/src/agentforge_api/modules/agents/permissions.py)

[Quickstart](#quickstart) · [Architecture](#architecture) · [Security Model](#security-model) · [VPS Blueprint](#vps-production-blueprint-t-14) · [API & Routes](#api--web-routes) · [Documentation](#documentation) · [Roadmap](#roadmap)

</div>

---

## Preview

| Active Routes | Alembic Migrations | Backend Tests (Branch Cov.) | Frontend Tests | Supply Chain |
| :---: | :---: | :---: | :---: | :---: |
| **`11`** (`/`, `/models`, `/agents`, `/workflows`, `/teams`, `/github`, `/security`, `/journey`, `/audit`, `/login`, `/settings`) | **`5`** (`0001`–`0005`, MySQL `8.4`) | **`135` unit (`89.95%`) + `7` MySQL (`78.87%`)** | **`63` (`27` Vitest suites)** | **ED25519 + `@sha256:` + `gitleaks` + SHA-pinned CI** |

### Command Center (`/`) — Adaptive Dark & Light (`DESIGN V2`)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/command-center-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/command-center-light.png" />
  <img alt="AgentForge Command Center showing 5-node Demo pipeline, LiveWorkflowsPanel, Approval Gate Inspector, and live diagnostics" src="docs/assets/command-center-dark.png" width="100%" />
</picture>

### Agent Teams (`/teams`) — Multi-Agent Orchestration (`sequential` & `supervisor`)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/agent-teams-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/agent-teams-light.png" />
  <img alt="Agent Teams workspace with saved sequential squad, theme-aware team builder, and inherited least-privilege policy" src="docs/assets/agent-teams-dark.png" width="100%" />
</picture>

### Engineering — GitHub Center (`/github`, Read-Only)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/github-center-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/github-center-light.png" />
  <img alt="Read-only GitHub Center showing DEMO SNAPSHOT, pull requests, releases, CI runs, and locked write scopes" src="docs/assets/github-center-dark.png" width="100%" />
</picture>

### Engineering — Security Center (`/security`, Zero-Egress)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/security-center-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/security-center-light.png" />
  <img alt="Security Center showing posture checks, least-privilege matrices, redacted MySQL telemetry, and in-memory Outbound Secret Guard Tester" src="docs/assets/security-center-dark.png" width="100%" />
</picture>

### Growth — Developer Journey (`/journey`) — New in `v0.5.0`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/developer-journey-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/developer-journey-light.png" />
  <img alt="Developer Journey showing Level 20 progress, verified XP, Audit Note, mission timeline, releases, and internal badges" src="docs/assets/developer-journey-dark.png" width="100%" />
</picture>

### Growth — Settings (`/settings`, Local Prefs & Read-Only Runtime) — New in `v0.5.0`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/settings-panel-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/settings-panel-light.png" />
  <img alt="Settings workspace showing browser-local preferences, reset control, boolean-only runtime diagnostics, and read-only .env boundary" src="docs/assets/settings-panel-dark.png" width="100%" />
</picture>

### Core Workspaces

| Model Gateway (`/models`) — Budgets & Routing | Workflow Studio (`/workflows`) — DAG & Approvals |
| :---: | :---: |
| ![Model Gateway showing live Daily Cloud Budget card, provider list, and DEMO OUTPUT telemetry](docs/assets/model-gateway-dark.png) | ![Workflow Studio showing DAG templates, run controls, and Approvals History](docs/assets/workflow-studio-dark.png) |

| Agent Studio (`/agents`) — Least-Privilege Scopes | Audit Explorer (`/audit`) — Redacted Observability |
| :---: | :---: |
| ![Agent Studio showing persistent agents, budgets, and locked shell:exec policy](docs/assets/agent-studio-dark.png) | ![Audit Logs Explorer showing read-only filtered events and redacted payloads](docs/assets/audit-explorer-dark.png) |

<details>
<summary><strong>More views: <code>/teams</code> Sequential Run Output, <code>/login</code> RBAC Session &amp; Command Palette (<code>⌘K</code>)</strong></summary>

#### Agent Teams Sequential Run (`/teams`)

![Agent Teams sequential run output showing DEMO OUTPUT badge and per-turn metadata](docs/assets/agent-teams-run-dark.png)

#### Access & RBAC Session (`/login`)

![AgentForge Sign In and RBAC session status page](docs/assets/login-session-dark.png)

#### Command Palette (`⌘K`)

![AgentForge Command Palette indexing all 11 active routes](docs/assets/command-palette-dark.png)

</details>

> **Try the local-first stack in ~2 minutes:** follow the [Quickstart](#quickstart) below — zero paid API keys required (`DemoAdapter` + Docker MySQL `8.4`). Fresh screenshots are generated reproducibly with `scripts/capture_screenshots.py`.

---

## Why AgentForge

Most AI agent demos default to unrestricted shell access, silent cloud calls, unauthenticated endpoints, and raw prompt logging. **AgentForge** takes the opposite engineering stance:

- **Cloud-First strategy, Local-Capable defaults (`ADR-0007`):** Supports **OpenAI**, **Anthropic**, and **Google Gemini** alongside deterministic offline `DemoAdapter` and local **LM Studio / Bionic** (`nvidia/nemotron-3-nano-4b`). Cloud egress stays **off by default** (`AGENTFORGE_ALLOW_CLOUD_EGRESS=false`) until explicitly enabled with spend budgets and outbound secret scanning.
- **Growth Workspace & Full 11-Route Navigation (`v0.5.0`):** Standalone-safe **Developer Journey** (`/journey`, parity-tested against `docs/missions/PROGRESS.md` with transparent `Audit Note`) and browser-local **Settings** (`/settings`, theme/motion/GitHub default mode preferences, reset control, and boolean-only read-only runtime diagnostics) — activating all `11/11` navigation items.
- **Engineering Workspace & Isolated Egress (`v0.4.0`):** Strictly read-only **GitHub Center** (`/github`, offline `DEMO SNAPSHOT` + opt-in `api.github.com`) and zero-egress **Security Center** (`/security`, fail-closed posture checks, redacted MySQL `8.4` telemetry, in-memory Outbound Secret Guard Tester). `AGENTFORGE_ALLOW_GITHUB_EGRESS` is isolated from `AGENTFORGE_ALLOW_CLOUD_EGRESS` so read-only GitHub visibility never enables cloud LLM adapters.
- **Role-based Agent Teams (`v0.3.0`):** Compose least-privilege Agent Studio specialists into `sequential` (step-ordered) or `supervisor` (`plan` -> `specialists` -> `synthesis`) squads with hard turn/token/timeout bounds, inherited locked permissions, and redacted run summaries.
- **Hardened auth & RBAC (`T-02`):** Stdlib `scrypt` password hashing, opaque SHA-256 `HttpOnly` cookie sessions (`Secure` enforced in `cloud` + `production`), Origin/Referer CSRF validation, persistent login throttling/lockout (`429`), and fail-closed `viewer` < `operator` < `admin` RBAC with no public signup.
- **Atomic human-in-the-loop governance:** Workflows enforce Kahn DAG validation, action allowlists, and `SELECT ... FOR UPDATE` atomic approval decisions persisted in MySQL `8.4`.
- **Fail-closed cost & secret guardrails:** Outbound secret guard blocks high-confidence credentials (`400 outbound_secret_detected`), and daily UTC token/USD limits (`200000` / `$2.00` approximate reference rates) prevent runaway cloud calls.
- **Verified VPS blueprint (`T-14`):** Multi-arch `@sha256:` pinned images, isolated Docker Compose networks, Caddy automatic TLS, non-root `read_only` containers, and scratch-drill-verified `age`-encrypted MySQL backups.

---

## What Ships in `v0.5.0`

| Area | Implemented in `v0.5.0` | Pre-Rollout / `v0.6.0+` |
| :--- | :--- | :--- |
| **Command Center (`/`)** | 5-node Demo pipeline, `LiveWorkflowsPanel`, Approval Gate Inspector, `⌘K` Command Palette, Dark/Light & Reduced Motion (`DESIGN V2`) | Multi-user workspace dashboards & alerting |
| **Agent Teams (`/teams`)** | Alembic `0005` (`agent_teams`, `agent_team_members`, `agent_team_runs`), `sequential` & `supervisor` orchestration, RBAC, redacted run summaries, theme-aware builder UI, CI MySQL coverage parity | Parallel turn execution, team-level approval gates & workflow linkage |
| **Model Gateway (`/models`)** | `DemoAdapter`, `LMStudioAdapter`, `OpenAICloudAdapter`, `AnthropicCloudAdapter`, `GeminiCloudAdapter`, `outbound_guard.py`, live UTC budget card, fallback chain selector, per-request USD cap, cost/routing telemetry | Dedicated indexed usage ledger & vendor billing alerts |
| **Agent Studio (`/agents`)** | MySQL-backed CRUD (`agents`, `agent_runs`), locked high-risk permission scopes, bounded `dry-run` previews with secret scanning | Isolated tool execution sandbox |
| **Workflow Studio (`/workflows`)** | Alembic `0003` (`workflows`, `workflow_runs`, `approvals`), DAG template CRUD, run start/cancel, checkpoint/audit traces, filterable approvals history | Visual drag-and-drop DAG editor & conditional branching |
| **GitHub Center (`/github`)** | Strictly read-only `GET /api/v1/github/overview` (`demo` + opt-in `live` `api.github.com`), SSRF/URL sanitization, RBAC (`viewer`), locked `git:push`/`git:merge`, isolated `AGENTFORGE_ALLOW_GITHUB_EGRESS` | Webhook event summaries & cached snapshots |
| **Security Center (`/security`)** | Zero-egress posture checks, allowlist/blocklist matrices, redacted MySQL `8.4` aggregate telemetry (`95%` repo cov.), in-memory `POST /api/v1/security/scan-preview` (`persisted=false`) | Alert exports & automated policy drift notifications |
| **Developer Journey (`/journey`)** | Standalone-safe progress snapshot synced to `docs/missions/PROGRESS.md` via `journey-data.test.ts`, era/category filters, search, signed release links, and honest `Audit Note` | Live GitHub release feed integration |
| **Settings (`/settings`)** | Browser-local preferences (`theme`, `reduced-motion`, `GitHub Center` default mode + reset), boolean-only read-only runtime diagnostics with offline fallback, and `.env` boundary notice | Per-user server-side preferences (after MFA/SSO) |
| **Audit Explorer (`/audit`)** | Strictly read-only `GET /api/v1/audit-logs`, filters, pagination, facets, read-time redaction, XSS-safe `<pre>` rendering | Retention/export automation & SIEM forwarding |
| **Auth & RBAC (`/login`)** | Alembic `0004` (`users`, `auth_sessions`, `auth_login_attempts`), `scrypt`, `HttpOnly` cookie sessions, CSRF check, lockout (`429`), `bootstrap-admin` CLI (`92%` coverage) | TOTP / passkey MFA & SSO |
| **VPS Blueprint (`T-14`)** | Multi-arch `@sha256:` pinned `compose.prod.yaml` & Dockerfiles, `caddy validate`, `linux/amd64` buildx checks, hardened HTTP smoke (`cloud` + `production`), and scratch `age` restore drill across 11 MySQL `8.4` tables | Live VPS OS hardening, Let's Encrypt DNS/TLS rollout & off-site backups |

---

## Architecture

AgentForge uses a **Modular Monolith** (`ADR-0001`) separating auth/RBAC, policy enforcement, persistence, multi-agent orchestration, and outbound provider adapters inside `apps/api`:

```mermaid
flowchart LR
    User["Owner / Operator Browser"]

    subgraph Web["apps/web (Next.js 16.5 / React 19 / TS 6)"]
        UI_CC["Command Center (/)"]
        UI_MG["Model Gateway (/models)"]
        UI_AS["Agent Studio (/agents)"]
        UI_AT["Agent Teams (/teams)"]
        UI_WF["Workflow Studio (/workflows)"]
        UI_GH["GitHub Center (/github)"]
        UI_SC["Security Center (/security)"]
        UI_DJ["Developer Journey (/journey)"]
        UI_ST["Settings (/settings)"]
        UI_AU["Audit Explorer (/audit)"]
        UI_LG["Sign In (/login)"]
    end

    subgraph API["apps/api (FastAPI / Python 3.14)"]
        MW["Security Headers, CORS, CSRF & Correlation ID"]
        Auth["auth (scrypt, Sessions & RBAC)"]
        Health["health / system_status"]
        Agents["agents (CRUD, Policy, Dry-Run)"]
        Teams["teams (Sequential / Supervisor Runs)"]
        Workflows["workflows (DAG & Atomic Approvals)"]
        Gateway["providers (Budgets, Routing, Outbound Guard & SSRF)"]
        GitHub["github (Read-Only API / Demo)"]
        Security["security (Posture, Telemetry & Tester)"]
        Audit["audit (Redacted Logging & Explorer)"]
    end

    DB[("MySQL 8.4 LTS\nInnoDB / utf8mb4\nAlembic 0001-0005")]
    Demo["DemoAdapter\n(Offline Deterministic)"]
    LMS["LM Studio / Bionic\n127.0.0.1:1234/v1"]
    Cloud["OpenAI / Anthropic / Gemini\n(Opt-in + Guard + Budget)"]

    User --> Web
    Web --> MW
    MW --> Auth
    MW --> Health
    MW --> Agents
    MW --> Teams
    MW --> Workflows
    MW --> Gateway
    MW --> Audit
    Auth --> DB
    Agents --> Gateway
    Agents --> DB
    Agents --> Audit
    Teams --> Gateway
    Teams --> DB
    Teams --> Audit
    Workflows --> DB
    Workflows --> Audit
    Gateway --> Audit
    Audit --> DB
    Health --> DB
    Gateway --> Demo
    Gateway --> LMS
    GHAPI["api.github.com\n(Read-Only, Opt-in)"]
    MW --> GitHub
    MW --> Security
    Security --> DB
    GitHub -. "403 unless GITHUB_EGRESS=true" .-> GHAPI
    Gateway -. "403 unless opt-in + key + budget" .-> Cloud
```

Full C4 Context/Container diagrams, request flows, and database schema details live in [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) and [`docs/architecture/ERD.md`](docs/architecture/ERD.md).

---

## Tech Stack

| Layer | Technology | Notes |
| :--- | :--- | :--- |
| **Backend API** | Python `3.14` (`uv`), FastAPI, Pydantic v2, httpx | `3.13` fallback (`ADR-0003`); `Ruff` + `mypy --strict` + `pytest` (branch coverage `>= 85%`; `>= 75%` MySQL integration gate across 7 repositories) |
| **Database** | MySQL `8.4 LTS`, SQLAlchemy 2, Alembic (`0001`–`0005`) | `compose.yaml` binds `127.0.0.1:3309` to avoid colliding with native `:3306` instances |
| **Frontend** | Node.js `24`, `pnpm`, Next.js `16.5.3` (`output: "standalone"`), React `19.3.1`, TypeScript `6.0.3`, Tailwind CSS `4.3.5` | `@tanstack/react-query`, `Zod`, `ESLint`, `Vitest 5.1.2` |
| **AI Providers** | OpenAI, Anthropic, Google Gemini + LM Studio (`nvidia/nemotron-3-nano-4b`) + `DemoAdapter` | No paid API key required for local dev or CI |
| **VPS & Security** | Docker Compose (`@sha256:` pinned), Caddy (auto-TLS), `age` backups, `gitleaks`, SHA-pinned GitHub Actions, ED25519 SSH signing | `Backend`, `Frontend`, and `MySQL 8.4` CI jobs run on every PR and push to `main` |

---

## Quickstart

### Prerequisites

- **Git** (`2.40+`)
- **Python `3.14`** and **[`uv`](https://docs.astral.sh/uv/)**
- **Node.js `24`** and **`pnpm`**
- **Docker** (for the isolated MySQL `8.4 LTS` container on `127.0.0.1:3309`)
- **Optional:** [LM Studio](https://lmstudio.ai/) / Bionic serving an OpenAI-compatible endpoint at `http://127.0.0.1:1234/v1`
- **Optional (backups):** `age` (`brew install age` or OS package)

### 1. Clone and configure environment

```bash
git clone https://github.com/One0/AgentForge.git
cd AgentForge

cp .env.example .env
chmod 600 .env
```

Edit `.env` to set a local `MYSQL_PASSWORD` (and adjust `LM_STUDIO_DEFAULT_MODEL` if your local model differs from `nvidia/nemotron-3-nano-4b`). Never commit `.env` — it is gitignored and scanned by `gitleaks`. Keep `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` for local-first operation.

### 2. Install dependencies

```bash
cd apps/api && uv sync --frozen --dev && cd ../..
pnpm install --frozen-lockfile
```

### 3. Start MySQL `8.4` and apply Alembic migrations

```bash
make compose-up
make compose-status
make db-migrate
make db-current
```

### 4. Bootstrap an optional admin user (for `/login` or RBAC testing)

```bash
make auth-bootstrap
```

Local profile keeps `AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=false` for convenient loopback development; `AGENTFORGE_DEPLOYMENT_PROFILE=cloud` fails closed with `401`/`403`.

### 5. Run backend and frontend dev servers

Open two terminals:

```bash
make api-dev
```

```bash
make web-dev
```

Open `http://localhost:3000` or `http://127.0.0.1:3000`.

### 6. Optional: seed showcase agents and a sequential demo team

```bash
python3 scripts/seed_showcase_agents.py
python3 scripts/seed_showcase_teams.py
```

### 7. Verify live stack

```bash
curl -sS http://127.0.0.1:8000/health/ready
curl -sS http://127.0.0.1:8000/api/v1/models/budget-status
curl -sS http://127.0.0.1:8000/api/v1/teams
curl -sS "http://127.0.0.1:8000/api/v1/github/overview?mode=demo"
curl -sS http://127.0.0.1:8000/api/v1/security/overview
curl -sS -X POST http://127.0.0.1:8000/api/v1/providers/openai/test
```

Expected behavior: `/health/ready` reports `"ready": true`, `/models/budget-status` reports `"source": "mysql_audit_logs"`, `/api/v1/teams` returns persisted teams and allowed modes (`sequential`, `supervisor`), and `openai/test` fails closed with `403 cloud_egress_denied`. Interactive OpenAPI docs are served in non-production environments at `http://127.0.0.1:8000/docs` (disabled in `production`).

---

## Security Model

| Control | Mechanism | Verification |
| :--- | :--- | :--- |
| **Auth, Sessions & RBAC (`T-02`)** | Stdlib `scrypt`, SHA-256 `HttpOnly` cookie sessions (`Secure` in `cloud` + `production`), Origin/Referer CSRF checks, persistent IP throttling & account lockout (`429`), centralized fail-closed RBAC (`viewer` < `operator` < `admin`) | `apps/api/tests/test_auth.py`, `test_auth_cli.py`, `test_auth_mysql_integration.py` |
| **Cloud Egress & Secret Guard (`T-08`)** | `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` by default (`403 cloud_egress_denied`); `outbound_guard.py` blocks high-confidence secrets (`400 outbound_secret_detected`, rule names only); Anthropic uses `x-api-key`, Gemini uses `x-goog-api-key` | `apps/api/src/agentforge_api/modules/providers/outbound_guard.py` |
| **SSRF & Secret Lookup (`T-10`)** | Loopback-only local URLs, HTTPS + host allowlists for cloud providers, blocked credentials/query/fragment/metadata (`169.254.169.254`)/private IPs, `follow_redirects=False`, `ALLOWED_API_KEY_ENV_VARS` | `apps/api/src/agentforge_api/modules/providers/security.py` |
| **Spend & Token Budgets (`T-11`)** | Fail-closed daily UTC token/USD limits (`200000` / `$2.00` approximate reference rates) backed by `audit_logs`, per-request USD cap, transient-only fallback routing (disabled by default) | `apps/api/src/agentforge_api/modules/providers/budgets.py` |
| **Least-Privilege Agents, Teams & Workflows (`T-03`)** | Server-side allowlists blocking `shell:exec`, `git:push`, `git:merge`, `fs:delete`, and `cloud:egress_override`; bounded team turns/tokens/handoff truncation; Kahn DAG checks & atomic `SELECT ... FOR UPDATE` approvals | `agents/permissions.py`, `teams/policy.py`, `workflows/policy.py` |
| **Redacted Audit & XSS Safety** | `redaction.py` strips secrets/prompts/bodies across `audit_logs`, `agent_runs`, and `agent_team_runs`; `/audit`, `/workflows`, and `/teams` render payloads inside escaped React `<pre>` blocks (zero `dangerouslySetInnerHTML`) | `apps/api/src/agentforge_api/core/redaction.py` |
| **Supply Chain & CI** | 40-char SHA-pinned GitHub Actions (`permissions: contents: read`, `persist-credentials: false`), multi-arch `@sha256:` pinned container base images, `gitleaks`, `pnpm audit --prod`, `uv lock --check`, ED25519 SSH-signed commits & tags | `.github/workflows/ci.yml`, `compose.prod.yaml` |
| **GitHub & Security Centers (`v0.4.0`)** | Strictly read-only `api.github.com` allowlist (`AGENTFORGE_ALLOW_GITHUB_EGRESS=false` independent of cloud LLM egress), `https://github.com` link sanitization, zero-PII aggregate telemetry, in-memory secret guard preview (`persisted=false`) | `modules/github/policy.py`, `test_github.py`, `test_security.py`, `test_security_mysql_integration.py` |
| **HTTP & CORS Hardening** | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, CSP (`connect-src` scoped in production standalone builds), CORS `allow_credentials=True` without wildcards | `apps/api/src/agentforge_api/main.py` |

See [`SECURITY.md`](SECURITY.md) and [`docs/security/THREAT_MODEL.md`](docs/security/THREAT_MODEL.md) for the full STRIDE matrix and residual risks.

---

## VPS Production Blueprint (`T-14`)

Self-hosted deployment artifacts live in [`compose.prod.yaml`](compose.prod.yaml), [`deploy/vps/Caddyfile`](deploy/vps/Caddyfile), [`deploy/vps/.env.prod.example`](deploy/vps/.env.prod.example), [`scripts/backup_mysql.sh`](scripts/backup_mysql.sh), and [`scripts/restore_mysql.sh`](scripts/restore_mysql.sh).

- **Multi-arch `@sha256:` pinning:** All 5 base images (`python:3.14-slim`, `ghcr.io/astral-sh/uv:0.13`, `node:24-slim`, `mysql:8.4`, `caddy:2`) are pinned to verified `linux/amd64` + `linux/arm64` manifest index digests.
- **Isolated networks:** `db_net` (`internal: true`) for MySQL/migrations/API, `edge_net` (`172.30.0.0/24`) with Caddy pinned to `172.30.0.10`, and `egress_net` for ACME/opt-in cloud APIs.
- **Minimal exposure:** Only `caddy` publishes `80/tcp`, `443/tcp`, and `443/udp`; MySQL, API, and Web bind no host ports.
- **Locally verified pre-rollout gates (Mission 025):** `caddy validate`, `linux/amd64` `docker buildx` builds, hardened HTTP container smoke (`cloud` + `production`: `401` APIs, `404` `/docs`, scoped CSP, all 6 `v0.2.0` web routes `200`), and a scratch `age` restore drill matching `0004` across all 11 MySQL `8.4` tables.

Validate the blueprint locally with `make compose-prod-validate`. Before exposing a live VPS, complete host OS hardening, Let's Encrypt DNS/TLS issuance, and off-site backup storage per [`docs/deployment/VPS_HARDENING_CHECKLIST.md`](docs/deployment/VPS_HARDENING_CHECKLIST.md).

---

## API & Web Routes

### Web Workspace (`apps/web`)

| Route | Module | Purpose |
| :--- | :--- | :--- |
| `/` | Command Center | 5-node Demo pipeline, `LiveWorkflowsPanel`, Approval Gate Inspector, `⌘K` Command Palette, live diagnostics |
| `/models` | Model Gateway | Provider overview, daily UTC cloud budget card, fallback chain selector, per-request USD cap, cost/routing telemetry |
| `/agents` | Agent Studio | Persistent agent CRUD, budget controls, locked permission display, dry-run preview, run metadata history |
| `/teams` | Agent Teams | Persistent multi-agent teams (`sequential` / `supervisor`), role assignments, bounded runs, redacted run history |
| `/workflows` | Workflow Studio | Sequential DAG template CRUD, run start/cancel, checkpoint/audit traces, filterable approvals history |
| `/github` | GitHub Center | Read-only PRs, signed releases, and CI runs (`DEMO SNAPSHOT` + opt-in `live` `api.github.com`) |
| `/security` | Security Center | Zero-egress posture checks, policy matrices, redacted MySQL telemetry, and secret guard tester |
| `/journey` | Developer Journey | Mission timeline, signed releases, internal badges, and `PROGRESS.md` parity tracking |
| `/settings` | Settings | Browser-local UI preferences, reset control, and boolean-only read-only runtime diagnostics |
| `/audit` | Audit Explorer | Read-only `audit_logs` explorer with filters, pagination, facets, and redacted `<pre>` payloads |
| `/login` | Access & Session | Sign-in/out, session status, and session revocation UI |

### Backend API (`apps/api`)

| Area | Endpoints |
| :--- | :--- |
| **Health & Status** | `GET /health`, `GET /health/ready`, `GET /api/v1/system/status` |
| **Auth & Sessions** | `/api/v1/auth/*` (login, logout, session inspection/revocation, admin-only user management) |
| **Providers & Gateway** | `GET /api/v1/providers`, `POST /api/v1/providers/{slug}/test`, `GET /api/v1/providers/{slug}/models`, `POST /api/v1/models/generate`, `GET /api/v1/models/budget-status` |
| **Agents** | `GET/POST /api/v1/agents`, `GET/PATCH/DELETE /api/v1/agents/{slug}`, `GET /api/v1/agents/{slug}/runs`, `POST /api/v1/agents/{slug}/dry-run` |
| **Agent Teams** | `GET/POST /api/v1/teams`, `GET/PATCH/DELETE /api/v1/teams/{slug}`, `GET /api/v1/teams/{slug}/runs`, `POST /api/v1/teams/{slug}/run` |
| **Workflows & Approvals** | `GET/POST /api/v1/workflows`, `DELETE /api/v1/workflows/{slug}`, `GET/POST /api/v1/workflows/{slug}/runs`, `GET /api/v1/workflow-runs/{run_id}`, `POST /api/v1/workflow-runs/{run_id}/cancel`, `GET /api/v1/approvals`, `POST /api/v1/approvals/{approval_id}/decide` |
| **GitHub Center** | `GET /api/v1/github/overview` (`demo` / opt-in `live`, read-only) |
| **Security Center** | `GET /api/v1/security/overview`, `POST /api/v1/security/scan-preview` (in-memory) |
| **Audit Explorer** | `GET /api/v1/audit-logs` (strictly read-only) |

---

## Quality Gates & Common Commands

| Command | What it runs |
| :--- | :--- |
| `make api-dev` / `make web-dev` | FastAPI (`127.0.0.1:8000`) and Next.js (`127.0.0.1:3000`) dev servers |
| `make api-check` | `Ruff` lint & format check, `mypy --strict`, `pytest` with branch coverage (`>= 85%`) |
| `make api-test-mysql` | Live MySQL `8.4` integration suite across 7 repositories (`>= 75%` branch coverage) |
| `make web-check` | `ESLint`, `next typegen && tsc --noEmit`, `Vitest`, and production `next build` |
| `make release-check` | Version sync, `docs-check`, `uv lock --check`, `pnpm peers`, `pnpm audit --prod`, `api-check`, `web-check`, `secret-check` |
| `make docs-check` | Validate Markdown links, README assets, and suspicious markers |
| `make compose-prod-validate` | Validate `compose.prod.yaml`, Caddy-only port isolation, and `bash -n` on backup/restore scripts |
| `make auth-bootstrap` | Run interactive `bootstrap-admin` CLI without argv secrets |
| `make secret-check` / `make secret-check-dir` | `gitleaks` scan over Git history / working directory |
| `make compose-up` / `make compose-status` | Start and inspect isolated dev Docker MySQL `8.4` |
| `make db-migrate` / `make db-downgrade` / `make db-current` | Apply, revert one revision, or inspect Alembic head |

---

## Repository Structure

```text
AgentForge/
├── .github/workflows/ci.yml       # SHA-pinned CI (Backend, MySQL 8.4, Frontend)
├── apps/
│   ├── api/
│   │   ├── Dockerfile             # Multi-stage non-root Python 3.14 + uv (@sha256: pinned)
│   │   ├── alembic/versions/      # 0001..0005 reversible migrations
│   │   ├── src/agentforge_api/
│   │   │   ├── core/              # config, database, errors, logging, redaction
│   │   │   └── modules/           # auth, health, audit, providers, agents, teams, workflows, github, security
│   │   └── tests/                 # unit, policy, SSRF, CLI, and 7 MySQL integration suites
│   └── web/
│       ├── Dockerfile             # Multi-stage non-root Next.js standalone (@sha256: pinned)
│       └── src/
│           ├── app/               # /, /models, /agents, /teams, /workflows, /github, /security, /audit, /login
│           ├── features/          # demo-pipeline state & roadmap data
│           ├── shared/            # env, typed API clients (Zod), UI primitives
│           ├── widgets/           # app-shell, command-center, model-gateway, agent-studio, agent-teams, workflow-studio, github-center, security-center, audit-logs, auth
│           └── __tests__/         # Vitest + React Testing Library suites
├── deploy/vps/                    # Caddyfile & .env.prod.example template
├── docs/
│   ├── architecture/              # ARCHITECTURE.md, ERD.md, adr/ADR-0001..0007
│   ├── assets/                    # 2 SVG banners + 19 Retina screenshots
│   ├── deployment/                # VPS_HARDENING_CHECKLIST.md
│   ├── design/                    # DESIGN_V2_SUMMARY.md
│   ├── engineering/               # PROJECT_STATE.md, AI_HANDOFF.md, VERIFICATION.md
│   ├── missions/                  # PROGRESS.md
│   └── security/                  # THREAT_MODEL.md
├── scripts/                       # verify_release.py, seed_showcase_*.py, capture_screenshots.py, backup/restore
├── compose.yaml                   # Isolated dev MySQL 8.4 LTS (127.0.0.1:3309)
├── compose.prod.yaml              # Hardened VPS Compose blueprint (@sha256: pinned)
├── Makefile                       # Standardized local dev, DB, QA, ops, and security targets
└── CHANGELOG.md                   # Keep a Changelog history (v0.5.0 - 2026-12-29)
```

---

## Documentation

### Architecture & ADRs
- [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) — C4 diagrams, component overview, and Model Gateway sequence flow
- [`docs/architecture/ERD.md`](docs/architecture/ERD.md) — MySQL `8.4` schema (`0001`–`0005` target/history)
- [`ADR-0001`](docs/architecture/adr/ADR-0001-modular-monolith.md) Modular Monolith · [`ADR-0002`](docs/architecture/adr/ADR-0002-license-apache-2.md) Apache-2.0 · [`ADR-0003`](docs/architecture/adr/ADR-0003-python-314-uv.md) Python `3.14` & `uv` · [`ADR-0004`](docs/architecture/adr/ADR-0004-mysql-84-native-first.md) MySQL `8.4` · [`ADR-0005`](docs/architecture/adr/ADR-0005-local-first-model-gateway.md) Local-First (Superseded) · [`ADR-0006`](docs/architecture/adr/ADR-0006-provider-adapter-contract.md) Provider Adapter & Egress Policy · [`ADR-0007`](docs/architecture/adr/ADR-0007-cloud-first-strategy-and-vps-hosting.md) Cloud-First & VPS Hosting

### Deployment, Security & Engineering Continuity
- [`docs/deployment/VPS_HARDENING_CHECKLIST.md`](docs/deployment/VPS_HARDENING_CHECKLIST.md) — VPS rollout, `age` backup, restore drill, and rollback runbook
- [`docs/design/DESIGN_V2_SUMMARY.md`](docs/design/DESIGN_V2_SUMMARY.md) — Accepted **DESIGN V2** visual system
- [`docs/security/THREAT_MODEL.md`](docs/security/THREAT_MODEL.md) — STRIDE analysis, mitigations, and residual risks
- [`docs/engineering/VERIFICATION.md`](docs/engineering/VERIFICATION.md) · [`docs/engineering/PROJECT_STATE.md`](docs/engineering/PROJECT_STATE.md) · [`docs/engineering/AI_HANDOFF.md`](docs/engineering/AI_HANDOFF.md) · [`docs/missions/PROGRESS.md`](docs/missions/PROGRESS.md)
- [`CHANGELOG.md`](CHANGELOG.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) · [`SECURITY.md`](SECURITY.md) · [`AGENTS.md`](AGENTS.md)

---

## Roadmap

- **`v0.1.0` — Genesis (Released `2026-12-25`):** Core API, MySQL `8.4` (`0001`–`0002`), Model Gateway with SSRF/egress policy, Agent Studio with dry-run previews, `DESIGN V2` workspace, SHA-pinned CI, and ED25519-signed release.
- **`v0.2.0` (Released `2026-12-26`):** MySQL `8.4` integration suite, `verify_release.py`, Workflows & atomic Approvals (`0003`) + `/workflows`, read-only `/audit`, `ADR-0007` Cloud-First trio (OpenAI/Anthropic/Gemini) with outbound secret guard and UTC budgets + `/models` budget UI, Auth/RBAC cookie sessions (`0004`) + `/login` + `auth/cli.py` tests, and VPS blueprint (`compose.prod.yaml`, Caddy, `age`).
- **`v0.3.0` (Released `2026-12-26`):** **Agent Teams** (`0005`: `sequential` / `supervisor` orchestration, RBAC, redacted run summaries, `/teams` UI, CI coverage parity), multi-arch `@sha256:` pinned containers, `linux/amd64` buildx checks, hardened HTTP smoke, scratch `age` restore drill across 11 tables, and refreshed `v0.3.0` Retina showcase.
- **`v0.4.0` (Released `2026-12-28`):** **Engineering Workspace** — read-only **GitHub Center** (`/github`, `PR #30`), zero-egress **Security Center** (`/security`, `PR #31`, in-memory secret guard tester, redacted MySQL `8.4` telemetry, CI coverage parity), independent `AGENTFORGE_ALLOW_GITHUB_EGRESS` isolation (`PR #32`), and refreshed `v0.4.0` Retina showcase (`15` PNGs + `2` SVGs).
- **`v0.5.0` (Released `2026-12-29`):** **Growth Workspace & Full 11-Route Navigation** — **Developer Journey** (`/journey`, `PR #35`, parity test vs. `PROGRESS.md`, `Audit Note`), **Settings** (`/settings`, `PR #36`, local preferences + reset, `GitHub Center` default mode, boolean-only read-only diagnostics), and refreshed `v0.5.0` Retina showcase (`19` PNGs + `2` SVGs = `21` assets).
- **`v0.6.0` (Planned):** Live VPS rollout (OS hardening, DNS/TLS, off-site backups), dedicated indexed usage ledger (`T-11`), MFA/passkeys (`T-02`), isolated tool execution sandboxing (`T-03`/`T-12`), and DNS rebinding protections for non-allowlisted external hosts.

---

## Contributing & Security

Contributions are welcome — please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) before opening a pull request. Security issues should be reported privately as described in [`SECURITY.md`](SECURITY.md) rather than in public issues.

## License & Attribution

Licensed under the [Apache License, Version 2.0](LICENSE) — see [`NOTICE`](NOTICE) for attribution details.

Copyright &copy; 2026 **Internet Terminal Advanced Technologies Sp. z o.o.** (`One0/AgentForge`).
