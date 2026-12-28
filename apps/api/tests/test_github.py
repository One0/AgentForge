"""Unit, security policy, RBAC, and transport tests for read-only GitHub Center."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.auth.policy import resolve_required_role
from agentforge_api.modules.github.policy import (
    sanitize_github_html_url,
    validate_github_api_base_url,
    validate_github_repo,
)
from agentforge_api.modules.github.router import get_github_service
from agentforge_api.modules.github.service import GitHubCenterService


def _make_client(
    *,
    allow_egress: bool = False,
    allow_github_egress: bool = False,
    demo_mode: bool = True,
    repo: str = "One0/AgentForge",
    api_base_url: str = "https://api.github.com",
    token: str = "",
    transport: httpx.AsyncBaseTransport | None = None,
) -> TestClient:
    settings = Settings(
        agentforge_env="test",
        agentforge_demo_mode=demo_mode,
        agentforge_allow_cloud_egress=allow_egress,
        agentforge_allow_github_egress=allow_github_egress,
        agentforge_github_repo=repo,
        agentforge_github_api_base_url=api_base_url,
        agentforge_github_token=SecretStr(token),
    )
    app = create_app(settings)
    if transport is not None:
        service = GitHubCenterService(settings, transport=transport)
        app.dependency_overrides[get_github_service] = lambda: service
    return TestClient(app)


def test_github_policy_validations_and_url_sanitizer() -> None:
    assert validate_github_repo("One0/AgentForge") == "One0/AgentForge"
    for bad_repo in ("noslash", "a/b/c", "../evil", "One0/..", "One0/bad$name"):
        with pytest.raises(AppError):
            validate_github_repo(bad_repo)

    assert validate_github_api_base_url("https://api.github.com/") == "https://api.github.com"
    for bad_url in (
        "http://api.github.com",
        "https://evil.example",
        "https://api.github.com/custom/path",
        "http://169.254.169.254/latest",
    ):
        with pytest.raises(AppError):
            validate_github_api_base_url(bad_url)

    assert sanitize_github_html_url("https://github.com/One0/AgentForge") == (
        "https://github.com/One0/AgentForge"
    )
    for bad_link in (
        None,
        "",
        "javascript:alert(1)",
        "http://github.com/One0/AgentForge",
        "https://evil.example/One0/AgentForge",
        "https://user:pass@github.com/One0/AgentForge",
    ):
        assert sanitize_github_html_url(bad_link) is None


def test_github_rbac_policy_is_read_only() -> None:
    assert resolve_required_role("GET", "/api/v1/github/overview") == "viewer"
    assert resolve_required_role("POST", "/api/v1/github/overview") == "admin"
    assert resolve_required_role("DELETE", "/api/v1/github/overview") == "admin"


def test_github_overview_demo_mode_default_and_policy_posture() -> None:
    client = _make_client(allow_egress=False, demo_mode=True)
    resp = client.get("/api/v1/github/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "demo"
    assert data["source"] == "demo_snapshot"
    assert data["is_demo"] is True
    assert data["repository"]["full_name"] == "One0/AgentForge"
    assert data["policy"]["read_only"] is True
    assert "git:push" in data["policy"]["blocked_scopes"]
    assert "git:merge" in data["policy"]["blocked_scopes"]
    assert len(data["pull_requests"]) >= 1
    assert len(data["releases"]) >= 1
    assert len(data["workflow_runs"]) >= 1


def test_github_overview_live_denied_without_egress() -> None:
    client = _make_client(allow_egress=True, allow_github_egress=False, demo_mode=False)
    resp = client.get("/api/v1/github/overview?mode=live")
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "github_egress_denied"


def test_github_overview_live_parses_upstream_and_sends_token() -> None:
    captured_auth: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        auth = request.headers.get("Authorization")
        if auth is not None:
            captured_auth.append(auth)
        path = request.url.path
        if path == "/repos/One0/AgentForge":
            return httpx.Response(
                200,
                json={
                    "full_name": "One0/AgentForge",
                    "default_branch": "main",
                    "visibility": "public",
                    "description": "Live mocked repo",
                    "license": {"spdx_id": "Apache-2.0"},
                    "stargazers_count": 42,
                    "forks_count": 5,
                    "open_issues_count": 2,
                    "topics": ["ai-agents", "security"],
                    "html_url": "https://github.com/One0/AgentForge",
                    "pushed_at": "2026-12-28T10:00:00Z",
                },
            )
        if path == "/repos/One0/AgentForge/pulls":
            return httpx.Response(
                200,
                json=[
                    {
                        "number": 30,
                        "title": "feat(github): add read-only GitHub Center",
                        "state": "closed",
                        "merged_at": "2026-12-28T12:00:00Z",
                        "draft": False,
                        "user": {"login": "One0"},
                        "head": {"ref": "feature/github-center"},
                        "base": {"ref": "main"},
                        "html_url": "javascript:alert(1)",
                        "updated_at": "2026-12-28T12:00:00Z",
                    },
                    "skip-non-dict",
                ],
            )
        if path == "/repos/One0/AgentForge/releases":
            return httpx.Response(
                200,
                json=[
                    {
                        "tag_name": "v0.3.0",
                        "name": "AgentForge v0.3.0",
                        "prerelease": False,
                        "draft": False,
                        "published_at": "2026-12-27T18:00:00Z",
                        "html_url": "https://github.com/One0/AgentForge/releases/tag/v0.3.0",
                    },
                    {"name": "missing-tag"},
                ],
            )
        if path == "/repos/One0/AgentForge/actions/runs":
            return httpx.Response(
                200,
                json={
                    "workflow_runs": [
                        {
                            "id": 999,
                            "name": "CI",
                            "head_branch": "main",
                            "head_sha": "abcdef1234567890",
                            "event": "push",
                            "status": "completed",
                            "conclusion": "success",
                            "html_url": "https://github.com/One0/AgentForge/actions/runs/999",
                            "updated_at": "2026-12-28T12:05:00Z",
                        }
                    ]
                },
            )
        return httpx.Response(404, json={"message": "not found"})

    client = _make_client(
        allow_egress=False,
        allow_github_egress=True,
        demo_mode=False,
        token="test-readonly-token",
        transport=httpx.MockTransport(handler),
    )
    resp = client.get("/api/v1/github/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "live"
    assert data["is_demo"] is False
    assert data["repository"]["stars"] == 42
    assert data["repository"]["license_spdx"] == "Apache-2.0"
    assert data["pull_requests"][0]["state"] == "merged"
    assert data["pull_requests"][0]["html_url"] is None
    assert len(data["releases"]) == 1
    assert data["workflow_runs"][0]["head_sha"] == "abcdef1"
    assert captured_auth == ["Bearer test-readonly-token"] * 4


@pytest.mark.parametrize(
    ("status_code", "expected_status", "expected_code"),
    [
        (404, 404, "github_repo_not_found"),
        (429, 429, "github_rate_limited"),
        (500, 502, "github_upstream_error"),
    ],
)
def test_github_overview_live_maps_http_errors(
    status_code: int,
    expected_status: int,
    expected_code: str,
) -> None:
    transport = httpx.MockTransport(lambda _req: httpx.Response(status_code, json={}))
    client = _make_client(
        allow_egress=False,
        allow_github_egress=True,
        demo_mode=False,
        transport=transport,
    )
    resp = client.get("/api/v1/github/overview?mode=live")
    assert resp.status_code == expected_status
    assert resp.json()["error"]["code"] == expected_code


def test_github_overview_live_handles_invalid_json_and_network_error() -> None:
    bad_json_transport = httpx.MockTransport(lambda _req: httpx.Response(200, content=b"not-json"))
    client_bad = _make_client(
        allow_egress=False,
        allow_github_egress=True,
        demo_mode=False,
        transport=bad_json_transport,
    )
    resp_bad = client_bad.get("/api/v1/github/overview?mode=live")
    assert resp_bad.status_code == 502
    assert resp_bad.json()["error"]["code"] == "github_upstream_error"

    non_dict_transport = httpx.MockTransport(
        lambda _req: httpx.Response(200, content=json.dumps([]).encode("utf-8"))
    )
    client_list = _make_client(
        allow_egress=False,
        allow_github_egress=True,
        demo_mode=False,
        transport=non_dict_transport,
    )
    resp_list = client_list.get("/api/v1/github/overview?mode=live")
    assert resp_list.status_code == 502

    def boom(_req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down")

    client_net = _make_client(
        allow_egress=False,
        allow_github_egress=True,
        demo_mode=False,
        transport=httpx.MockTransport(boom),
    )
    resp_net = client_net.get("/api/v1/github/overview?mode=live")
    assert resp_net.status_code == 502
    assert resp_net.json()["error"]["code"] == "github_upstream_error"
