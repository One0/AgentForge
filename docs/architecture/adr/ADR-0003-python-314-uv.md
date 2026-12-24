# ADR-0003: Python 3.14 Runtime Managed with `uv`

- **Status:** Accepted
- **Date:** 2026-12-24

## Context
macOS ships with system Python 3.9.6, which is outdated for modern FastAPI/Pydantic ecosystems. Multiple newer CPython builds (`3.12`–`3.15`) are available locally alongside `uv 0.13.14`.

## Decision
Pin **Python 3.14** in `.python-version` and manage `.venv` and lockfiles exclusively through `uv`. Keep `3.13` as a documented fallback if any native dependency lacks `3.14` arm64 wheels during backend setup.

## Consequences
- Reproducible environment isolated from macOS system Python.
- Fast installs and locked dependencies via `uv.lock` once `apps/api` is initialized.
