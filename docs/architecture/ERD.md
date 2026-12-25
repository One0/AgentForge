
# AgentForge Database Design & Target ERD

* **Engine:** MySQL `8.4 LTS` (`InnoDB`, `utf8mb4`, `utf8mb4_unicode_ci`)
* **Migration Tool:** Alembic (`apps/api/alembic/`)
* **Current Revision on `main`:** `0001_initial_core_tables`
* **Last Updated:** 2026-12-24

## 1. Implementation Scope

| Table | Status | Mission / Release | Purpose |
| --- | --- | --- | --- |
| `providers` | **Implemented** | `005` (`v0.1.0`) | AI provider adapter configs; stores `api_key_env_var`, never raw keys. |
| `audit_logs` | **Implemented** | `005` (`v0.1.0`) | Redacted security, policy, and orchestration event log. |
| `agents` | **Implemented** | `010` (`v0.1.0`) | Agent definitions, prompts, hard limits, and permission scopes. |
| `agent_runs` | **Implemented** | `010` (`v0.1.0`) | Individual execution records (latency, token metrics, demo flag, outcome). |
| `workflows` | **Implemented** | `013` (`v0.2.0-dev`) | Versioned graph definitions for Workflow Studio. |
| `workflow_runs` | **Implemented** | `013` (`v0.2.0-dev`) | Durable execution state machine with idempotency key and checkpoints. |
| `approvals` | **Implemented** | `013` (`v0.2.0-dev`) | Human-in-the-loop Approval Gates linked to paused runs. |

---

## 2. Entity-Relationship Diagram

*(Entities `providers` and `audit_logs` exist in migration `0001_initial_core_tables`. All other entities represent the planned target schema for `v0.1.0`–`v0.2.0`.)*

```mermaid
erDiagram
    providers {
        string id PK "CHAR/VARCHAR(36) UUID"
        string slug UK "VARCHAR(64) indexed"
        string display_name "VARCHAR(120)"
        string provider_type "VARCHAR(32)"
        string base_url "VARCHAR(512) nullable"
        string default_model "VARCHAR(128) nullable"
        bool is_local "DEFAULT 1"
        bool is_enabled "DEFAULT 1"
        string api_key_env_var "VARCHAR(128) nullable, env name only"
        int timeout_seconds "CHECK >= 1, DEFAULT 60"
        int max_retries "CHECK 0..10, DEFAULT 2"
        json metadata_json "nullable"
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }

    audit_logs {
        string id PK "VARCHAR(36) UUID"
        string event_type "VARCHAR(64) indexed"
        string actor_type "VARCHAR(32)"
        string actor_id "VARCHAR(128)"
        string resource_type "VARCHAR(64)"
        string resource_id "VARCHAR(128) nullable"
        string outcome "VARCHAR(32)"
        string correlation_id "VARCHAR(64) indexed"
        json details_json "redacted via redact_mapping()"
        datetime created_at "UTC indexed"
    }

    agents {
        string id PK "PLANNED - VARCHAR(36)"
        string slug UK "VARCHAR(64)"
        string name "VARCHAR(120)"
        string role "VARCHAR(64)"
        string provider_id FK "references providers.id"
        string model_name "VARCHAR(128)"
        string system_prompt "TEXT"
        int max_tokens "CHECK >= 1"
        int max_steps "CHECK >= 1"
        int timeout_seconds "CHECK >= 1"
        json permissions_json "least-privilege scopes"
        int version "DEFAULT 1"
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }

    agent_runs {
        string id PK "PLANNED - VARCHAR(36)"
        string agent_id FK "references agents.id"
        string provider_id FK "references providers.id"
        string status "queued/running/succeeded/failed/cancelled"
        bool is_demo "explicit Demo Mode flag"
        int prompt_tokens "nullable"
        int completion_tokens "nullable"
        int latency_ms "nullable"
        string correlation_id "VARCHAR(64)"
        json result_summary_json "redacted"
        datetime created_at "UTC"
    }

    workflows {
        string id PK "PLANNED - VARCHAR(36)"
        string slug UK "VARCHAR(64)"
        string name "VARCHAR(120)"
        int version "DEFAULT 1"
        json graph_json "validated DAG/graph nodes and edges"
        datetime created_at "UTC"
    }

    workflow_runs {
        string id PK "PLANNED - VARCHAR(36)"
        string workflow_id FK "references workflows.id"
        string idempotency_key UK "prevents duplicate execution"
        string status "pending/running/paused/succeeded/failed/cancelled"
        json checkpoint_json "durable resume state"
        datetime started_at "UTC"
        datetime finished_at "UTC nullable"
    }

    approvals {
        string id PK "PLANNED - VARCHAR(36)"
        string workflow_run_id FK "references workflow_runs.id"
        string action_type "VARCHAR(64)"
        string risk_level "low/medium/high/critical"
        string status "pending/approved/rejected/expired"
        string decided_by "VARCHAR(128) nullable"
        string decision_note "VARCHAR(500) nullable, redacted"
        datetime created_at "UTC"
        datetime decided_at "UTC nullable"
    }

    providers ||--o{ agents : "supplies model for"
    providers ||--o{ agent_runs : "executes"
    agents ||--o{ agent_runs : "produces"
    workflows ||--o{ workflow_runs : "instantiates"
    workflow_runs ||--o{ approvals : "pauses for"

```

---

## 3. Design Rationale

* **UUID String Primary Keys (`VARCHAR(36)`):** Avoids enumerable sequential IDs across API endpoints and simplifies future import/export of agents and workflows across environments.
* **No Plaintext Secrets in `providers`:** Storing `api_key_env_var` instead of raw API keys prevents credential leakage from DB dumps, backups, or misconfigured queries during `v0.1.0`.
* **Database-Enforced Bounds:** `CHECK` constraints on `providers` (`timeout_seconds >= 1`, `max_retries` between `0` and `10`) backstop application-level Pydantic validation.
* **Logical References in `audit_logs`:** `audit_logs` avoids strict foreign keys to mutable entities (`resource_type`, `resource_id`) so historical audit trails survive deletions of test/draft resources.
* **Idempotency & Checkpoints (Planned `v0.2.0`):** `workflow_runs.idempotency_key` protects against duplicate execution on retries or double-clicks.
* **MySQL 8.4 Note on Timezones:** SQLAlchemy columns use `DateTime(timezone=True)`, and application helpers supply UTC timestamps (`_utc_now()`). Server-side `CURRENT_TIMESTAMP` relies on session/server UTC configuration; future migrations and queries should continue normalizing timestamps to UTC in Python.

## 4. Migration Safety Rules

* Every schema change goes through a new reversible Alembic revision under `apps/api/alembic/versions/`.
* CI validates `alembic upgrade head` -> `alembic downgrade base` -> `alembic upgrade head` against a real `mysql:8.4` container on every PR.
* Destructive migrations on populated environments require an explicit Human Approval Gate and a verified backup plan.

## Auth & RBAC Tables (`0004_auth_users_and_sessions`)

- **`users`**: `id` (PK), `username` (UNIQUE), `display_name`, `password_hash` (scrypt), `role` (`CHECK IN ('admin','operator','viewer')`), `is_active`, `failed_login_count` (`CHECK >= 0`), `locked_until`, `last_login_at`, timestamps.
- **`auth_sessions`**: `id` (PK), `user_id` (FK `users.id` `ON DELETE CASCADE`), `token_hash` (SHA-256, UNIQUE), `ip_address`, `user_agent`, `created_at`, `last_seen_at`, `expires_at`, `revoked_at`.
- **`auth_login_attempts`**: `id` (PK), `ip_address`, `username_norm`, `succeeded`, `attempted_at` (indexed on `(ip_address, attempted_at)` and `(username_norm, attempted_at)`).
