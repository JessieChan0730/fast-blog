"""Pydantic schemas for the user app.

Three resource families plus auth:
    - Permission   (lowest-level capability, `resource:action`)
    - Role         (a bag of Permissions)
    - User         (has zero or more Roles)
    - Auth         (login / refresh / token / me)

All read-models use `from_attributes=True` so they hydrate directly
from SQLAlchemy ORM instances.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# ---------------------------------------------------------------------------
# Permission
# ---------------------------------------------------------------------------


class PermissionBase(BaseModel):
    code: str = Field(..., max_length=64, description="`resource:action`, e.g. `user:read`")
    name: str = Field(..., max_length=64)
    group: str = Field(..., max_length=32, description="UI grouping, e.g. `user`")
    description: str | None = Field(default=None, max_length=255)


class PermissionCreate(PermissionBase):
    pass


class PermissionUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=64)
    group: str | None = Field(default=None, max_length=32)
    description: str | None = Field(default=None, max_length=255)


class PermissionRead(PermissionBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Role
# ---------------------------------------------------------------------------


class RoleBase(BaseModel):
    code: str = Field(..., max_length=64)
    name: str = Field(..., max_length=64)
    description: str | None = Field(default=None, max_length=255)


class RoleCreate(RoleBase):
    permission_ids: list[int] = Field(default_factory=list)


class RoleUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=64)
    description: str | None = Field(default=None, max_length=255)


class RolePermissionsUpdate(BaseModel):
    """Replace the role's permission set."""

    permission_ids: list[int]


class RoleRead(RoleBase):
    id: int
    created_at: datetime
    updated_at: datetime
    permissions: list[PermissionRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str | None = Field(default=None, max_length=128)
    nickname: str | None = Field(default=None, max_length=64)
    avatar: str | None = Field(default=None, max_length=512)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=128)
    is_super: bool = False
    role_ids: list[int] = Field(default_factory=list)


class UserUpdate(BaseModel):
    """Admin-side profile/status update — does NOT touch password or roles."""

    email: str | None = Field(default=None, max_length=128)
    nickname: str | None = Field(default=None, max_length=64)
    avatar: str | None = Field(default=None, max_length=512)
    status: str | None = Field(default=None, max_length=16)
    is_super: bool | None = None


class UserSelfUpdate(BaseModel):
    """Self-service profile update — restricted to fields a user may
    change on themselves. `status`, `is_super`, and roles are NOT here
    on purpose; those only move through admin endpoints.

    `username` IS allowed here (re-login is enforced on the client) but
    it stays out of admin `UserUpdate` — admin user management is a
    separate flow.
    """

    username: str | None = Field(default=None, min_length=3, max_length=64)
    email: str | None = Field(default=None, max_length=128)
    nickname: str | None = Field(default=None, max_length=64)
    avatar: str | None = Field(default=None, max_length=512)


class UserRolesUpdate(BaseModel):
    role_ids: list[int]


class AdminPasswordReset(BaseModel):
    """Admin force-reset. No old-password check."""

    new_password: str = Field(..., min_length=6, max_length=128)


class PasswordChange(BaseModel):
    """Self-service password change. Requires the current password."""

    old_password: str = Field(..., min_length=6, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserRead(UserBase):
    id: int
    is_super: bool
    status: str
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime
    roles: list[RoleRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class PaginatedUsers(BaseModel):
    total: int
    page: int
    size: int
    items: list[UserRead]


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    """JSON-body alternative to the OAuth2 form login."""

    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordResetRequest(BaseModel):
    """Body of POST /auth/password/forgot.

    Two paths, picked by `role`:
      - `super`: the requester claims to be a super-admin; they submit
        their `username` and the code is emailed to that user's email.
      - `normal`: the requester is a regular user; they submit their
        `username` and every active super-admin gets emailed + an
        in-app notification with the code.
    """

    role: Literal["super", "normal"]
    username: str = Field(..., min_length=1, max_length=64)

    @model_validator(mode="after")
    def _check_identifier(self) -> PasswordResetRequest:
        if not self.username:
            raise ValueError("username is required")
        return self


class PasswordCodeVerifyRequest(BaseModel):
    """Body of POST /auth/password/verify-code — username plus the 6-digit
    code received via email (super) or relayed by an administrator
    (normal)."""

    username: str = Field(..., min_length=1, max_length=64)
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^[0-9]{6}$")


class PasswordCodeVerifyResponse(BaseModel):
    """Returned by /auth/password/verify-code on success — the JWT to
    pass into /auth/password/reset."""

    token: str


class PasswordResetConfirm(BaseModel):
    """Body of POST /auth/password/reset — token from email + new password."""

    token: str
    new_password: str = Field(..., min_length=6, max_length=128)
