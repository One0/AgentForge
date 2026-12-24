
# Changelog

All notable changes to AgentForge will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- Updated author and copyright holder metadata to `Internet Terminal Advanced Technologies Sp. z o.o.` in `NOTICE`, `LICENSE` appendix, `README.md`, `ADR-0002`, and project continuity docs.

### Added

- Architecture Blueprint (`docs/architecture/ARCHITECTURE.md` with C4 Context/Container, component, and Model Gateway sequence diagrams), target ERD (`docs/architecture/ERD.md`), `ADR-0006` (`ProviderAdapter` contract and egress/SSRF policy), and STRIDE Threat Model (`docs/security/THREAT_MODEL.md`).
- Split `Makefile` `secret-check` (`gitleaks git . --no-banner --redact`) from working-directory `secret-check-dir` (`gitleaks dir . --no-banner --redact`).

* Repository foundation files (`.gitignore`, `.gitattributes`, `.editorconfig`, `.python-version`, `.env.example`, `Makefile`, `compose.yaml`).
* Apache-2.0 license (`LICENSE`, `NOTICE`) and open-source governance (`README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.github/PULL_REQUEST_TEMPLATE.md`).
* AI collaboration contract (`AGENTS.md`) and continuity docs (`PROJECT_STATE.md`, `AI_HANDOFF.md`, `VERIFICATION.md`, `PROGRESS.md`).
* Architecture Decision Records `ADR-0001` through `ADR-0005`.
* Accepted **DESIGN V2** specification summary (`docs/design/DESIGN_V2_SUMMARY.md`).
