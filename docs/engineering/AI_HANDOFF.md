# AI Handoff Context — AgentForge

Use this file to resume work seamlessly in any AI assistant (ChatGPT, Claude, Gemini, Codex, Copilot, or local models).

## Verified Facts (as of 2026-12-24)
- Public GitHub repository live: `https://github.com/One0/AgentForge` (`PUBLIC`, default branch `main`, `apache-2.0`, root commit `79d4516`, 26 tracked files, `temp.md` excluded, `gitleaks` clean).
- Host: macOS `27.4` (`arm64`, Apple Silicon), Homebrew `7.0.21`.
- Tools: Git `2.54.0` (ED25519 SSH signing verified), `gh 2.108.0` (SSH auth as `One0`), Node `v24.22.1`, pnpm `12.25.1`, `uv 0.13.14`, MySQL `8.4.13` (service currently stopped), Docker `29.8.2`, `gitleaks` installed locally.
- Python builds available: `3.15.2`, `3.14.10` / `3.14.7` (selected: `3.14`), `3.13.18` (fallback), `3.12.16` / `3.12.14`, system `3.9.6` (do not use).
- Local repo `user.name` set to `Internet Terminal Advanced Technologies Sp. z o.o.` with GitHub `noreply` email.

## Decisions Locked
- Architecture: Modular Monolith (`ADR-0001`).
- License: Apache-2.0 (`ADR-0002`).
- Author / Copyright Holder: Internet Terminal Advanced Technologies Sp. z o.o. (GitHub repository slug remains `One0/AgentForge`).
- Local-first defaults: Demo Mode + LM Studio (`127.0.0.1:1234/v1`, Bionic Flint 24B); `AGENTFORGE_ALLOW_CLOUD_EGRESS=false` (`ADR-0005`).
- Visual design: `DESIGN V2` accepted.

## Working Style & Next Action
- Communicate with owner in **Polish**; write all code, docs, UI, commits, and PRs in **English**.
- Follow `AGENTS.md` strictly (honest statuses only, zero unverified claims, human approval gates).
- Next concrete milestone after merging `chore/update-author-metadata`: **Mission 004** — scaffold `apps/api` with `uv`, Python `3.14`, FastAPI, Pydantic v2, `/health`, secret redaction, `Ruff`, `mypy --strict`, `pytest`, and initial GitHub Actions CI.
