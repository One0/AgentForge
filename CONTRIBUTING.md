
# Contributing to AgentForge

Thank you for your interest in AgentForge! The repository is in early foundation (`v0.1.0-dev`), licensed under **Apache-2.0**.

## Development Setup (macOS / Linux)

1. Install `git`, `uv`, `node` 24, `pnpm`, and MySQL 8.4 LTS (native Homebrew recommended on macOS; `compose.yaml` available as a Docker alternative).
2. Copy `.env.example` to `.env` and replace placeholder passwords with local-only values (never commit `.env`).
3. Run `make check-env` to verify your toolchain.

## Workflow

* Work on short-lived branches (`feature/...`, `fix/...`, `docs/...`, `security/...`).
* Use **Conventional Commits** (e.g., `feat(models): add LM Studio adapter`).
* Sign commits when possible (`gpg.format=ssh`).
* Run relevant tests, lint, type checks, and `make secret-check` before opening a Pull Request.
* Never claim checks passed unless you actually executed them.
