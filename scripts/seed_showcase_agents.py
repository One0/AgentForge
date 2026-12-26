#!/usr/bin/env python3
"""Idempotently seed least-privilege showcase agents into Agent Studio (stdlib only)."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_API_URL = "http://127.0.0.1:8000"

SHOWCASE_AGENTS: Tuple[Dict[str, Any], ...] = (
    {
        "slug": "pr-security-auditor",
        "name": "PR Security Auditor",
        "role": "Security Reviewer",
        "provider_slug": "demo",
        "system_prompt": (
            "Review pull request diffs for OWASP risks, auth/RBAC regressions, "
            "unsafe SQL construction, missing input validation, and leaked credential "
            "patterns. Cite file paths and severity levels. Never suggest disabling "
            "security controls or bypassing approval gates."
        ),
        "max_tokens": 1024,
        "max_steps": 6,
        "timeout_seconds": 45,
        "permissions": ["repo:read", "audit:read", "models:generate"],
        "sample_task": (
            "Audit PR diff touching session cookie flags and CSRF Origin checks "
            "under cloud production profile."
        ),
    },
    {
        "slug": "adr-architect",
        "name": "ADR & Architecture Assistant",
        "role": "Systems Architect",
        "provider_slug": "demo",
        "system_prompt": (
            "Draft Architecture Decision Records (ADRs), C4 container notes, and "
            "module boundary trade-offs for a FastAPI + Next.js + MySQL 8.4 modular "
            "monolith. Keep recommendations verifiable, minimal, and reversible."
        ),
        "max_tokens": 1536,
        "max_steps": 8,
        "timeout_seconds": 60,
        "permissions": ["repo:read", "docs:write_draft", "models:generate"],
        "sample_task": (
            "Outline trade-offs between per-tenant daily spend ledgers and "
            "audit_logs aggregation for the v0.3 roadmap."
        ),
    },
    {
        "slug": "release-readiness-gate",
        "name": "Release Readiness Gate",
        "role": "Release Manager",
        "provider_slug": "demo",
        "system_prompt": (
            "Verify release checklists, manifest version alignment, CHANGELOG entries, "
            "test coverage evidence, and open pre-rollout blockers. Flag missing proof "
            "explicitly instead of assuming checks passed."
        ),
        "max_tokens": 1024,
        "max_steps": 6,
        "timeout_seconds": 45,
        "permissions": ["repo:read", "audit:read", "docs:write_draft", "models:generate"],
        "sample_task": (
            "Draft a concise v0.2.0 release readiness summary noting passed CI suites "
            "and remaining VPS pre-rollout gates."
        ),
    },
    {
        "slug": "incident-triage-analyst",
        "name": "Incident Triage Analyst",
        "role": "Incident Responder",
        "provider_slug": "demo",
        "system_prompt": (
            "Analyze redacted audit events, correlation IDs, HTTP error envelopes, and "
            "latency spikes to propose prioritized root-cause hypotheses and safe "
            "read-only diagnostic steps."
        ),
        "max_tokens": 768,
        "max_steps": 4,
        "timeout_seconds": 30,
        "permissions": ["audit:read", "models:generate"],
        "sample_task": (
            "Triage elevated 429 rate-limit responses observed on the login endpoint "
            "behind the Caddy reverse proxy."
        ),
    },
    {
        "slug": "qa-test-strategist",
        "name": "QA Test Strategist",
        "role": "QA Engineer",
        "provider_slug": "demo",
        "system_prompt": (
            "Design concise unit, integration, and regression test matrices across "
            "pytest, MySQL 8.4 integration suites, and Vitest. Emphasize negative "
            "policy tests, edge cases, and deterministic assertions."
        ),
        "max_tokens": 1280,
        "max_steps": 6,
        "timeout_seconds": 45,
        "permissions": ["repo:read", "docs:write_draft", "models:generate"],
        "sample_task": (
            "Propose edge-case tests for concurrent approval gate decisions using "
            "SELECT ... FOR UPDATE in MySQL 8.4."
        ),
    },
)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Idempotently seed least-privilege showcase agents into Agent Studio.",
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help="AgentForge API base URL (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--skip-dry-runs",
        action="store_true",
        help="Create missing agents without running initial DemoAdapter dry-run previews.",
    )
    return parser.parse_args(argv)


def http_json(
    method: str,
    url: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, Any]]:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        if exc.code in (401, 403):
            raise SystemExit(
                f"ERROR: {method} {url} returned HTTP {exc.code}. "
                "Ensure local auth bypass is enabled (AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=false) "
                f"or sign in first. Body: {body[:300]}"
            ) from exc
        raise SystemExit(f"ERROR: {method} {url} failed with HTTP {exc.code}: {body[:400]}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(
            f"ERROR: Could not reach {url} ({exc.reason}). Start the API with 'make api-dev'."
        ) from exc


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    api_url = args.api_url.rstrip("/")

    _, health = http_json("GET", f"{api_url}/health/ready")
    if not health.get("ready"):
        raise SystemExit(f"ERROR: API readiness check did not report ready=true: {health}")

    _, listing = http_json("GET", f"{api_url}/api/v1/agents")
    existing_slugs = {item["slug"] for item in listing.get("agents", [])}

    created_count = 0
    skipped_count = 0
    dry_run_count = 0

    for spec in SHOWCASE_AGENTS:
        slug = spec["slug"]
        sample_task = spec["sample_task"]
        create_payload = {k: v for k, v in spec.items() if k != "sample_task"}

        if slug in existing_slugs:
            print(f"EXISTS: {slug}")
            skipped_count += 1
        else:
            status, created = http_json("POST", f"{api_url}/api/v1/agents", create_payload)
            print(
                f"CREATED: {created['slug']} (HTTP {status}, provider={created['provider_slug']}, "
                f"permissions={','.join(created['permissions'])})"
            )
            created_count += 1

        if not args.skip_dry_runs:
            _, runs_resp = http_json("GET", f"{api_url}/api/v1/agents/{slug}/runs?limit=1")
            if runs_resp.get("runs"):
                print(f"RUN_EXISTS: {slug} (skipping dry-run)")
            else:
                _, run_result = http_json(
                    "POST",
                    f"{api_url}/api/v1/agents/{slug}/dry-run",
                    {"task_prompt": sample_task, "temperature": 0.2},
                )
                print(
                    f"DRY_RUN: {slug} (demo={run_result.get('is_demo')}, "
                    f"tokens={run_result.get('total_tokens')}, "
                    f"persisted={run_result.get('run_persisted')})"
                )
                dry_run_count += 1

    print(
        f"PASS: Agent Studio seed complete (created={created_count}, "
        f"existing={skipped_count}, dry_runs={dry_run_count})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
