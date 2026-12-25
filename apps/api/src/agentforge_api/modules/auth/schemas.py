"""Pydantic API contracts for authentication, sessions, and admin user management."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from agentforge_api.modules.auth.policy import AuthMode, Role


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class AuthUserResponse(BaseModel):
    id: str
    username: str
    display_name: str
    role: Role
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime | None = None


class AuthMeResponse(BaseModel):
    deployment_profile: Literal["local", "cloud"]
    auth_required: bool
    authenticated: bool
    auth_mode: AuthMode | Literal["anonymous"]
    cookie_secure: bool
    user: AuthUserResponse | None = None
    correlation_id: str


class LoginResponse(BaseModel):
    authenticated: bool
    user: AuthUserResponse
    expires_at: datetime
    correlation_id: str


class LogoutResponse(BaseModel):
    revoked: bool
    correlation_id: str


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=12, max_length=256)
    role: Role = "viewer"


class UserUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Role | None = None
    is_active: bool | None = None
    new_password: str | None = Field(default=None, min_length=12, max_length=256)


class UserListResponse(BaseModel):
    users: list[AuthUserResponse]
    correlation_id: str
