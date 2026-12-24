# ADR-0004: Native MySQL 8.4 LTS First, Docker Compose Alternative

- **Status:** Accepted
- **Date:** 2026-12-24

## Context
The maintainer has MySQL `8.4.13` installed via Homebrew on Apple Silicon and prefers avoiding Docker overhead locally, while external contributors may prefer containers.

## Decision
Use native MySQL 8.4 LTS as the primary local database, and maintain `compose.yaml` (bound strictly to `127.0.0.1`) as an opt-in alternative using the same major/minor line (`mysql:8.4`). Manage schema changes exclusively with Alembic.

## Consequences
- Lower memory/CPU overhead during local development on macOS.
- Parity between local MySQL 8.4 and contributor/CI containers.
