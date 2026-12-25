<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/agentforge-banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/agentforge-banner-light.svg" />
  <img alt="AgentForge — Local-first AI agent orchestration, security command center, and SDLC workspace" src="docs/assets/agentforge-banner-dark.svg" width="100%" />
</picture>

<br />

**Local-first AI agent orchestration, security command center, and SDLC workspace.**

Built as a modular monolith with fail-closed egress policies, least-privilege agent scopes, redacted audit trails, and ED25519-signed releases.

[![CI](https://github.com/One0/AgentForge/actions/workflows/ci.yml/badge.svg)](https://github.com/One0/AgentForge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/One0/AgentForge?label=release&color=0ea5e9)](https://github.com/One0/AgentForge/releases/tag/v0.1.0)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](apps/api/pyproject.toml)
[![MySQL](https://img.shields.io/badge/MySQL-8.4%20LTS-4479A1?logo=mysql&logoColor=white)](compose.yaml)
[![Next.js](https://img.shields.io/badge/Next.js-16.5-000000?logo=nextdotjs&logoColor=white)](apps/web/package.json)
[![Cloud Egress](https://img.shields.io/badge/cloud%20egress-OFF%20by%20default-10b981)](docs/security/THREAT_MODEL.md)
[![shell:exec](https://img.shields.io/badge/shell%3Aexec-locked-e11d48)](apps/api/src/agentforge_api/modules/agents/permissions.py)

[Quickstart](#quickstart) · [Architecture](#architecture) · [Security Model](#security-model) · [API & Routes](#api--web-routes) · [Documentation](#documentation) · [Roadmap](#roadmap)

</div>

---

## Preview

### Command Center (`/`) — Adaptive Dark & Light (`DESIGN V2`)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/command-center-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/command-center-light.png" />
  <img alt="AgentForge Command Center showing 5-node Demo pipeline, Approval Gate Inspector, and live diagnostics" src="docs/assets/command-center-dark.png" width="100%" />
</picture>

| Model Gateway (`/models`) | Agent Studio (`/agents`) |
| :---: | :---: |
| ![Model Gateway (`/models`)](docs/assets/model-gateway-dark.png) | ![Agent Studio (`/agents`)](docs/assets/agent-studio-dark.png) |

<details>
<summary><strong>Command Palette (<code>⌘K</code>)</strong></summary>

![AgentForge Command Palette](docs/assets/command-palette-dark.png)

</details>

---

## Why AgentForge

Most AI agent demos default to unrestricted shell access, silent cloud calls, and raw prompt logging. **AgentForge** takes the opposite engineering stance:

- **Local-first by default:** Ships with a deterministic offline `DemoAdapter` and native **LM Studio / Bionic** support (`http://127.0.0.1:1234/v1`, default `nvidia/nemotron-3-nano-4b`). Cloud providers are opt-in and fail closed with `403 cloud_egress_denied` unless explicitly enabled.
- **Explicit Demo vs. Live boundaries:** Every model output and dry-run badge clearly separates `DEMO OUTPUT` from `LIVE OUTPUT`, and diagnostics never fake database or provider health.
- **Least-privilege agent definitions:** Persisted agents enforce server-side token, step, and timeout bounds. High-risk scopes (`shell:exec`, `git:push`, `git:merge`, `fs:delete`, `cloud:egress_override`) are rejected with `400 permission_denied_by_policy`.
- **Auditable, secret-safe operations:** Provider checks, generations, and agent dry-runs write redacted metadata to `audit_logs` and `agent_runs` without persisting raw task prompts, completion bodies, or API keys.
- **Boring, verifiable architecture:** One FastAPI modular monolith, one MySQL 8.4 LTS database managed by Alembic, and one strict TypeScript Next.js workspace — easy to inspect, test, and run locally.

---

## What Ships in `v0.1.0` (`Genesis`)

| Area | Implemented in `v0.1.0` | Intentionally Deferred (`v0.2.0+`) |
| :--- | :--- | :--- |
| **Command Center (`/`)** | 5-node interactive Demo Mode pipeline, Approval Gate Inspector, `⌘K` Command Palette, live backend diagnostics, Dark/Light & Reduced Motion (`DESIGN V2`) | Persistent workflow tables (`workflows`, `workflow_steps`, `approvals`) |
| **Model Gateway (`/models`)** | `ProviderAdapter` contract (`ADR-0006`), `DemoAdapter`, `LMStudioAdapter`, opt-in `OpenAICloudAdapter`, SSRF validator, env-var allowlist, redacted audit events | DNS rebinding guard for non-allowlisted external hosts; additional providers |
| **Agent Studio (`/agents`)** | MySQL-backed CRUD (`agents`, `agent_runs`), `CHECK`-constrained budgets, locked high-risk permission scopes, bounded `dry-run` previews, run metadata history | Multi-step autonomous execution engine and OS/container sandboxing |
| **Observability & Auth** | Structured JSON logs, `X-Correlation-ID` propagation, secret redaction, `/health` and `/health/ready` probes | Multi-user authentication, RBAC, and read-only `audit_logs` explorer UI |
| **Supply Chain & CI** | SHA-pinned GitHub Actions (`permissions: contents: read`, `persist-credentials: false`), `gitleaks` history scanning, ED25519 SSH-signed commits and release tag | MySQL integration test coverage expansion for `agents/repository.py` |

> **Honest status note (`v0.1.0` → `ADR-0007` target):** Current code on `main` runs as a single-owner local foundation (`AGENTFORGE_ALLOW_CLOUD_EGRESS=false` by default). The accepted strategic target ([`ADR-0007`](docs/architecture/adr/ADR-0007-cloud-first-strategy-and-vps-hosting.md)) is **Cloud-First** (prioritizing **OpenAI**, **Anthropic**, and **Google Gemini** with self-hosted **VPS / Dedicated Server** deployment while preserving full local execution and offline `DemoAdapter` CI). Auth/RBAC/TLS, outbound secret scrubbing, and cost budgets are mandatory gates prior to public VPS exposure.

---

## Architecture

AgentForge uses a **Modular Monolith** (`ADR-0001`) separating policy enforcement, persistence, and outbound provider adapters cleanly inside `apps/api`:

```mermaid
flowchart LR
    User["Owner Browser"]

    subgraph Web["apps/web (Next.js 16.5 / React 19 / TS 6)"]
        UI_CC["Command Center (/)"]
        UI_MG["Model Gateway (/models)"]
        UI_AS["Agent Studio (/agents)"]
    end

    subgraph API["apps/api (FastAPI / Python 3.14)"]
        MW["Security Headers, CORS & Correlation ID"]
        Health["health / system_status"]
        Agents["agents (CRUD, Policy, Dry-Run)"]
        Gateway["providers (ModelGatewayService & SSRF Policy)"]
        Audit["audit (Redacted Logging)"]
    end

    DB[("MySQL 8.4 LTS\nInnoDB / utf8mb4\nAlembic 0001-0002")]
    Demo["DemoAdapter\n(Offline Deterministic)"]
    LMS["LM Studio / Bionic\n127.0.0.1:1234/v1"]
    Cloud["OpenAI Cloud\napi.openai.com\n(Blocked by Default)"]

    User --> Web
    Web --> MW
    MW --> Health
    MW --> Agents
    MW --> Gateway
    Agents --> Gateway
    Agents --> DB
    Agents --> Audit
    Gateway --> Audit
    Audit --> DB
    Health --> DB
    Gateway --> Demo
    Gateway --> LMS
    Gateway -. "403 unless opt-in + key" .-> Cloud
```

Full C4 Context/Container diagrams, request sequence flows, and database schema details live in [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) and [`docs/architecture/ERD.md`](docs/architecture/ERD.md).

---

## Tech Stack

| Layer | Technology | Notes |
| :--- | :--- | :--- |
| **Backend API** | Python `3.14` (`uv`), FastAPI, Pydantic v2, httpx | `3.13` fallback (`ADR-0003`); `Ruff` + `mypy --strict` + `pytest` (branch coverage `>= 85%`) |
| **Database** | MySQL `8.4 LTS`, SQLAlchemy 2, Alembic | `compose.yaml` binds `127.0.0.1:3309` to avoid colliding with native `:3306` instances |
| **Frontend** | Node.js `24`, `pnpm`, Next.js `16.5.3` (Turbopack), React `19.3.1`, TypeScript `6.0.3`, Tailwind CSS `4.3.5` | `@tanstack/react-query`, `Zod`, `ESLint`, `Vitest 5.1.2` |
| **Local AI** | LM Studio / Bionic (`nvidia/nemotron-3-nano-4b`) + `DemoAdapter` | No paid API key required for local dev or CI |
| **Security & CI** | `gitleaks`, GitHub Actions (SHA-pinned), ED25519 SSH signing | `Backend`, `Frontend`, and `MySQL 8.4` jobs run on every PR and push to `main` |

---

## Quickstart

### Prerequisites

- **Git** (`2.40+`)
- **Python `3.14`** and **[`uv`](https://docs.astral.sh/uv/)**
- **Node.js `24`** and **`pnpm`**
- **Docker** (for the isolated MySQL `8.4 LTS` container on `127.0.0.1:3309`)
- **Optional:** [LM Studio](https://lmstudio.ai/) / Bionic serving an OpenAI-compatible endpoint at `http://127.0.0.1:1234/v1`

### 1. Clone and configure environment

```bash
git clone [https://github.com/One0/AgentForge.git](https://github.com/One0/AgentForge.git)
cd AgentForge

cp .env.example .env
chmod 600 .env
```

Edit `.env` to set a local `MYSQL_PASSWORD` (and adjust `LM_STUDIO_DEFAULT_MODEL` if your local model differs from `nvidia/nemotron-3-nano-4b`). Never commit `.env` — it is gitignored and scanned by `gitleaks`.

Keep `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` for local-first operation.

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

> **Note:** `compose.yaml` binds MySQL `8.4` to `127.0.0.1:3309` so existing native MySQL installations on port `3306` remain untouched.

### 4. Run backend and frontend dev servers

Open two terminals:

```bash
make api-dev
```

```bash
make web-dev
```

Open **`http://localhost:3000`** or **`http://127.0.0.1:3000`** (development CORS accepts both loopback origins strictly outside `production`, with `allow_credentials=False` and no wildcards).

### 5. Verify live stack

```bash
curl -sS [http://127.0.0.1:8000/health/ready](http://127.0.0.1:8000/health/ready)
curl -sS -X POST [http://127.0.0.1:8000/api/v1/providers/openai/test](http://127.0.0.1:8000/api/v1/providers/openai/test)
curl -sS -X POST [http://127.0.0.1:8000/api/v1/providers/lm-studio/test](http://127.0.0.1:8000/api/v1/providers/lm-studio/test)
```

Expected behavior: `/health/ready` reports `"ready": true`, `openai/test` fails closed with `403 cloud_egress_denied`, and `lm-studio/test` connects if LM Studio / Bionic is running on `:1234`.

Interactive OpenAPI docs are available in non-production environments at **`http://127.0.0.1:8000/docs`**.

---

## Security Model

Security controls are enforced in code rather than documentation alone:

| Control | Mechanism | Verification |
| :--- | :--- | :--- |
| **Cloud Egress Gate (`T-08`)** | `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` by default; cloud adapter calls return `403 cloud_egress_denied` even if an API key is configured | `apps/api/tests/test_providers.py` + live smoke |
| **SSRF & Secret Lookup (`T-10`)** | `validate_provider_url()` restricts local adapters to loopback, cloud adapters to HTTPS + host allowlist (`api.openai.com`), blocks embedded credentials/query/fragment/metadata (`169.254.169.254`)/private/ambiguous IP literals, and disables redirects (`follow_redirects=False`); `ALLOWED_API_KEY_ENV_VARS` rejects arbitrary env-var reads (`400 invalid_env_var_reference`) | `apps/api/src/agentforge_api/modules/providers/security.py` |
| **Least-Privilege Agents (`T-03`)** | Server-side allowlist (`repo:read`, `models:generate`, `audit:read`, `docs:write_draft`); high-risk scopes (`shell:exec`, `git:push`, `git:merge`, `fs:delete`, `cloud:egress_override`) return `400 permission_denied_by_policy` | `apps/api/src/agentforge_api/modules/agents/permissions.py` |
| **Redacted Audit Trail** | `build_audit_log()` and `agent_runs.result_summary_json` exclude raw prompts, completion text, and credentials while preserving token/latency telemetry and `correlation_id` | `apps/api/src/agentforge_api/core/redaction.py` |
| **Hard Execution Bounds** | DB `CHECK` constraints and Pydantic validation cap `max_tokens` (`1–4096`), `max_steps` (`1–20`), `timeout_seconds` (`1–120`), and dry-run `effective_max_tokens = min(requested, agent.max_tokens)` | `0002_agent_studio_tables.py` |
| **Supply Chain & CI** | All 4 GitHub Actions pinned to verified 40-char commit SHAs with `permissions: contents: read` and `persist-credentials: false`; `gitleaks` scans history; commits and release tags use ED25519 SSH signing | `.github/workflows/ci.yml` |
| **HTTP Hardening** | Explicit `nosniff`, `X-Frame-Options: DENY`, `referrer-policy: no-referrer`, `cache-control: no-store`, and strict CORS (single-origin in `production`, loopback pair only in dev/test) | `apps/api/src/agentforge_api/main.py` |

See [`SECURITY.md`](SECURITY.md) for vulnerability reporting and [`docs/security/THREAT_MODEL.md`](docs/security/THREAT_MODEL.md) for the full STRIDE matrix and residual risks (including DNS rebinding protection before ever supporting non-allowlisted external hosts).

---

## API & Web Routes

### Web Workspace (`apps/web`)

| Route | Module | Purpose |
| :--- | :--- | :--- |
| `/` | Command Center | 5-node Demo Mode pipeline, Approval Gate Inspector, `⌘K` Command Palette, live backend diagnostics |
| `/models` | Model Gateway | Provider overview, live connectivity test, model discovery, and `Generate` playground (`DEMO` vs `LIVE` output) |
| `/agents` | Agent Studio | Persistent agent CRUD, budget controls, locked permission display, dry-run preview, and run metadata history |

### Backend API (`apps/api`)

| Method & Path | Description |
| :--- | :--- |
| `GET /health` | Process liveness probe (does not hit MySQL or LM Studio) |
| `GET /health/ready` | Readiness probe checking MySQL `8.4` connectivity (`SELECT 1`) |
| `GET /api/v1/system/status` | Safe runtime snapshot (mode, egress flag, default model, boolean key flags) |
| `GET /api/v1/providers` | List registered adapters (`demo`, `lm-studio`, `openai`) and egress status |
| `POST /api/v1/providers/{slug}/test` | Probe provider connectivity with redacted audit logging |
| `GET /api/v1/providers/{slug}/models` | Discover models from the selected provider |
| `POST /api/v1/models/generate` | Policy-enforced generation endpoint (`403` when cloud egress is disabled) |
| `GET /api/v1/agents` | List persisted agents plus allowed and locked permission scopes |
| `POST /api/v1/agents` | Create a least-privilege agent template (`409` on duplicate slug, `400` on locked scope) |
| `GET /api/v1/agents/{slug}` | Fetch a single agent definition |
| `PATCH /api/v1/agents/{slug}` | Update agent config and increment `version` |
| `DELETE /api/v1/agents/{slug}` | Delete agent and cascade-delete associated `agent_runs` |
| `GET /api/v1/agents/{slug}/runs` | List recent redacted dry-run metadata entries |
| `POST /api/v1/agents/{slug}/dry-run` | Execute a budget-capped dry-run routed through `ModelGatewayService` |

---

## Quality Gates & Common Commands

| Command | What it runs |
| :--- | :--- |
| `make api-dev` | FastAPI dev server (`127.0.0.1:8000`) with reload |
| `make web-dev` | Next.js dev server (`127.0.0.1:3000`, Turbopack) |
| `make api-check` | `Ruff` lint & format check, `mypy --strict`, `pytest` with branch coverage (`>= 85%`) |
| `make api-format` | Format Python backend with `Ruff` |
| `make api-typecheck` | Run strict `mypy` across `src` and `tests` |
| `make web-check` | `ESLint`, `next typegen && tsc --noEmit`, `Vitest`, and production `next build` |
| `make secret-check` | `gitleaks git . --no-banner --redact` (full Git history) |
| `make secret-check-dir` | `gitleaks dir . --no-banner --redact` (working tree scan) |
| `make compose-up` / `make compose-status` | Start and inspect the isolated Docker MySQL `8.4` service |
| `make db-migrate` / `make db-downgrade` / `make db-current` | Apply, revert one revision, or inspect current Alembic head |

---

## Repository Structure

```text
AgentForge/
├── .github/workflows/ci.yml       # SHA-pinned CI (Backend, MySQL 8.4, Frontend)
├── apps/
│   ├── api/
│   │   ├── alembic/versions/      # 0001_initial_core_tables, 0002_agent_studio_tables
│   │   ├── src/agentforge_api/
│   │   │   ├── core/              # config, database, errors, logging, redaction
│   │   │   └── modules/           # health, audit, providers, agents
│   │   └── tests/                 # unit, contract, SSRF, policy, and route tests
│   └── web/
│       └── src/
│           ├── app/               # /, /models, /agents routes
│           ├── features/          # demo-pipeline state & roadmap data
│           ├── shared/            # env, typed API clients (Zod), UI primitives
│           ├── widgets/           # app-shell, command-center, model-gateway, agent-studio
│           └── __tests__/         # Vitest + React Testing Library suites
├── docs/
│   ├── architecture/              # ARCHITECTURE.md, ERD.md, adr/ADR-0001..0006
│   ├── design/                    # DESIGN_V2_SUMMARY.md
│   ├── engineering/               # PROJECT_STATE.md, AI_HANDOFF.md, VERIFICATION.md
│   ├── missions/                  # PROGRESS.md
│   └── security/                  # THREAT_MODEL.md
├── compose.yaml                   # Isolated MySQL 8.4 LTS container (127.0.0.1:3309)
├── Makefile                       # Standardized local dev, DB, QA, and security targets
└── CHANGELOG.md                   # Keep a Changelog history (v0.1.0 - 2026-12-25)
```

---

## Documentation

### Architecture & ADRs
- [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) — C4 diagrams, component overview, and Model Gateway sequence flow
- [`docs/architecture/ERD.md`](docs/architecture/ERD.md) — Target and implemented MySQL `8.4` schema
- [`ADR-0001`](docs/architecture/adr/ADR-0001-modular-monolith.md) Modular Monolith · [`ADR-0002`](docs/architecture/adr/ADR-0002-license-apache-2.md) Apache-2.0 · [`ADR-0003`](docs/architecture/adr/ADR-0003-python-314-uv.md) Python `3.14` & `uv` · [`ADR-0004`](docs/architecture/adr/ADR-0004-mysql-84-native-first.md) MySQL `8.4` · [`ADR-0005`](docs/architecture/adr/ADR-0005-local-first-model-gateway.md) Local-First (Superseded) · [`ADR-0006`](docs/architecture/adr/ADR-0006-provider-adapter-contract.md) Provider Adapter & Egress Policy · [`ADR-0007`](docs/architecture/adr/ADR-0007-cloud-first-strategy-and-vps-hosting.md) Cloud-First & VPS Hosting

### Design, Security & Engineering Continuity
- [`docs/design/DESIGN_V2_SUMMARY.md`](docs/design/DESIGN_V2_SUMMARY.md) — Accepted **DESIGN V2** visual system
- [`docs/security/THREAT_MODEL.md`](docs/security/THREAT_MODEL.md) — STRIDE analysis, mitigations, and residual risks
- [`docs/engineering/VERIFICATION.md`](docs/engineering/VERIFICATION.md) — Recorded evidence log for Missions `001`–`011` and `SMOKE 01–12`
- [`docs/engineering/PROJECT_STATE.md`](docs/engineering/PROJECT_STATE.md) · [`docs/engineering/AI_HANDOFF.md`](docs/engineering/AI_HANDOFF.md) · [`docs/missions/PROGRESS.md`](docs/missions/PROGRESS.md)
- [`CHANGELOG.md`](CHANGELOG.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) · [`SECURITY.md`](SECURITY.md) · [`AGENTS.md`](AGENTS.md)

---

## Roadmap

- **`v0.1.0` — Genesis (Released `2026-12-25`):** Core API, MySQL `8.4` (`0001`–`0002`), Model Gateway with SSRF/egress policy, Agent Studio with dry-run previews, `DESIGN V2` workspace, SHA-pinned CI, and ED25519-signed release.
- **`v0.2.0` (Planned):** MySQL integration test coverage for `agents/repository.py`, UI XP readout sync, persistent workflows and approval gates (`workflows`, `workflow_steps`, `approvals`), and read-only `audit_logs` explorer in the web UI.
- **`v0.3.0` (Planned):** Isolated execution sandboxing for approved tools, extended provider adapters, and DNS rebinding protections for any future external non-allowlisted endpoints.

---

## Contributing & Security

Contributions are welcome — please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) before opening a pull request. Security issues should be reported privately as described in [`SECURITY.md`](SECURITY.md) rather than in public issues.

## License & Attribution

Licensed under the [Apache License, Version 2.0](LICENSE) — see [`NOTICE`](NOTICE) for attribution details.

Copyright &copy; 2026 **Internet Terminal Advanced Technologies Sp. z o.o.** (`One0/AgentForge`).
