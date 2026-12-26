# AgentForge Threat Model (STRIDE)

- **Version Target:** `v0.2.0-dev` (living document aligned with `ADR-0007` Cloud-First target)
- **Last Updated:** 2026-12-25
- **Baseline Commit:** `main` @ `4a905fb`
- **Frameworks Referenced:** STRIDE, OWASP Top 10, OWASP Top 10 for LLM Applications, Least Privilege, Defense in Depth

## 1. Protected Assets

1. **Local source code & project files** on the developer's workstation.
2. **API credentials & DB secrets** (`.env`, `MYSQL_PASSWORD`, future `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY`, GitHub tokens).
3. **Host OS & network integrity** (preventing unintended shell commands, arbitrary file writes, or SSRF).
4. **Database & audit trail integrity** (`providers`, `audit_logs`, future runs and approvals).
5. **Developer trust in Demo vs Live outputs** (preventing spoofed/hallucinated statuses or unapproved GitHub actions).

## 2. Trust Boundaries

- **TB-1:** Browser / HTTP client -> FastAPI (`apps/api`)
- **TB-2:** FastAPI -> MySQL `8.4` (`127.0.0.1:3309` dev / `3306` CI)
- **TB-3:** FastAPI -> Local LM Studio (`127.0.0.1:1234/v1`)
- **TB-4:** FastAPI -> External Cloud LLM APIs (gated by `AGENTFORGE_ALLOW_CLOUD_EGRESS`)
- **TB-5:** External / LLM-generated content (prompts, diffs, repo files, tool outputs) -> AgentForge logic & UI
- **TB-6:** Local developer workspace / `.env` -> Git repository / public GitHub (`One0/AgentForge`)

---

## 3. STRIDE Analysis

*(Status labels describe the exact state on `main` @ `4ea9c3d`: **Implemented**, **Partial**, or **Planned**.)*

| ID | Category | Threat Scenario | LLM / OWASP Angle | Mitigation | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **T-01** | **Spoofing** | Forged `X-Correlation-ID` injects newlines or bogus log entries (log injection / CRLF). | Injection / Logging | Regex allowlist `^[A-Za-z0-9._\-]{1,64}$` in `main.py`; invalid values replaced by `uuid4().hex`; single-line JSON formatter in `logging.py`. | **Implemented** |
| **T-02** | **Spoofing** | Unauthorized caller hits API if host port is exposed on shared LAN/Wi-Fi. | Broken Access Control | Default host `127.0.0.1`; `compose.yaml` binds strictly to `127.0.0.1`. Mission 018 (`0004_auth_users_and_sessions`) implements stdlib `scrypt` password hashing, opaque `HttpOnly`/`SameSite` cookie sessions (SHA-256 stored in `auth_sessions`, `Secure` enforced in `cloud` + `production`), Origin/Referer CSRF validation, persistent login throttling/lockout (`auth_login_attempts` + `users.failed_login_count`), centralized fail-closed RBAC (`viewer` < `operator` < `admin` in `modules/auth/policy.py`), and no public signup (`bootstrap-admin` CLI). `local` loopback stays convenient unless `AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=true`; `cloud` fails closed with `401`/`403`. Reverse proxy TLS termination remains mandatory before VPS rollout (`T-14`). | **Partial** (loopback-only assumption) |
| **T-03** | **Tampering** | Malicious or buggy agent modifies GitHub repository (`push`, `merge`, `release`) or deletes local files without consent. | Excessive Agency (LLM) | Read-only GitHub defaults; mandatory Human Approval Gates; `agents/permissions.py` enforces least-privilege allowlist and rejects `shell:exec`, `git:push`, `git:merge`, `fs:delete`, and `cloud:egress_override` (`400 permission_denied_by_policy`). Mission 013 adds server-enforced workflow action allowlists and atomic Human Approval Gates (`SELECT ... FOR UPDATE`, redacted decisions). Execution sandboxing arrives in `v0.3`. | **Partial** (policy enforced in `Mission 010`; sandbox planned) |
| **T-04** | **Tampering** | Prompt injection inside repository README/code/issues tricks an agent into bypassing role limits or invoking tools. | Prompt Injection (LLM) | Treat all repo/model outputs as untrusted; separate instructions from data; strict Pydantic validation; least-privilege tool allowlists + approval gates. Detection alone is not treated as a full defense. | **Planned** (`v0.1`–`v0.3`) |
| **T-05** | **Tampering** | SQL injection or unsafe DSN interpolation via DB password characters (`@`, `/`, `:`). | SQL Injection | SQLAlchemy 2 parameterized queries and `URL.create()` in `core/database.py`; Alembic offline mode hides passwords. | **Implemented** |
| **T-06** | **Repudiation** | Agent or user performs a sensitive config/policy change with no verifiable record. | Audit & Accountability | `audit_logs` table and `build_audit_log()` with `correlation_id` implemented; Mission 013 records atomic `audit_logs` events for workflow pauses, approval decisions, and cancellations; Mission 014 adds a strictly read-only GET /api/v1/audit-logs explorer with read-time redaction and correlation-ID tracing; DB-level append-only / tamper-evident controls remain pending. | **Partial** (schema & helper ready) |
| **T-07** | **Info Disclosure** | API keys, DB passwords, Bearer tokens, or private keys leak via logs, stack traces, `/system/status`, or DB dumps. | Sensitive Info Disclosure (LLM & OWASP) | `SecretStr` in `config.py`; `redaction.py` scrubs logs/errors/audit JSON; `500` hides internals; `/docs` disabled in `production`; `providers` stores `api_key_env_var` only. | **Implemented** |
| **T-08** | **Info Disclosure** | Local source code is silently sent to a third-party cloud LLM API. | Data Exfiltration / Privacy | Current code keeps `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` (`403 cloud_egress_denied`). Mission 016 wires `providers/outbound_guard.py` into `ModelGatewayService.generate()` and `AgentService.dry_run()` for cloud adapters (`openai`, `anthropic`, `gemini`), blocking high-confidence secrets with `400 outbound_secret_detected` and logging rule names only. Anthropic uses `x-api-key` and Gemini uses `x-goog-api-key` (never `?key=` URL params). `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` stays default until `T-11` budgets and `T-02` auth land. | **Implemented** (`Mission 009`) |
| **T-09** | **Info Disclosure** | Secrets accidentally committed to public GitHub (`One0/AgentForge`). | Credential Leakage | `.gitignore` blocks `.env`, keys, certs; local `.env` `chmod 600`; `gitleaks git . --no-banner --redact` via `make secret-check` + working-dir audit `make secret-check-dir`. | **Implemented** (local; CI job planned) |
| **T-10** | **Info Disclosure / SSRF** | User-supplied provider `base_url` probes internal services or cloud metadata (`169.254.169.254`), or `api_key_env_var` reads unintended env vars (e.g., `MYSQL_PASSWORD`). | SSRF / Insecure Config | `providers/security.py` enforces loopback-only local URLs, HTTPS + host allowlist (`api.openai.com`) for cloud, metadata/private/ambiguous-IP blocks, `follow_redirects=False`, and `ALLOWED_API_KEY_ENV_VARS`. DNS rebinding remains a residual risk if arbitrary external hosts are ever enabled. | **Implemented** (`Mission 009`; DNS rebinding residual risk) |
| **T-11** | **DoS** | Runaway agent loop, oversized prompt, hung upstream model, or deeply nested JSON exhausts memory/time/budget. | Unbounded Consumption (LLM) | `redaction.py` caps recursion (`max_depth=8`); `providers` enforces `timeout_seconds >= 1` and `max_retries <= 10`; `connect_timeout` defaults to `3s`. Agent token/step/timeout caps enforced in `Mission 010`. Mission 017 adds fail-closed per-request and daily UTC cloud token/cost budgets backed by `audit_logs` (`429 cloud_budget_exceeded` / `daily_token_limit_exceeded` / `request_budget_exceeded`, `503 budget_tracking_unavailable`), `GET /api/v1/models/budget-status`, approximate reference pricing telemetry, and transient-only fallback routing. Dedicated indexed ledger and live vendor billing alerts remain planned before high-volume VPS rollout. | **Partial** |
| **T-12** | **Elevation of Privilege** | AI-generated shell command or file path escapes workspace (`../../`, command injection) or XSS renders untrusted model Markdown in Web UI. | Command Injection / Path Traversal / Improper Output Handling (LLM) | Security headers (`nosniff`, `DENY`, `no-referrer`) already in `apps/api`. Rendered payloads in `/audit` use escaped React text nodes inside `<pre>` with zero `dangerouslySetInnerHTML` (covered by XSS regression tests); future Markdown/HTML views must keep the same guarantee, and `v0.3` tool execution must use real isolation (not just command allowlists). | **Partial** (headers implemented; tool sandbox & UI escaping planned) |
| **T-13** | **Supply Chain** | Compromised PyPI/npm package or mutable GitHub Action tag injects malicious code into builds/CI. | Vulnerable Components / Supply Chain | `uv.lock` with `--frozen` in CI; `persist-credentials: false`; read-only `permissions: contents: read`. Pending: SHA-pinning Actions (also clears Node 20 deprecation upgrades), Dependabot, CodeQL, Trivy, SBOM. | **Partial** |
| **T-14** | **Elevation / Ops** | Exposed VPS DB/API ports, weak SSH, unpatched OS, plaintext `.env` leakage, or unrecoverable MySQL data loss on self-hosted server. | Security Misconfiguration | Mission 021 delivers the VPS blueprint: [`compose.prod.yaml`](../../compose.prod.yaml) (internal `db_net`, non-root UID `10001`, `read_only`, `cap_drop: [ALL]`, only Caddy publishes `80`/`443`), [`Caddyfile`](../../deploy/vps/Caddyfile) (auto-TLS + HSTS), `age`-encrypted MySQL backup/restore scripts (`scripts/backup_mysql.sh`, `scripts/restore_mysql.sh`, public key only on VPS), and [`VPS_HARDENING_CHECKLIST.md`](../deployment/VPS_HARDENING_CHECKLIST.md). Mission 022 verified local `docker build` + `read_only` non-root (`uid=10001`) smoke checks for both images (`arm64/linux`, no `.env` baked in) and live `age v1.4.0` encrypted backup, SHA-256 verification, `--verify-only`, fail-closed key checks, and tamper rejection. Mission 025 pinned all 5 base images to multi-arch `@sha256:` index digests, passed `caddy validate`, `linux/amd64` buildx checks, hardened HTTP smoke (`cloud` + `production`: `401` APIs, `404` `/docs`, scoped CSP, all 6 web routes `200`), and a full scratch `age` restore drill matching `0004` across all 11 MySQL `8.4` tables. Live VPS OS hardening, DNS/TLS rollout, and off-site backups remain required before public exposure. | **Partial** (pre-rollout gate verified; live VPS pending) |

---

## 4. Residual Risks & Priority Backlog

1. **Resolved in `Mission 009` (monitor DNS rebinding):** SSRF checks, `api_key_env_var` allowlist, `follow_redirects=False`, and `403 cloud_egress_denied` implemented; add socket-level DNS pinning before ever allowing arbitrary non-allowlisted cloud hostnames.
2. **Medium (before `v0.1.0` release):** Upgrade/SHA-pin GitHub Actions (`actions/checkout`, `astral-sh/setup-uv`), add automated `gitleaks` CI check, and add `dependabot.yml` + `CodeQL`.
3. **Medium (before `apps/web` merge in `Mission 008`):** Ensure rendered model outputs, activity logs, and diffs are escaped by default and covered by XSS regression tests.
4. **High (before `v0.3.0` tool execution):** Design and test real OS/container isolation before allowing execution of any untrusted AI-generated code or commands.
5. **Known Non-Blocking Warning:** `StarletteDeprecationWarning` (`httpx` with `starlette.testclient`) tracked for maintenance review.

## 5. Reporting Security Issues

See [SECURITY.md](../../SECURITY.md) — please report vulnerabilities privately rather than in public GitHub issues.
