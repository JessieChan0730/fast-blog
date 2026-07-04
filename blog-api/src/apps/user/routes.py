"""HTTP routes for the user app.

Four routers exported, wired with their own prefixes in `src/api.py`:
    - `auth_router`        → /auth      (login, refresh, me, change-password)
    - `user_router`        → /users     (CRUD, role assignment, password reset)
    - `role_router`        → /roles     (CRUD, permission assignment)
    - `permission_router`  → /permissions (CRUD)

Every admin endpoint declares its permission via
`Depends(require_permission(Permissions.X))`; super-users bypass.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from redis.asyncio import Redis

from src.apps.operation_log import services as log_services
from src.apps.user import services
from src.apps.user.models import User
from src.apps.user.schemas import (
    AccessTokenResponse,
    AdminPasswordReset,
    LoginRequest,
    PaginatedUsers,
    PasswordChange,
    PasswordCodeVerifyRequest,
    PasswordCodeVerifyResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    PermissionCreate,
    PermissionRead,
    PermissionUpdate,
    RefreshRequest,
    RoleCreate,
    RolePermissionsUpdate,
    RoleRead,
    RoleUpdate,
    TokenResponse,
    UserCreate,
    UserRead,
    UserRolesUpdate,
    UserSelfUpdate,
    UserUpdate,
)
from src.core.constants import Permissions
from src.core.deps import CurrentUser, DBSession, require_permission
from src.core.redis import get_redis
from src.core.schemas import ApiResponse, success
from src.core.security import (
    TOKEN_TYPE_REFRESH,
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
)

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

auth_router = APIRouter()


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


async def _login_and_issue_from_request(
    db,
    request: Request,
    *,
    username: str,
    password: str,
) -> TokenResponse:
    try:
        user = await services.authenticate(db, username=username, password=password)
    except services.AuthError as exc:
        await log_services.record_login(
            db,
            request,
            username=username,
            user_id=None,
            success=False,
            reason=str(exc),
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    await services.record_login(db, user, ip=_client_ip(request))
    await log_services.record_login(
        db,
        request,
        username=user.username,
        user_id=user.id,
        success=True,
    )
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@auth_router.post(
    "/login",
    response_model=ApiResponse[TokenResponse],
    summary="Login (OAuth2 password form — used by Swagger's Authorize button)",
)
async def login_form(
    db: DBSession,
    request: Request,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> ApiResponse[TokenResponse]:
    token = await _login_and_issue_from_request(
        db,
        request,
        username=form.username,
        password=form.password,
    )
    return success(token)


@auth_router.post(
    "/login/json",
    response_model=ApiResponse[TokenResponse],
    summary="Login with a JSON body (preferred from the CMS frontend)",
)
async def login_json(
    db: DBSession, request: Request, payload: LoginRequest
) -> ApiResponse[TokenResponse]:
    token = await _login_and_issue_from_request(
        db,
        request,
        username=payload.username,
        password=payload.password,
    )
    return success(token)


@auth_router.post("/refresh", response_model=ApiResponse[AccessTokenResponse])
async def refresh_token(db: DBSession, payload: RefreshRequest) -> ApiResponse[AccessTokenResponse]:
    try:
        decoded = decode_token(payload.refresh_token, expected_type=TOKEN_TYPE_REFRESH)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        ) from exc

    user_id = int(decoded["sub"])
    user = await services.get_user_by_id(db, user_id)
    if user is None or user.status != "normal":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable")
    return success(AccessTokenResponse(access_token=create_access_token(user.id)))


@auth_router.post(
    "/password/forgot",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Request a password-reset code (super path emails the user; normal path notifies every super_user)",
)
async def forgot_password(
    db: DBSession,
    redis: Annotated[Redis, Depends(get_redis)],
    payload: PasswordResetRequest,
    background: BackgroundTasks,
) -> None:
    """Always responds 204 so the endpoint can't be used to enumerate
    accounts.
    """
    try:
        if payload.role == "super":
            await services.request_password_reset_for_super(
                db, redis, background, username=payload.username
            )
        else:
            await services.request_password_reset_for_normal(
                db, redis, background, username=payload.username
            )
    except services.PasswordResetRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post(
    "/password/verify-code",
    response_model=ApiResponse[PasswordCodeVerifyResponse],
    summary="Exchange a verification code for a short-lived password-reset token",
)
async def verify_password_code(
    db: DBSession,
    redis: Annotated[Redis, Depends(get_redis)],
    payload: PasswordCodeVerifyRequest,
) -> ApiResponse[PasswordCodeVerifyResponse]:
    try:
        token = await services.verify_password_reset_code(
            db, redis, username=payload.username, code=payload.code
        )
    except services.AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="invalid or expired code"
        ) from exc
    return success(PasswordCodeVerifyResponse(token=token))


@auth_router.post(
    "/password/reset",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Set a new password using the short-lived token from /password/verify-code",
)
async def reset_password(db: DBSession, payload: PasswordResetConfirm) -> None:
    try:
        await services.reset_password_with_token(
            db, token=payload.token, new_password=payload.new_password
        )
    except services.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@auth_router.get("/me", response_model=ApiResponse[UserRead])
async def whoami(current_user: CurrentUser) -> ApiResponse[UserRead]:
    return success(current_user)


@auth_router.patch(
    "/me",
    response_model=ApiResponse[UserRead],
    summary="Update my own profile (username / nickname / email / avatar)",
)
async def update_me(
    db: DBSession,
    request: Request,
    current_user: CurrentUser,
    payload: UserSelfUpdate,
) -> ApiResponse[UserRead]:
    try:
        user = await services.update_user(
            db,
            current_user,
            username=payload.username,
            email=payload.email,
            nickname=payload.nickname,
            avatar=payload.avatar,
        )
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="user",
            action="update",
            target_type="user",
            target_id=current_user.id,
            detail={"changes": payload.model_dump(exclude_unset=True), "scope": "self"},
            ip=log_services.get_client_ip(request),
        )
        return success(user)
    except services.ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@auth_router.post(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change my own password",
)
async def change_my_password(
    db: DBSession, request: Request, current_user: CurrentUser, payload: PasswordChange
) -> None:
    try:
        await services.change_password(
            db,
            current_user,
            old_password=payload.old_password,
            new_password=payload.new_password,
        )
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="user",
            action="update",
            target_type="user_password",
            target_id=current_user.id,
            detail={"scope": "self"},
            ip=log_services.get_client_ip(request),
        )
    except services.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Users (admin)
# ---------------------------------------------------------------------------

user_router = APIRouter()


@user_router.get("", response_model=ApiResponse[PaginatedUsers])
async def list_users_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = Query(None, description="match against username/email/nickname"),
    status: str | None = Query(
        None,
        pattern="^(normal|disabled)$",
        description="filter by user status",
    ),
) -> ApiResponse[PaginatedUsers]:
    items, total = await services.list_users(
        db, page=page, size=size, keyword=keyword, status=status
    )
    return success(
        PaginatedUsers(
            total=total,
            page=page,
            size=size,
            items=[UserRead.model_validate(u) for u in items],
        )
    )


@user_router.get("/{user_id}", response_model=ApiResponse[UserRead])
async def get_user_endpoint(
    user_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
) -> ApiResponse[UserRead]:
    user = await services.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return success(user)


@user_router.post(
    "",
    response_model=ApiResponse[UserRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_user_endpoint(
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_CREATE))],
    payload: UserCreate,
) -> ApiResponse[UserRead]:
    try:
        user = await services.create_user(
            db,
            username=payload.username,
            password=payload.password,
            email=payload.email,
            nickname=payload.nickname,
            avatar=payload.avatar,
            is_super=payload.is_super,
            role_ids=payload.role_ids,
        )
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="user",
            action="create",
            target_type="user",
            target_id=user.id,
            detail={"username": user.username, "email": user.email, "is_super": user.is_super},
            ip=log_services.get_client_ip(request),
        )
        return success(user)
    except services.ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except services.NotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@user_router.patch("/{user_id}", response_model=ApiResponse[UserRead])
async def update_user_endpoint(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_UPDATE))],
) -> ApiResponse[UserRead]:
    user = await services.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        user = await services.update_user(
            db,
            user,
            email=payload.email,
            nickname=payload.nickname,
            avatar=payload.avatar,
            status=payload.status,
            is_super=payload.is_super,
        )
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="user",
            action="update",
            target_type="user",
            target_id=user_id,
            detail={"changes": payload.model_dump(exclude_unset=True), "username": user.username},
            ip=log_services.get_client_ip(request),
        )
        return success(user)
    except services.ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except services.LastSuperAdminError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@user_router.put("/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
async def admin_reset_password_endpoint(
    user_id: int,
    payload: AdminPasswordReset,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_UPDATE))],
) -> None:
    user = await services.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await services.admin_reset_password(db, user, payload.new_password)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="user",
        action="update",
        target_type="user_password",
        target_id=user_id,
        detail={"username": user.username, "scope": "admin"},
        ip=log_services.get_client_ip(request),
    )


@user_router.put("/{user_id}/roles", response_model=ApiResponse[UserRead])
async def assign_roles_endpoint(
    user_id: int,
    payload: UserRolesUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_UPDATE))],
) -> ApiResponse[UserRead]:
    user = await services.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        updated = await services.assign_user_roles(db, user, payload.role_ids)
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="user",
            action="update",
            target_type="user_roles",
            target_id=user_id,
            detail={"username": updated.username, "role_ids": payload.role_ids},
            ip=log_services.get_client_ip(request),
        )
        return success(updated)
    except services.NotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@user_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_endpoint(
    user_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_DELETE))],
) -> None:
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    user = await services.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    detail = {"username": user.username, "email": user.email}
    try:
        await services.soft_delete_user(db, user)
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="user",
            action="delete",
            target_type="user",
            target_id=user_id,
            detail=detail,
            ip=log_services.get_client_ip(request),
        )
    except services.LastSuperAdminError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------

role_router = APIRouter()


@role_router.get("", response_model=ApiResponse[list[RoleRead]])
async def list_roles_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ROLE_READ))],
):
    return success(await services.list_roles(db))


@role_router.get("/{role_id}", response_model=ApiResponse[RoleRead])
async def get_role_endpoint(
    role_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ROLE_READ))],
):
    role = await services.get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return success(role)


@role_router.post("", response_model=ApiResponse[RoleRead], status_code=status.HTTP_201_CREATED)
async def create_role_endpoint(
    payload: RoleCreate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.ROLE_CREATE))],
):
    try:
        role = await services.create_role(
            db,
            code=payload.code,
            name=payload.name,
            description=payload.description,
            permission_ids=payload.permission_ids,
        )
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="role",
            action="create",
            target_type="role",
            target_id=role.id,
            detail={"code": role.code, "name": role.name},
            ip=log_services.get_client_ip(request),
        )
        return success(role)
    except services.ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except services.NotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@role_router.patch("/{role_id}", response_model=ApiResponse[RoleRead])
async def update_role_endpoint(
    role_id: int,
    payload: RoleUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.ROLE_UPDATE))],
):
    role = await services.get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    role = await services.update_role(db, role, name=payload.name, description=payload.description)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="role",
        action="update",
        target_type="role",
        target_id=role_id,
        detail={"changes": payload.model_dump(exclude_unset=True), "code": role.code},
        ip=log_services.get_client_ip(request),
    )
    return success(role)


@role_router.put("/{role_id}/permissions", response_model=ApiResponse[RoleRead])
async def set_role_permissions_endpoint(
    role_id: int,
    payload: RolePermissionsUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.ROLE_UPDATE))],
):
    role = await services.get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    try:
        updated = await services.set_role_permissions(db, role, payload.permission_ids)
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="role",
            action="update",
            target_type="role_permissions",
            target_id=role_id,
            detail={"code": updated.code, "permission_ids": payload.permission_ids},
            ip=log_services.get_client_ip(request),
        )
        return success(updated)
    except services.NotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@role_router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role_endpoint(
    role_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.ROLE_DELETE))],
) -> None:
    role = await services.get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    detail = {"code": role.code, "name": role.name}
    await services.delete_role(db, role)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="role",
        action="delete",
        target_type="role",
        target_id=role_id,
        detail=detail,
        ip=log_services.get_client_ip(request),
    )


# ---------------------------------------------------------------------------
# Permissions
# ---------------------------------------------------------------------------

permission_router = APIRouter()


@permission_router.get("", response_model=ApiResponse[list[PermissionRead]])
async def list_permissions_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.PERMISSION_READ))],
    group: str | None = Query(None),
):
    return success(await services.list_permissions(db, group=group))


@permission_router.get("/{permission_id}", response_model=ApiResponse[PermissionRead])
async def get_permission_endpoint(
    permission_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.PERMISSION_READ))],
):
    perm = await services.get_permission_by_id(db, permission_id)
    if perm is None:
        raise HTTPException(status_code=404, detail="Permission not found")
    return success(perm)


@permission_router.post(
    "", response_model=ApiResponse[PermissionRead], status_code=status.HTTP_201_CREATED
)
async def create_permission_endpoint(
    payload: PermissionCreate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.PERMISSION_CREATE))],
):
    try:
        permission = await services.create_permission(
            db,
            code=payload.code,
            name=payload.name,
            group=payload.group,
            description=payload.description,
        )
        await log_services.audit_operation(
            db,
            user_id=current_user.id,
            module="permission",
            action="create",
            target_type="permission",
            target_id=permission.id,
            detail={"code": permission.code, "name": permission.name},
            ip=log_services.get_client_ip(request),
        )
        return success(permission)
    except services.ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@permission_router.patch("/{permission_id}", response_model=ApiResponse[PermissionRead])
async def update_permission_endpoint(
    permission_id: int,
    payload: PermissionUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.PERMISSION_UPDATE))],
):
    perm = await services.get_permission_by_id(db, permission_id)
    if perm is None:
        raise HTTPException(status_code=404, detail="Permission not found")
    updated = await services.update_permission(
        db,
        perm,
        name=payload.name,
        group=payload.group,
        description=payload.description,
    )
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="permission",
        action="update",
        target_type="permission",
        target_id=permission_id,
        detail={"changes": payload.model_dump(exclude_unset=True), "code": updated.code},
        ip=log_services.get_client_ip(request),
    )
    return success(updated)


@permission_router.delete("/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_permission_endpoint(
    permission_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.PERMISSION_DELETE))],
) -> None:
    perm = await services.get_permission_by_id(db, permission_id)
    if perm is None:
        raise HTTPException(status_code=404, detail="Permission not found")
    detail = {"code": perm.code, "name": perm.name}
    try:
        await services.delete_permission(db, perm)
    except services.ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="permission",
        action="delete",
        target_type="permission",
        target_id=permission_id,
        detail=detail,
        ip=log_services.get_client_ip(request),
    )


# Back-compat: `router` is the legacy name referenced from src/api.py before
# this app shipped multiple sub-routers. Keep it pointing at the user CRUD
# router so old wiring doesn't silently 404.
router = user_router
