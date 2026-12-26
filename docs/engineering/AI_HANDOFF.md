# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-26)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, `main` @ `6e9bafa`, `apache-2.0`, updated description & 20 topics).
- Latest signed release: **`v0.2.0`** (`4c8d4fbd0577a08d0cf398842b37071352b44847`, ED25519 SSH-signed tag, GitHub Release live at `https://github.com/One0/AgentForge/releases/tag/v0.2.0`). Never move this tag.
- Recent merged PRs (full history in `VERIFICATION.md`):
  - `#22` (`b8d47cc`): VPS Production Blueprint (`T-14`: `compose.prod.yaml`, Dockerfiles, Caddy, `.env.prod.example`, `age` backup/restore scripts, `auth/cli.py` tests `92%`).
  - `#23` (`5808284`): Local hardened `docker build` (`arm64/linux`) & `age v1.4.0` encrypted backup verification.
  - `#24` (`4c8d4fb`): Release prep `v0.2.0` (`main` CI run `51942561296` PASS).
  - `#25` (`f0e33f0`): Showcase refresh (`scripts/seed_showcase_agents.py`, `scripts/capture_screenshots.py`, SVG banners, 8 Retina PNGs, `README.md` Preview, `main` CI run `51947156310` PASS).
  - `#26` (`6e9bafa`): VPS Pre-Rollout Verification Gate — pinned 7 base-image refs to multi-arch `@sha256:` digests, passed `caddy validate`, `linux/amd64` buildx checks, hardened HTTP smoke (`production` + `cloud`), scratch `age` restore drill matching `0004` across all 11 tables, `make release-check` PASS (`112` API tests `93.07%` / `43` Vitest tests), `gitleaks` `64 commits` clean, PR CI run `51948587471` & `main` CI run `51949045585` (`MySQL 8.4` `43s`, `Backend` `17s`, `Frontend` `32s`) PASS.
- Known non-blocking notes: `caddy fmt` line 2 notice on `deploy/vps/Caddyfile`; `StarletteDeprecationWarning` (`httpx` in `starlette.testclient`, kept intentionally without `httpx2`); `auth/cli.py` lines `61, 65` uncovered; `eslint@9.39.5` pinned for `eslint-config-next@16.5.3` peer compatibility; local `agentforge-mysql` holds the 5 seeded demo agents from Mission 024.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub slug: `One0/AgentForge`).
- Runtime: Python `3.14` via `uv` (`ADR-0003`, `3.13` fallback); Node.js `24` + `pnpm`.
- Database: MySQL `8.4 LTS`, Alembic-managed (`ADR-0004`).
- Cloud-First AI & Hosting (`ADR-0007`, supersedes `ADR-0005`): Primary cloud trio **OpenAI**, **Anthropic**, **Google Gemini**; self-managed **VPS / Dedicated Server** target hosting with **Caddy** TLS reverse proxy and **`age`**-encrypted MySQL backups; preserve `DemoAdapter` and `LMStudioAdapter`.
- Model Gateway contract & SSRF/egress policy: `ADR-0006` (amended 2026-12-25).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, tags, release notes, and detailed PR bodies (via `--body-file`) in **English**.
- Do not include standalone `#` comments inside interactive `zsh` snippets, and avoid nested triple backticks inside markdown bash blocks.
- Active milestone: **Mission 026 — Agent Teams** (`feature/agent-teams`, PR #27 planned). Owner noted `Agent Teams` were intended for the `v0.2.0` scope; implement cleanly without mutating the published `v0.2.0` tag.
