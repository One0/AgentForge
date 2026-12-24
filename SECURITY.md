
# Security Policy

## Supported Versions

AgentForge is currently pre-`v0.1.0` (active development on `main`). Security fixes target the latest commit on `main`.

## Reporting a Vulnerability

Please **do not** open a public issue for security vulnerabilities.

Instead, once the public GitHub repository is published, use **GitHub Private Vulnerability Reporting** under the repository's **Security -> Advisories** tab. Include:

* Affected module, file, or endpoint
* Steps to reproduce or proof of concept
* Potential security impact (e.g., secret exposure, command injection, SSRF, prompt injection bypass, cloud egress bypass)
* Suggested remediation (optional)

## Security Design Commitments

* Local-first operation with Demo Mode and local LM Studio defaults
* Cloud egress disabled by default (`AGENTFORGE_ALLOW_CLOUD_EGRESS=false`)
* Human Approval Gates required for destructive or external repository actions
* No unrestricted OS shell access exposed to AI agents
