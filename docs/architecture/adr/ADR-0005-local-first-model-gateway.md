# ADR-0005: Local-First Model Gateway & Explicit Cloud Egress

- **Status:** Superseded by [ADR-0007](ADR-0007-cloud-first-strategy-and-vps-hosting.md) (2026-12-25)
- **Historical Note:** Describes the initial `v0.1.0` runtime default, which stays active in code until the `ADR-0007` phased migration finishes.
- **Date:** 2026-12-24

## Context
Developers must be able to experience AgentForge in 30 seconds at $0 cost without risking accidental transmission of private source code to third-party cloud APIs.

## Decision
Implement a Provider Adapter Pattern starting with:
1. `DemoAdapter` (zero keys, deterministic responses tagged clearly as Demo Mode).
2. `LMStudioAdapter` (local OpenAI-compatible endpoint targeting Bionic Flint 24B on `127.0.0.1:1234/v1`).
3. One opt-in cloud adapter (disabled unless `AGENTFORGE_ALLOW_CLOUD_EGRESS=true` and user-configured).

## Consequences
- Zero mandatory API spend and strong privacy posture by default.
- Deterministic CI tests using mock/demo fixtures without paid keys.
