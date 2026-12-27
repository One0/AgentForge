#!/usr/bin/env python3
"""Idempotently seed a sequential showcase team into Agent Teams (stdlib only)."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_API_URL = "http://127.0.0.1:8000"

SHOWCASE_TEAM: Dict[str, Any] = {
    "slug": "pr-review-pipeline",
    "name": "PR Review Pipeline",
    "description": "Sequential demo squad combining architecture review, security audit, and QA strategy.",
    "orchestration_mode": "sequential",
    "max_turns": 6,
    "max_tokens_per_turn": 512,
    "timeout_seconds": 30,
    "members": [
        {"agent_slug": "adr-architect", "team_role": "lead", "step_order": 1, "is_required": True},
        {"agent_slug": "pr-security-auditor", "team_role": "reviewer", "step_order": 2, "is_required": True},
        {"agent_slug": "qa-test-strategist", "team_role": "verifier", "step_order": 3, "is_required": True},
    ],
}

SAMPLE_TASK = (
    "Review the proposed session cookie hardening changes and return a sequential "
    "release readiness verdict."
)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Idempotently seed a sequential showcase team into Agent Teams.",
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help="AgentForge API base URL (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--skip-run",
        action="store_true",
        help="Create the showcase team without running an initial DemoAdapter pass.",
    )
    return parser.parse_args(argv)


def http_json(
    method: str,
    url: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: float = 20.0,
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
        raise SystemExit(f"ERROR: API readiness did not report ready=true: {health}")

    _, agent_listing = http_json("GET", f"{api_url}/api/v1/agents")
    available_agents = {item["slug"] for item in agent_listing.get("agents", [])}
    required_agents = [member["agent_slug"] for member in SHOWCASE_TEAM["members"]]
    missing = [slug for slug in required_agents if slug not in available_agents]
    if missing:
        raise SystemExit(
            f"ERROR: Missing required Agent Studio slugs {missing}. "
            "Run 'python3 scripts/seed_showcase_agents.py' first."
        )

    _, team_listing = http_json("GET", f"{api_url}/api/v1/teams")
    existing_teams = {item["slug"] for item in team_listing.get("teams", [])}
    slug = SHOWCASE_TEAM["slug"]

    if slug in existing_teams:
        print(f"EXISTS: {slug}")
        created = 0
    else:
        status, resp = http_json("POST", f"{api_url}/api/v1/teams", SHOWCASE_TEAM)
        print(
            f"CREATED: {resp['slug']} (HTTP {status}, mode={resp['orchestration_mode']}, "
            f"members={len(resp['members'])})"
        )
        created = 1

    ran = 0
    if not args.skip_run:
        _, runs_resp = http_json("GET", f"{api_url}/api/v1/teams/{slug}/runs?limit=1")
        if runs_resp.get("runs"):
            print(f"RUN_EXISTS: {slug} (skipping initial run)")
        else:
            _, run_result = http_json(
                "POST",
                f"{api_url}/api/v1/teams/{slug}/run",
                {"task_prompt": SAMPLE_TASK, "temperature": 0.2},
            )
            print(
                f"TEAM_RUN: {slug} (mode={run_result.get('orchestration_mode')}, "
                f"demo={run_result.get('is_demo')}, turns={run_result.get('turns_executed')}, "
                f"tokens={run_result.get('total_tokens')}, persisted={run_result.get('run_persisted')})"
            )
            ran = 1

    print(f"PASS: Agent Teams seed complete (created={created}, runs={ran})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
