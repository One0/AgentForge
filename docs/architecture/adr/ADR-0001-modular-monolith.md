# ADR-0001: Modular Monolith Architecture

- **Status:** Accepted
- **Date:** 2026-12-24

## Context
AgentForge covers multiple domains (providers, agents, workflows, approvals, GitHub, security, evaluations, gamification) while targeting $0 infrastructure cost and maintainable solo/contributor development.

## Decision
Use a **Modular Monolith** inside a single monorepo (`apps/api` and `apps/web`, with `apps/cli` added later). Domains communicate via explicit service boundaries and typed contracts.

## Alternatives Considered
- Microservices with message brokers: rejected due to premature operational overhead.

## Consequences
- Faster local setup, simpler debugging, clear refactoring path if any module ever warrants extraction.
- Requires disciplined imports between domain packages.
