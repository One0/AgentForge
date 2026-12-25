# AgentForge Architecture Overview

- **Version Target:** `v0.2.0-dev` (released baseline: `v0.1.0 — Genesis` @ `c28ffe8`)
- **Last Updated:** 2026-12-25
- **Baseline Commit:** `main` @ `4a905fb` (Alembic `0003_workflows_and_approvals`)
- **Target Direction:** Cloud-First AI & VPS/Dedicated Server Hosting with Local Parity ([ADR-0007](adr/ADR-0007-cloud-first-strategy-and-vps-hosting.md))
- **Style:** Modular Monolith ([ADR-0001](adr/ADR-0001-modular-monolith.md))

## 1. Status Key

- **Implemented:** Present and verified on `main` @ `4ea9c3d`.
- **Planned:** Designed in this blueprint for upcoming missions (`007`–`024`).

---

## 2. C4 Level 1 — System Context

```mermaid
flowchart TB
    dev["Developer / Owner\nLocal workstation user"]
    af["AgentForge Platform\nCloud-First target (ADR-0007)\nVPS/Dedicated or Local Parity"]
    cloud["Primary Cloud LLM Trio (Target)\nOpenAI / Anthropic / Google Gemini\nGated by outbound DLP & budgets"]
    lms["LM Studio Server (Fallback)\n127.0.0.1:1234/v1\nOptional local/private inference"]
    gh["GitHub API & CLI\nRead-only by default\nPlanned v0.3.0"]

    dev -->|"Uses UI, CLI, and Approval Gates\nlocalhost"| af
    af -->|"Local inference\nDefault when enabled"| lms
    af -.->|"Opt-in inference only\nAGENTFORGE_ALLOW_CLOUD_EGRESS=true"| cloud
    af -.->|"Repository inspection\nExplicit approval for writes"| gh

```

### Trust Assumptions (Current `local` Profile vs Target VPS `cloud` Profile — `ADR-0007`)

* AgentForge assumes a **single-user local workstation** binding API and database ports strictly to `127.0.0.1`.
* Exposing the API beyond loopback requires introducing authentication, authorization, and TLS first (out of scope for `v0.1.0`).
* Local source code and prompts are **not** sent to external cloud APIs unless `AGENTFORGE_ALLOW_CLOUD_EGRESS=true` and a provider key is explicitly configured.

---

## 3. C4 Level 2 — Container Architecture

```mermaid
flowchart TB
    user["Developer Browser"]
    web["Web App — apps/web\nNext.js App Router + TS strict\nDESIGN V2 — Planned Mission 007-008"]
    cli["CLI — apps/cli\nPython + Typer + Rich\nPlanned v0.5.0"]
    api["Backend API — apps/api\nFastAPI + Pydantic v2 + SQLAlchemy 2\nPython 3.14 via uv — Implemented Core"]
    db["MySQL 8.4 LTS\nNative Homebrew or compose.yaml\n127.0.0.1:3309 dev / 3306 CI — Implemented"]
    lms["LM Studio\n127.0.0.1:1234/v1\nLocal inference"]
    cloud["Cloud LLM Providers\nOpt-in HTTPS egress only"]

    user -->|"HTTP localhost:3000"| web
    web -->|"REST JSON + SSE\nCORS restricted to AGENTFORGE_WEB_ORIGIN"| api
    cli -.->|"REST JSON"| api
    api -->|"PyMySQL + Alembic\nURL.create + SecretStr"| db
    api -.->|"HTTPX adapter — Planned Mission 009"| lms
    api -.->|"HTTPS adapter gated by Egress Policy"| cloud

```

### Container Responsibilities

| Container | Status | Responsibility |
| --- | --- | --- |
| `apps/api` | Implemented (core & DB) | Runtime settings, secret redaction, structured JSON logging, health/readiness probes, SQLAlchemy 2 + Alembic persistence, upcoming Model Gateway & Agent Studio APIs. |
| `MySQL 8.4 LTS` | Implemented | Durable storage (`InnoDB`, `utf8mb4_unicode_ci`). Managed exclusively via Alembic migrations. |
| `apps/web` | Implemented (`/`, `/models`, `/agents`, `/audit`) | DESIGN V2 shell (Command Center + Live Workflows, Model Gateway, Agent Studio, read-only Audit Logs Explorer, `⌘K` palette). |
| `apps/cli` | Planned (`v0.5.0`) | Scriptable terminal interface targeting the same typed REST API contracts. |

---

## 4. Backend Component Architecture (`apps/api`)

```mermaid
flowchart LR
    subgraph Core["core/ — Implemented"]
        cfg["config.py\nSettings & validators"]
        red["redaction.py\nSecret masking"]
        log["logging.py\nJSON + correlation_id"]
        err["errors.py\nErrorResponse handlers"]
        dbcore["database.py\nEngine, Session, Probe"]
    end

    subgraph Mods["modules/"]
        health["health/\nImplemented\n/health, /health/ready, /system/status"]
        prov["providers/\nModels Implemented\nAdapters Planned Mission 009"]
        audit["audit/\nModels Implemented\nbuild_audit_log"]
        agents["agents/\nPlanned Mission 010"]
        wf["workflows & approvals/\nPlanned v0.2.0"]
    end

    health --> cfg
    health --> dbcore
    prov --> dbcore
    audit --> dbcore
    audit --> red
    log --> red
    err --> red
    agents -.-> prov
    agents -.-> audit
    wf -.-> agents

```

### Boundary Rules

* Modules import shared infrastructure from `core/` and call neighboring domains through explicit service/interface layers rather than reaching into internal ORM sessions arbitrarily.
* **No Redis, Kubernetes, or microservices** are introduced without a documented ADR explaining the concrete bottleneck.
* Every external input (HTTP payloads, LLM responses, repository content, tool outputs) is treated as **untrusted**.

---

## 5. Sequence Diagram — Model Gateway & Cloud Egress Gate (Planned `Mission 009`)

```mermaid
sequenceDiagram
    participant UI as "Web UI / Client"
    participant API as "FastAPI Router"
    participant GW as "ModelGatewayService"
    participant POL as "Egress & Budget Policy"
    participant ADP as "ProviderAdapter"
    participant AUD as "AuditLog (redacted)"

    UI->>API: "POST /api/v1/models/generate"
    API->>GW: "Validated request + correlation_id"
    GW->>POL: "Check provider.is_local, allow_cloud_egress, token/timeout limits"
    alt "Cloud provider while allow_cloud_egress=false"
        POL-->>GW: "Deny (cloud_egress_denied)"
        GW->>AUD: "Write redacted denial event"
        GW-->>API: "AppError 403 cloud_egress_denied"
        API-->>UI: "Structured ErrorResponse"
    else "Allowed (Demo / Local / Opt-in Cloud)"
        POL-->>GW: "Allow with hard timeout & max_tokens"
        GW->>ADP: "generate(request)"
        ADP-->>GW: "ModelResponse (text, usage, latency_ms)"
        GW->>AUD: "Write redacted usage event (token counts kept)"
        GW-->>API: "Typed response with mode badge"
        API-->>UI: "200 OK + X-Correlation-ID"
    end

```

---

## 6. Architectural Invariants

1. **Zero-I/O Liveness:** `GET /health` never blocks on MySQL or LM Studio; subsystem probing lives in `GET /health/ready` (and future `/api/v1/providers/{slug}/test`).
2. **No Plaintext Secrets in DB or Logs:** `providers` stores `api_key_env_var` names only; `Settings` wraps credentials in `SecretStr`; `redaction.py` scrubs messages, exception traces, error details, and audit JSON while preserving safe token metrics (`prompt_tokens`, `completion_tokens`, `max_tokens`).
3. **Explicit Demo Labeling:** Any response generated by `DemoAdapter` carries an unambiguous demo flag (`demo_mode: true` / `provider: "demo"`) so simulated data is not mistaken for live inference.
4. **Hard Execution Bounds:** Every future provider call, agent run, and workflow step enforces finite `timeout_seconds`, `max_retries`, `max_tokens`, and `max_steps`.
5. **Human Approval Gates:** Destructive actions, git mutations, releases, and high-risk tool executions pause for explicit owner approval.

## 7. Related Documents

* [Database Design & ERD](ERD.md)
* [ADR-0006: Provider Adapter Contract](adr/ADR-0006-provider-adapter-contract.md)
* [STRIDE Threat Model](../security/THREAT_MODEL.md)
* [DESIGN V2 Summary](../design/DESIGN_V2_SUMMARY.md)
