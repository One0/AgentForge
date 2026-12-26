"""Unit tests for modules/auth/cli.py (bootstrap-admin without argv secrets)."""

import getpass

import pytest

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.modules.auth import cli as auth_cli


class _StubAuthService:
    last_call: tuple[str, str, str] | None = None
    next_result: tuple[bool, str] = (True, "Created admin user 'owner' (id=u1).")
    raise_error: AppError | None = None

    def __init__(self, _settings: Settings) -> None:
        return None

    def bootstrap_admin(
        self,
        *,
        username: str,
        display_name: str,
        password: str,
    ) -> tuple[bool, str]:
        _StubAuthService.last_call = (username, display_name, password)
        if _StubAuthService.raise_error is not None:
            raise _StubAuthService.raise_error
        return _StubAuthService.next_result


def _reset_stub() -> None:
    _StubAuthService.last_call = None
    _StubAuthService.next_result = (True, "Created admin user 'owner' (id=u1).")
    _StubAuthService.raise_error = None


def test_bootstrap_admin_from_env_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _reset_stub()
    synthetic_pw = "EnvAdmin-Pass-" + "StrongValue-99"
    cfg = Settings(
        _env_file=None,
        agentforge_bootstrap_admin_username="owner",
        agentforge_bootstrap_admin_password=synthetic_pw,
    )
    monkeypatch.setattr(auth_cli, "get_settings", lambda: cfg)
    monkeypatch.setattr(auth_cli, "AuthService", _StubAuthService)

    code = auth_cli.main(["bootstrap-admin", "--from-env", "--display-name", "Forge Owner"])
    captured = capsys.readouterr()
    assert code == 0
    assert "Created admin user 'owner'" in captured.out
    assert synthetic_pw not in captured.out
    assert synthetic_pw not in captured.err
    assert _StubAuthService.last_call == ("owner", "Forge Owner", synthetic_pw)


def test_bootstrap_admin_from_env_missing_values_and_username_fallback(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _reset_stub()
    empty_cfg = Settings(
        _env_file=None,
        agentforge_bootstrap_admin_username="",
        agentforge_bootstrap_admin_password="",
    )
    monkeypatch.setattr(auth_cli, "get_settings", lambda: empty_cfg)
    monkeypatch.setattr(auth_cli, "AuthService", _StubAuthService)

    assert auth_cli.main(["bootstrap-admin", "--from-env"]) == 1
    assert "required" in capsys.readouterr().err

    synthetic_pw = "Fallback-Pass-" + "StrongValue-42"
    pw_only_cfg = Settings(
        _env_file=None,
        agentforge_bootstrap_admin_username="",
        agentforge_bootstrap_admin_password=synthetic_pw,
    )
    monkeypatch.setattr(auth_cli, "get_settings", lambda: pw_only_cfg)

    code = auth_cli.main(["bootstrap-admin", "--from-env", "--username", "cli_owner"])
    assert code == 0
    assert _StubAuthService.last_call == ("cli_owner", "AgentForge Owner", synthetic_pw)


def test_bootstrap_admin_interactive_match_and_mismatch(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _reset_stub()
    cfg = Settings(_env_file=None)
    monkeypatch.setattr(auth_cli, "get_settings", lambda: cfg)
    monkeypatch.setattr(auth_cli, "AuthService", _StubAuthService)

    prompts_mismatch = iter(["Interactive-Pass-11", "Different-Pass-22"])
    monkeypatch.setattr("builtins.input", lambda _prompt: "prompt_owner")
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: next(prompts_mismatch))

    assert auth_cli.main(["bootstrap-admin"]) == 1
    assert "do not match" in capsys.readouterr().err
    assert _StubAuthService.last_call is None

    synthetic_pw = "Interactive-Pass-" + "MatchValue-77"
    prompts_match = iter([synthetic_pw, synthetic_pw])
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: next(prompts_match))

    _StubAuthService.next_result = (False, "User 'prompt_owner' already exists (role=admin).")
    code = auth_cli.main(["bootstrap-admin"])
    captured = capsys.readouterr()
    assert code == 0
    assert "already exists" in captured.out
    assert synthetic_pw not in captured.out
    assert _StubAuthService.last_call == ("prompt_owner", "AgentForge Owner", synthetic_pw)


def test_bootstrap_admin_app_error_and_missing_subcommand(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _reset_stub()
    cfg = Settings(
        _env_file=None,
        agentforge_bootstrap_admin_username="owner",
        agentforge_bootstrap_admin_password="short",
    )
    _StubAuthService.raise_error = AppError(
        code="weak_password",
        status_code=400,
        message="Password must be between 12 and 256 characters long.",
    )
    monkeypatch.setattr(auth_cli, "get_settings", lambda: cfg)
    monkeypatch.setattr(auth_cli, "AuthService", _StubAuthService)

    assert auth_cli.main(["bootstrap-admin", "--from-env"]) == 1
    err = capsys.readouterr().err
    assert "weak_password" in err
    assert "between 12 and 256" in err

    with pytest.raises(SystemExit) as exit_info:
        auth_cli.main([])
    assert exit_info.value.code == 2
