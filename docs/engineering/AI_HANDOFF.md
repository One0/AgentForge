# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-26)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `f0e33f0`, `apache-2.0`, updated description & 20 topics).
- Latest signed release: **`v0.2.0`** (`4c8d4fbd0577a08d0cf398842b37071352b44847`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.2.0`).
- Previous signed release: `v0.1.0 — Genesis` (`c28ffe8`, ED25519 SSH-signed tag).
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#21` (`35649fb`): Workflow Studio (`/workflows` DAG CRUD, run start/cancel, approvals history).
  - `#22` (`b8d47cc`): VPS Production Blueprint (`T-14`: `compose.prod.yaml`, Dockerfiles, Caddy, `.env.prod.example`, `age` backup/restore scripts, `auth/cli.py` tests `92%`).
  - `#23` (`5808284`): Local hardened `docker build` (`arm64/linux`, `uid=10001`, `read_only`) & `age v1.4.0` encrypted backup/verify/tamper verification.
  - `#24` (`4c8d4fb`): Release prep `v0.2.0` (4 manifests + `uv.lock` bumped to `0.2.0`, `CHANGELOG.md`, `README.md`, 6-route browser walkthrough, `main` CI run `51942561296` PASS).
  - `#25` (`f0e33f0`): Showcase refresh — `scripts/seed_showcase_agents.py` (5 least-privilege `demo` agents seeded locally), `scripts/capture_screenshots.py`, updated SVG hero banners (`v0.2.0 · CLOUD-FIRST`, valid XML), 8 Retina `2880x1800` PNGs (`10` assets total), updated `README.md` Preview, `make release-check` PASS (`112` API tests `93.07%` / `43` Vitest tests), `gitleaks` `62 commits` clean, PR CI run `51946009068` & `main` CI run `51947156310` (`Backend` `16s`, `Frontend` `46s`, `MySQL 8.4` `36s`) PASS.
- Known non-blocking notes: `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`, kept intentionally without `httpx2`); `auth/cli.py` lines `61, 65` uncovered; `eslint@9.39.5` pinned for `eslint-config-next@16.5.3` peer compatibility; local `agentforge-mysql` holds the 5 seeded demo agents from Mission 024.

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
- Do not include standalone `#` comments inside interactive `zsh` snippets, and avoid nested triple backticks inside markdown bash blocks.
- Active milestone: **Mission 025 — VPS Pre-Rollout Verification Gate** (`chore/vps-pre-rollout-gate`, PR #26 planned).
