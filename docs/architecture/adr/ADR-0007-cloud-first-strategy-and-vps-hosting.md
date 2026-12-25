# ADR-0007: Cloud-First Model Strategy & VPS/Dedicated Server Hosting

- **Status:** Accepted (target architecture; runtime migration phased across `v0.2.0`–`v0.3.0`)
- **Date:** 2026-12-25
- **Supersedes:** [ADR-0005](ADR-0005-local-first-model-gateway.md)
- **Related ADRs:** [ADR-0001](ADR-0001-modular-monolith.md), [ADR-0004](ADR-0004-mysql-84-native-first.md), [ADR-0006](ADR-0006-provider-adapter-contract.md)

## Context

AgentForge started with a strict local-first stance (`ADR-0005`) to validate the modular monolith, MySQL `8.4` persistence, security boundaries, and CI at zero API cost. Going forward, the owner wants AgentForge to:

1. Use frontier **cloud LLM models** as the primary reasoning engine, prioritizing **OpenAI**, **Anthropic**, and **Google Gemini**.
2. Transition hosting from the owner's local workstation to a **self-managed VPS / Dedicated Server**, while **preserving full local execution parity** via environment variables and Docker Compose.

## Decision

Adopt a **Cloud-First, Local-Capable** architecture built on the existing modular monolith (`ADR-0001`) and `ProviderAdapter` contract (`ADR-0006`).

### 1. Provider Priority & Fallback Tiers

1. **Primary Cloud Tier (Target Default in `cloud` Profile):**
   - **OpenAI** (`OpenAICloudAdapter`, existing — `OPENAI_API_KEY`)
   - **Anthropic** (`AnthropicCloudAdapter`, planned — `ANTHROPIC_API_KEY`)
   - **Google Gemini** (`GeminiCloudAdapter`, planned — `GEMINI_API_KEY`)
2. **Offline / CI Tier (Preserved):** `DemoAdapter` remains available with zero keys and deterministic outputs so CI pipelines, onboarding previews, and unit tests stay free of paid API spend.
3. **Optional Local / Private Fallback (Preserved):** `LMStudioAdapter` remains supported for private or air-gapped local inference on loopback (`127.0.0.1:1234/v1`).

### 2. Deployment Profile Parity (`local` vs `cloud`)

Introduce `AGENTFORGE_DEPLOYMENT_PROFILE` (`local` | `cloud`, default `local` during transition):

- **`local` Profile (Current Default):** Single-owner loopback assumption (`127.0.0.1`), local Docker MySQL `8.4` (`127.0.0.1:3309`), and explicit opt-in cloud egress (`AGENTFORGE_ALLOW_CLOUD_EGRESS=false` by default until outbound guards are wired into `ModelGatewayService.generate()`).
- **`cloud` Profile (Target VPS / Dedicated Server):**
  - Requires `https://` for `AGENTFORGE_WEB_ORIGIN` when `AGENTFORGE_ENV=production`.
  - Runs `apps/web`, `apps/api`, and MySQL `8.4` behind a TLS-terminating reverse proxy (e.g., Caddy or Nginx) on a private internal network/loopback bind — ports `3306`/`3309`/`8000` must not be exposed publicly.
  - Supports running the exact same codebase and container images locally by switching `.env` values back to `local`.

### 3. Mandatory Security Gates Before Public VPS Exposure or Default Cloud Egress

Switching defaults to Cloud-First does **not** weaken the security posture defined in [THREAT_MODEL.md](../../security/THREAT_MODEL.md):

- **Authentication & Authorization (`T-02`):** Implement owner/user auth, session hardening, RBAC, and rate limiting **before** binding AgentForge behind a public VPS domain.
- **Outbound Secret Scrubbing (`T-08`, `T-09`):** Wire `modules/providers/outbound_guard.py` into `ModelGatewayService.generate()` (and agent dry-runs) to block high-confidence API keys, private keys, Bearer tokens, and `.env` assignments before payloads leave the host.
- **Allowlisted Key Lookup & SSRF Controls (`T-10`):** Retain `ALLOWED_API_KEY_ENV_VARS` (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`), HTTPS-only vendor host allowlists, `follow_redirects=False`, and zero raw API keys in MySQL.
- **Cost & Token Budgets (`T-11`):** Track provider/model usage and enforce per-run and daily token/spend ceilings in `agent_runs` and `audit_logs` before autonomous multi-step cloud runs.
- **VPS Operations (`T-14`):** Key-only SSH, minimal firewall (`80`/`443` + restricted SSH), automated OS security updates, secret injection outside Git, and encrypted off-site MySQL `8.4` backups with periodic restore drills.

## Consequences

- **Benefits:** Access to frontier reasoning quality across three major vendors (mitigating single-vendor lock-in and outages), reproducible self-hosted VPS operations with predictable infrastructure, and continued zero-cost CI via `DemoAdapter`.
- **Trade-offs & Costs:** Introduces variable API billing (requiring budgets/telemetry), raises the priority of outbound DLP and authentication/TLS before cloud deployment, and adds VPS patching/backup ownership compared to a managed PaaS.
- **Migration Honesty:** Until the follow-up implementation missions complete, `main` keeps `AGENTFORGE_DEPLOYMENT_PROFILE=local` and `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` as runtime defaults; documentation must distinguish current runtime behavior from target architecture.

## Related Documents

- [ARCHITECTURE.md](../ARCHITECTURE.md)
- [THREAT_MODEL.md](../../security/THREAT_MODEL.md)
