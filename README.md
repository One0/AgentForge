# AgentForge

**Build. Orchestrate. Ship.**

> **Project Status:** Pre-`v0.1.0` — Mission 003 (Repository Foundation). Backend (`apps/api`) and Frontend (`apps/web`) implementation start next.

AgentForge is a local-first, open-source engineering platform for orchestrating AI agent teams, managing local and cloud models (starting with LM Studio and explicit opt-in cloud egress), enforcing security controls, and streamlining GitHub-based software delivery — with **$0 mandatory infrastructure cost**.

## Core Principles

- **Local-first by default:** Demo Mode requires no API keys, and local code is not sent to cloud models without explicit configuration and consent.
- **Security by Design:** Least privilege, Human Approval Gates, secret redaction, audit trails, and OWASP Top 10 / LLM Top 10 awareness.
- **Modular Monolith:** Clean domain boundaries in FastAPI + MySQL 8.4 LTS + Next.js App Router — no premature microservices or Redis/Kubernetes.
- **Verified Progress:** Quality gates report real verification states (`PASS`, `FAIL`, `BLOCKED`, `SKIPPED`, `NOT RUN`).

## Planned `v0.1.0 — Genesis` Scope

- Command Center (accepted **DESIGN V2**) with Demo Mode and 5-node workflow preview
- Model Gateway (`DemoAdapter`, `LMStudioAdapter`, and one opt-in cloud adapter)
- Agent Studio (templates, editable prompts, hard execution limits, locked high-risk tools)
- Native macOS MySQL 8.4 LTS persistence via SQLAlchemy 2 + Alembic (`compose.yaml` provided as alternative)

## Quick Environment Check

```bash
make help
make check-env
make db-status

```

## Documentation

* [AI Collaboration Guide (`AGENTS.md`)](AGENTS.md)
* [Project State](https://www.google.com/search?q=docs/engineering/PROJECT_STATE.md)
* [AI Handoff](https://www.google.com/search?q=docs/engineering/AI_HANDOFF.md)
* [Verification Log](https://www.google.com/search?q=docs/engineering/VERIFICATION.md)
* [Mission Progress](https://www.google.com/search?q=docs/missions/PROGRESS.md)
* [Design V2 Summary](https://www.google.com/search?q=docs/design/DESIGN_V2_SUMMARY.md)
* [Architecture Decision Records](https://www.google.com/search?q=docs/architecture/adr/)

## Author & License

**Author & Copyright Holder:** Internet Terminal Advanced Technologies Sp. z o.o.

Licensed under the [Apache License, Version 2.0](https://www.google.com/search?q=LICENSE). See [NOTICE](https://www.google.com/search?q=NOTICE).
