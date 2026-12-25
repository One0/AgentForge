# Changelog

All notable changes to AgentForge will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
