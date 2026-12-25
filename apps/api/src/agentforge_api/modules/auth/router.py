"""FastAPI auth routes and centralized fail-closed RBAC/CSRF dependency."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from agentforge_api.core.config import Settings, get_settings
from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.modules.auth.policy import (
    AuthPrincipal,
    Role,
    has_required_role,
    resolve_required_role,
    verify_csrf_origin,
)
from agentforge_api.modules.auth.schemas import (
    AuthMeResponse,
    AuthUserResponse,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    UserCreateRequest,
    UserListResponse,
    UserUpdateRequest,
)
from agentforge_api.modules.auth.service import AuthService, _to_user_response

auth_router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthService:
    """Construct an AuthService bound to current runtime settings."""
    return AuthService(settings)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def _check_origin(request: Request, settings: Settings) -> None:
    verify_csrf_origin(
        method=request.method,
        origin_header=request.headers.get("origin"),
        referer_header=request.headers.get("referer"),
        allowed_origins=settings.cors_origins,
    )


def enforce_api_access(
    request: Request,
    settings: SettingsDep,
    auth_service: AuthServiceDep,
) -> AuthPrincipal:
    """Central fail-closed dependency enforcing session auth, CSRF origin, and RBAC."""
    raw_cookie = request.cookies.get(settings.agentforge_auth_cookie_name)
    principal = auth_service.get_principal_for_request(raw_cookie)
    if principal.auth_mode == "session":
        _check_origin(request, settings)

    required_role: Role = resolve_required_role(request.method, request.url.path)
    if not has_required_role(principal.role, required_role):
        raise AppError(
            code="forbidden",
            status_code=403,
            message=f"Role '{principal.role}' does not have '{required_role}' access.",
        )

    request.state.principal = principal
    return principal


def require_admin(
    request: Request,
    settings: SettingsDep,
    auth_service: AuthServiceDep,
) -> AuthPrincipal:
    raw_cookie = request.cookies.get(settings.agentforge_auth_cookie_name)
    principal = auth_service.get_principal_for_request(raw_cookie)
    if principal.auth_mode == "session":
        _check_origin(request, settings)
    if not has_required_role(principal.role, "admin"):
        raise AppError(
            code="forbidden",
            status_code=403,
            message="Admin role is required for this operation.",
        )
    return principal


AdminPrincipalDep = Annotated[AuthPrincipal, Depends(require_admin)]


@auth_router.get("/me", response_model=AuthMeResponse)
def auth_me(
    request: Request,
    settings: SettingsDep,
    auth_service: AuthServiceDep,
) -> AuthMeResponse:
    """Return honest session and deployment auth status without throwing 401."""
    raw_cookie = request.cookies.get(settings.agentforge_auth_cookie_name)
    return auth_service.get_auth_me(raw_cookie)


@auth_router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    settings: SettingsDep,
    auth_service: AuthServiceDep,
) -> LoginResponse:
    """Authenticate a user and set an HttpOnly session cookie."""
    _check_origin(request, settings)
    client_host = request.client.host if request.client is not None else "unknown"
    user, raw_cookie, expires_at = auth_service.login(
        payload,
        ip_address=client_host,
        user_agent=request.headers.get("user-agent"),
    )
    response.set_cookie(
        key=settings.agentforge_auth_cookie_name,
        value=raw_cookie,
        max_age=settings.agentforge_auth_session_ttl_hours * 3600,
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.agentforge_auth_cookie_samesite,
        path="/",
    )
    return LoginResponse(
        authenticated=True,
        user=_to_user_response(user),
        expires_at=expires_at,
        correlation_id=correlation_id_var.get(),
    )


@auth_router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    response: Response,
    settings: SettingsDep,
    auth_service: AuthServiceDep,
) -> LogoutResponse:
    """Revoke current session (if present) and clear the HttpOnly session cookie."""
    _check_origin(request, settings)
    raw_cookie = request.cookies.get(settings.agentforge_auth_cookie_name)
    revoked = auth_service.logout(raw_cookie)
    response.delete_cookie(
        key=settings.agentforge_auth_cookie_name,
        path="/",
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.agentforge_auth_cookie_samesite,
    )
    return LogoutResponse(
        revoked=revoked,
        correlation_id=correlation_id_var.get(),
    )


@auth_router.post("/logout-all", response_model=dict[str, object])
def logout_all(
    request: Request,
    response: Response,
    settings: SettingsDep,
    auth_service: AuthServiceDep,
) -> dict[str, object]:
    """Revoke all active sessions for the signed-in user."""
    raw_cookie = request.cookies.get(settings.agentforge_auth_cookie_name)
    principal = auth_service.get_principal_for_request(raw_cookie)
    if principal.auth_mode == "session":
        _check_origin(request, settings)
    revoked_count = auth_service.logout_all(principal)
    response.delete_cookie(
        key=settings.agentforge_auth_cookie_name,
        path="/",
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.agentforge_auth_cookie_samesite,
    )
    return {
        "sessions_revoked": revoked_count,
        "correlation_id": correlation_id_var.get(),
    }


@auth_router.get("/users", response_model=UserListResponse)
def list_users(
    _admin: AdminPrincipalDep,
    auth_service: AuthServiceDep,
) -> UserListResponse:
    """List AgentForge accounts (admin only, never exposes password hashes)."""
    return auth_service.list_users()


@auth_router.post(
    "/users",
    response_model=AuthUserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    payload: UserCreateRequest,
    admin: AdminPrincipalDep,
    auth_service: AuthServiceDep,
) -> AuthUserResponse:
    """Create a new RBAC account (admin only)."""
    return auth_service.create_user(payload, actor=admin)


@auth_router.patch("/users/{user_id}", response_model=AuthUserResponse)
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    admin: AdminPrincipalDep,
    auth_service: AuthServiceDep,
) -> AuthUserResponse:
    """Update account role/status/password (admin only; revokes sessions on deactivation/reset)."""
    return auth_service.update_user(user_id, payload, actor=admin)
