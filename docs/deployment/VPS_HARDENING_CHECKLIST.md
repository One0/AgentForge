# VPS Production Blueprint & Hardening Checklist (`T-14`)

> **Status:** Blueprint delivered in `Mission 021` and pre-rollout gates verified locally in `Mission 025` (multi-arch `@sha256:` pins, `caddy validate`, `linux/amd64` buildx checks, hardened HTTP smoke under `production` + `cloud`, and scratch `age` restore drill across 11 tables). No live VPS is deployed yet; complete host OS, DNS/TLS, and off-site backup steps below before public exposure.

## Architecture Summary

- **Entrypoint:** [`deploy/vps/Caddyfile`](../../deploy/vps/Caddyfile) terminates TLS (`80/tcp`, `443/tcp`, `443/udp`) with automatic Let's Encrypt certificates and sets HSTS and default security headers.
- **Network Isolation ([`compose.prod.yaml`](../../compose.prod.yaml)):**
  - `db_net` (`internal: true`): `mysql` + `migrate` + `api` only. No host ports exposed.
  - `edge_net` (`internal: true`, `172.30.0.0/24`): `caddy` (`172.30.0.10`) + `api` + `web`. Uvicorn trusts proxy headers strictly from `172.30.0.10` (`--forwarded-allow-ips 172.30.0.10`).
  - `egress_net`: `caddy` (ACME/TLS) and `api` (cloud LLM APIs when `AGENTFORGE_ALLOW_CLOUD_EGRESS=true`).
- **Least Privilege:** API and web images run as non-root UID `10001`, `cap_drop: [ALL]`, `read_only: true`, `tmpfs: [/tmp]`, `no-new-privileges:true`, memory/PID limits, and JSON log rotation.
- **Database Migrations:** One-shot `migrate` service runs `alembic upgrade head` after `mysql` is healthy and before `api` starts.
- **API Docs Disabled:** `AGENTFORGE_ENV=production` disables `/docs`, `/redoc`, and `/openapi.json` in FastAPI, and Caddy routes only `/api/*`, `/health`, and `/health/ready` to `api:8000`.

## 1. Host OS & Network Hardening

- [ ] Provision a supported LTS Linux VPS (e.g., Ubuntu 24.04 LTS or Debian 12/13) with a non-root `sudo` user.
- [ ] Configure SSH key-only authentication (`PasswordAuthentication no`, `PermitRootLogin no`, `KbdInteractiveAuthentication no`), verify a second session before closing the first, and reload `sshd`.
- [ ] Enable host firewall (`ufw`): allow `22/tcp` (or custom SSH port restricted by IP if possible), `80/tcp`, `443/tcp`, `443/udp`; deny all other inbound ports (confirm `3306`, `8000`, `3000` are closed externally).
- [ ] Enable `fail2ban` for SSH and automatic security updates (`unattended-upgrades`).
- [ ] Install Docker Engine with the Compose v2 plugin and `age` (`apt install age` or verified release binary).
- [ ] Point DNS `A`/`AAAA` records for `AGENTFORGE_DOMAIN` to the VPS IP before starting Caddy.

## 2. Offline `age` Keypair Generation (Before Enabling Backups)

Generate the backup encryption keypair **on your trusted local machine (off-server)**, never on the VPS:

    age-keygen -o agentforge-backup.key
    chmod 600 agentforge-backup.key

- [ ] Store `agentforge-backup.key` (private key) in a password manager and/or encrypted offline backup **outside the VPS**.
- [ ] Copy only the printed public key (`age1...`) into `AGE_RECIPIENT` in `deploy/vps/.env.prod`.

## 3. Supply-Chain Image Pinning & Secret Setup

- [ ] Copy [`deploy/vps/.env.prod.example`](../../deploy/vps/.env.prod.example) to `deploy/vps/.env.prod` (`chmod 600`).
- [ ] Replace `AGENTFORGE_DOMAIN`, `ACME_EMAIL`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, and `AGE_RECIPIENT` with real unique values (`>= 24` random chars for DB passwords).
- [ ] Keep `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` until spend limits (`AGENTFORGE_CLOUD_DAILY_TOKEN_LIMIT`, `AGENTFORGE_CLOUD_DAILY_BUDGET_USD`) and provider keys are verified.
- [x] Container base images (`python:3.14-slim`, `ghcr.io/astral-sh/uv:0.13`, `node:24-slim`, `mysql:8.4`, `caddy:2`) are pinned to multi-arch `@sha256:` index digests in `apps/api/Dockerfile`, `apps/web/Dockerfile`, and `compose.prod.yaml` (Mission 025; refresh digests intentionally during routine maintenance).

## 4. Validate, Deploy & Bootstrap Admin

1. Run local blueprint validation before deploying: `make compose-prod-validate`
2. On the VPS, build and start the stack: `docker compose --env-file deploy/vps/.env.prod -f compose.prod.yaml up -d --build`
3. Confirm migrations and health checks: `docker compose --env-file deploy/vps/.env.prod -f compose.prod.yaml ps` and `curl -sf https://YOUR_DOMAIN/health/ready`
4. Bootstrap the first `admin` account interactively (no password in argv or shell history): `docker compose --env-file deploy/vps/.env.prod -f compose.prod.yaml exec api python -m agentforge_api.modules.auth.cli bootstrap-admin --username owner` (for local development, `make auth-bootstrap` wraps the same CLI).
5. Sign in via `https://YOUR_DOMAIN/login` and verify `HttpOnly` + `Secure` session cookie flags in browser DevTools.

## 5. Automated Encrypted Backups (`age`) & Restore Drills

- Test configuration without dumping: `./scripts/backup_mysql.sh --env-file deploy/vps/.env.prod --dry-run`
- Create an encrypted backup ([`scripts/backup_mysql.sh`](../../scripts/backup_mysql.sh)): `./scripts/backup_mysql.sh --env-file deploy/vps/.env.prod`
- Schedule daily execution via `systemd` timer or `cron` (e.g., `03:15 UTC`), and copy `*.sql.gz.age` + `*.sha256` off-site (encrypted object storage or separate server) — local VPS disk alone does not protect against host loss.
- **Mandatory monthly restore drill** ([`scripts/restore_mysql.sh`](../../scripts/restore_mysql.sh)) on an isolated machine holding the offline private key:
  1. Integrity check (no DB writes): `./scripts/restore_mysql.sh --file /path/to/agentforge-mysql-YYYYMMDDTHHMMSSZ.sql.gz.age --identity /path/to/agentforge-backup.key --verify-only`
  2. Scratch restore into a disposable database container and verify table row counts (`users`, `agents`, `workflows`, `approvals`, `audit_logs`).
  3. Only for real disaster recovery overwrite the target database with explicit `--confirm-overwrite`.

## 6. Post-Deployment Security Checks & Incident Rollback

- [ ] Confirm `curl -i https://YOUR_DOMAIN/api/v1/system/status` returns `401` when unauthenticated.
- [ ] Confirm `curl -i https://YOUR_DOMAIN/docs` does not serve Swagger UI.
- [ ] Confirm external port scan shows only `22` (SSH), `80`, and `443` reachable.
- [ ] **Session revocation / incident response:** revoke sessions via `/login` (`Revoke all sessions`) or SQL `UPDATE auth_sessions SET revoked_at = UTC_TIMESTAMP() WHERE revoked_at IS NULL;`, rotate affected API/DB keys, and review `/audit`.
- [ ] **Rollback:** redeploy previous signed release tag (`git checkout vX.Y.Z`) and rebuild; run `alembic downgrade` only if rolling back a schema migration and after confirming a fresh verified `age` backup exists.

Related threat tracking: [`docs/security/THREAT_MODEL.md`](../security/THREAT_MODEL.md) (`T-02`, `T-11`, `T-14`).
