"""Business logic + DB queries for the user app.

Routes stay thin: they validate input, call into here, and translate
service errors into HTTP responses. Anything that touches the DB or
encodes an invariant of the domain model lives in this module.

Conventions:
- A function that returns `User | None` (or similar) means "not found is
  not an error here, the caller decides".
- A function that raises `ServiceError` means "the request was
  semantically invalid" (duplicate username, wrong password, etc.). The
  routes layer maps these to 4xx.
- All queries that load `User`/`Role` use `selectinload` for the next
  level of relations even though `lazy="selectin"` is already set on
  the model — being explicit avoids surprises in async contexts and
  documents intent.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import BackgroundTasks
from redis.asyncio import Redis
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.notification import services as notification_services
from src.apps.notification.models import NotificationType
from src.apps.user.models import Permission, Role, User
from src.core.codes import generate_numeric_code
from src.core.config import settings
from src.core.constants import PERMISSION_LABELS, ROLE_DEFINITIONS, Permissions, UserStatus
from src.core.email import (
    send_password_reset_admin_notice_email,
    send_password_reset_code_email,
)
from src.core.i18n import get_email_locale
from src.core.security import (
    TOKEN_TYPE_PASSWORD_RESET,
    TokenError,
    create_password_reset_token,
    decode_token,
    hash_password,
    verify_password,
)

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class ServiceError(Exception):
    """Generic service-layer error. Subclass for specific cases."""


class NotFoundError(ServiceError):
    pass


class ConflictError(ServiceError):
    """Uniqueness violation — username/email/role-code/permission-code taken."""


class AuthError(ServiceError):
    """Bad credentials, disabled account, etc."""


class PasswordResetRequestError(ServiceError):
    """Invalid forgot-password request."""


class LastSuperAdminError(ServiceError):
    """Refuse to delete/demote the only remaining active super-admin."""


# ---------------------------------------------------------------------------
# User: read
# ---------------------------------------------------------------------------


def _user_query(*, include_deleted: bool = False):
    stmt = select(User).options(selectinload(User.roles).selectinload(Role.permissions))
    if not include_deleted:
        stmt = stmt.where(User.deleted_at.is_(None))
    return stmt


async def get_user_by_id(
    db: AsyncSession, user_id: int, *, include_deleted: bool = False
) -> User | None:
    stmt = _user_query(include_deleted=include_deleted).where(User.id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_user_by_username(
    db: AsyncSession, username: str, *, include_deleted: bool = False
) -> User | None:
    stmt = _user_query(include_deleted=include_deleted).where(User.username == username)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_user_by_email(
    db: AsyncSession, email: str, *, include_deleted: bool = False
) -> User | None:
    stmt = _user_query(include_deleted=include_deleted).where(User.email == email)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def list_users(
    db: AsyncSession,
    *,
    page: int = 1,
    size: int = 20,
    keyword: str | None = None,
    status: str | None = None,
    include_deleted: bool = False,
) -> tuple[list[User], int]:
    """Returns (items, total). Filters on username/email/nickname when
    `keyword` is provided, and on `User.status` when `status` is given.
    """
    page = max(page, 1)
    size = max(min(size, 100), 1)

    base = _user_query(include_deleted=include_deleted)
    if keyword:
        like = f"%{keyword}%"
        base = base.where(
            or_(
                User.username.like(like),
                User.email.like(like),
                User.nickname.like(like),
            )
        )
    if status:
        base = base.where(User.status == status)

    # total count — strip the eager-loads and order
    count_stmt = select(func.count()).select_from(base.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = base.order_by(User.id.desc()).offset((page - 1) * size).limit(size)
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


# ---------------------------------------------------------------------------
# User: write
# ---------------------------------------------------------------------------


async def _load_roles(db: AsyncSession, role_ids: list[int]) -> list[Role]:
    if not role_ids:
        return []
    stmt = select(Role).where(Role.id.in_(role_ids)).options(selectinload(Role.permissions))
    roles = list((await db.execute(stmt)).scalars().all())
    if len(roles) != len(set(role_ids)):
        missing = set(role_ids) - {r.id for r in roles}
        raise NotFoundError(f"role(s) not found: {sorted(missing)}")
    return roles


async def create_user(
    db: AsyncSession,
    *,
    username: str,
    password: str,
    email: str | None = None,
    nickname: str | None = None,
    avatar: str | None = None,
    is_super: bool = False,
    role_ids: list[int] | None = None,
) -> User:
    if await get_user_by_username(db, username, include_deleted=True):
        raise ConflictError(f"username already taken: {username!r}")
    if email:
        existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if existing:
            raise ConflictError(f"email already taken: {email!r}")

    user = User(
        username=username,
        password_hash=hash_password(password),
        email=email,
        nickname=nickname,
        avatar=avatar,
        is_super=is_super,
        status=UserStatus.NORMAL,
    )
    if role_ids:
        user.roles = await _load_roles(db, role_ids)

    db.add(user)
    await db.commit()
    # re-fetch so eager-loaded relations are populated for the response
    refreshed = await get_user_by_id(db, user.id)
    assert refreshed is not None
    return refreshed


async def update_user(
    db: AsyncSession,
    user: User,
    *,
    username: str | None = None,
    email: str | None = None,
    nickname: str | None = None,
    avatar: str | None = None,
    status: str | None = None,
    is_super: bool | None = None,
) -> User:
    # Guard: refuse to demote or disable the last active super-admin.
    demoting = is_super is False and user.is_super
    disabling = (
        status is not None
        and status != UserStatus.NORMAL
        and user.status == UserStatus.NORMAL
        and user.is_super
    )
    if demoting or disabling:
        if await _count_active_super_admins(db) <= 1:
            raise LastSuperAdminError("cannot demote or disable the last active super-admin")

    if username is not None and username != user.username:
        existing = (
            await db.execute(select(User).where(User.username == username, User.id != user.id))
        ).scalar_one_or_none()
        if existing:
            raise ConflictError(f"username already taken: {username!r}")
        user.username = username
    if email is not None and email != user.email:
        existing = (
            await db.execute(select(User).where(User.email == email, User.id != user.id))
        ).scalar_one_or_none()
        if existing:
            raise ConflictError(f"email already taken: {email!r}")
        user.email = email
    if nickname is not None:
        user.nickname = nickname
    if avatar is not None:
        user.avatar = avatar
    if status is not None:
        user.status = status
    if is_super is not None:
        user.is_super = is_super

    await db.commit()
    refreshed = await get_user_by_id(db, user.id)
    assert refreshed is not None
    return refreshed


async def soft_delete_user(db: AsyncSession, user: User) -> None:
    if (
        user.is_super
        and user.status == UserStatus.NORMAL
        and user.deleted_at is None
        and await _count_active_super_admins(db) <= 1
    ):
        raise LastSuperAdminError("cannot delete the last active super-admin")
    user.deleted_at = datetime.now(UTC)
    user.status = UserStatus.DISABLED
    await db.commit()


async def admin_reset_password(db: AsyncSession, user: User, new_password: str) -> None:
    user.password_hash = hash_password(new_password)
    user.failed_login_count = 0
    user.locked_until = None
    await db.commit()


async def change_password(
    db: AsyncSession, user: User, *, old_password: str, new_password: str
) -> None:
    if not verify_password(old_password, user.password_hash):
        raise AuthError("old password is incorrect")
    user.password_hash = hash_password(new_password)
    await db.commit()


async def assign_user_roles(db: AsyncSession, user: User, role_ids: list[int]) -> User:
    user.roles = await _load_roles(db, role_ids)
    await db.commit()
    refreshed = await get_user_by_id(db, user.id)
    assert refreshed is not None
    return refreshed


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


async def authenticate(db: AsyncSession, *, username: str, password: str) -> User:
    """Verify credentials, enforce status/lockout, raise AuthError on
    any failure. Returns the loaded User on success.
    """
    user = await get_user_by_username(db, username)
    # Avoid timing-leak between "no user" and "wrong password" — use a
    # constant-time hash compare against a dummy hash if the user is
    # missing. passlib bcrypt is already constant-time per call.
    if user is None:
        # Burn a hash compare so timing is similar to a real failure.
        verify_password(password, "$2b$12$" + "x" * 53)
        raise AuthError("invalid username or password")

    if user.status != UserStatus.NORMAL:
        raise AuthError("account is disabled")

    if user.locked_until and user.locked_until > datetime.utcnow():
        raise AuthError("account is temporarily locked")

    if not verify_password(password, user.password_hash):
        user.failed_login_count = (user.failed_login_count or 0) + 1
        await db.commit()
        raise AuthError("invalid username or password")

    return user


async def record_login(db: AsyncSession, user: User, *, ip: str | None = None) -> None:
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = ip
    user.failed_login_count = 0
    await db.commit()


# ---------------------------------------------------------------------------
# Password reset (forgot-password flow)
# ---------------------------------------------------------------------------


_REDIS_KEY_CODE = "pwd_reset:code:{user_id}"
_REDIS_KEY_COOLDOWN = "pwd_reset:cooldown:{user_id}"


async def _list_super_users(db: AsyncSession) -> list[User]:
    """Active super-users with a usable email. Recipients for the
    admin-notice email and the in-app notifications."""
    stmt = (
        select(User)
        .where(
            User.deleted_at.is_(None),
            User.status == UserStatus.NORMAL,
            User.is_super.is_(True),
        )
        .order_by(User.id.asc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def _count_active_super_admins(db: AsyncSession) -> int:
    """Count of active super-admins (used by the last-super guard)."""
    stmt = select(func.count(User.id)).where(
        User.deleted_at.is_(None),
        User.status == UserStatus.NORMAL,
        User.is_super.is_(True),
    )
    return (await db.execute(stmt)).scalar_one()


async def _start_reset_cycle(
    db: AsyncSession,
    redis: Redis,
    background: BackgroundTasks,
    user: User,
    *,
    notify_admins: bool,
) -> None:
    """Common body of both forgot-password paths.

    Generates a 6-digit code, applies the cooldown, and dispatches it
    through the appropriate channel:
        - `notify_admins=False`: email the user themselves (super path).
        - `notify_admins=True`: email every super_user and insert one
          in-app notification per super_user (normal path).
    """
    cooldown_key = _REDIS_KEY_COOLDOWN.format(user_id=user.id)
    acquired = await redis.set(
        cooldown_key, "1", ex=settings.PASSWORD_RESET_COOLDOWN_SECONDS, nx=True
    )
    if not acquired:
        return

    code = generate_numeric_code(6)
    await redis.set(
        _REDIS_KEY_CODE.format(user_id=user.id),
        code,
        ex=settings.PASSWORD_RESET_CODE_TTL_SECONDS,
    )

    ttl_minutes = max(1, settings.PASSWORD_RESET_CODE_TTL_SECONDS // 60)
    email_locale = get_email_locale()

    if not notify_admins:
        if user.email:
            background.add_task(
                send_password_reset_code_email,
                to=user.email,
                code=code,
                username=user.username,
                ttl_minutes=ttl_minutes,
                locale=email_locale,
            )
        return

    super_users = await _list_super_users(db)
    if not super_users:
        return

    expires_at = (
        datetime.now(UTC) + timedelta(seconds=settings.PASSWORD_RESET_CODE_TTL_SECONDS)
    ).isoformat()
    notification_payload = json.dumps(
        {
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "code": code,
            "expires_at": expires_at,
        },
        ensure_ascii=False,
    )
    notification_title = f"密码重置申请：{user.username}"

    for admin in super_users:
        await notification_services.create_notification(
            db,
            recipient_id=admin.id,
            type=NotificationType.PASSWORD_RESET_REQUEST,
            title=notification_title,
            content=notification_payload,
            commit=False,
        )
        if admin.email:
            background.add_task(
                send_password_reset_admin_notice_email,
                to=admin.email,
                code=code,
                requesting_username=user.username,
                requesting_email=user.email or "",
                ttl_minutes=ttl_minutes,
                locale=email_locale,
            )
    await db.commit()


async def request_password_reset_for_super(
    db: AsyncSession,
    redis: Redis,
    background: BackgroundTasks,
    *,
    username: str,
) -> None:
    """Super-admin path: the requester typed a username. If that active
    user is a super-admin, email the code straight to their email.

    Raises PasswordResetRequestError when the username doesn't resolve
    to an active super-user with an email.
    """
    user = await get_user_by_username(db, username)
    if user is None or user.status != UserStatus.NORMAL or not user.is_super:
        raise PasswordResetRequestError("No matching super-admin user was found")
    if not user.email:
        raise PasswordResetRequestError("This super-admin account has no email configured")
    await _start_reset_cycle(db, redis, background, user, notify_admins=False)


async def request_password_reset_for_normal(
    db: AsyncSession,
    redis: Redis,
    background: BackgroundTasks,
    *,
    username: str,
) -> None:
    """Normal-user path: the requester typed their own username. Fan out
    to every active super-admin (email + in-app notification) so an
    administrator can relay the code out-of-band.

    Raises PasswordResetRequestError when the username doesn't resolve
    to an active normal user.
    """
    user = await get_user_by_username(db, username)
    if user is None or user.status != UserStatus.NORMAL or user.is_super:
        raise PasswordResetRequestError("No matching normal user was found")
    await _start_reset_cycle(db, redis, background, user, notify_admins=True)


async def verify_password_reset_code(
    db: AsyncSession,
    redis: Redis,
    *,
    username: str,
    code: str,
) -> str:
    """Verify a 6-digit code against the one stored in Redis for this
    user and return a short-lived JWT that `/auth/password/reset` will
    accept.

    Raises `AuthError("invalid or expired code")` on every failure path
    (unknown username, disabled user, missing or mismatched code) so the
    route can map all of them to a single generic 400.
    """
    user = await get_user_by_username(db, username)
    if user is None or user.status != UserStatus.NORMAL:
        raise AuthError("invalid or expired code")

    redis_key = _REDIS_KEY_CODE.format(user_id=user.id)
    stored = await redis.get(redis_key)
    if stored is None or stored != code:
        raise AuthError("invalid or expired code")

    # Single-use — delete before minting the JWT so a race can't reuse it.
    await redis.delete(redis_key)

    return create_password_reset_token(
        user.id,
        expires_minutes=settings.JWT_PASSWORD_RESET_AFTER_CODE_EXPIRE_MINUTES,
    )


async def reset_password_with_token(db: AsyncSession, *, token: str, new_password: str) -> User:
    """Verify a password-reset JWT and replace the user's password.

    Raises `AuthError` for any failure mode (bad/expired/wrong-type
    token, missing user, disabled account) so routes can map all of
    them to a single 401.
    """
    try:
        payload = decode_token(token, expected_type=TOKEN_TYPE_PASSWORD_RESET)
    except TokenError as exc:
        raise AuthError("invalid or expired reset token") from exc

    sub = payload.get("sub")
    if sub is None:
        raise AuthError("invalid or expired reset token")
    try:
        user_id = int(sub)
    except (TypeError, ValueError) as exc:
        raise AuthError("invalid or expired reset token") from exc

    user = await get_user_by_id(db, user_id)
    if user is None or user.status != UserStatus.NORMAL:
        raise AuthError("invalid or expired reset token")

    user.password_hash = hash_password(new_password)
    user.failed_login_count = 0
    user.locked_until = None
    await db.commit()
    return user


# ---------------------------------------------------------------------------
# Permission check (used by deps.require_permission)
# ---------------------------------------------------------------------------


async def get_user_permission_codes(db: AsyncSession, user_id: int) -> set[str]:
    user = await get_user_by_id(db, user_id)
    if user is None:
        return set()
    return {p.code for r in user.roles for p in r.permissions}


async def check_user_permission(db: AsyncSession, *, user_id: int, permission_code: str) -> bool:
    user = await get_user_by_id(db, user_id)
    if user is None or user.status != UserStatus.NORMAL:
        return False
    if user.is_super:
        return True
    return any(p.code == permission_code for r in user.roles for p in r.permissions)


# ---------------------------------------------------------------------------
# Role
# ---------------------------------------------------------------------------


async def get_role_by_id(db: AsyncSession, role_id: int) -> Role | None:
    stmt = select(Role).where(Role.id == role_id).options(selectinload(Role.permissions))
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_role_by_code(db: AsyncSession, code: str) -> Role | None:
    stmt = select(Role).where(Role.code == code).options(selectinload(Role.permissions))
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_roles(db: AsyncSession) -> list[Role]:
    stmt = select(Role).order_by(Role.id.asc()).options(selectinload(Role.permissions))
    return list((await db.execute(stmt)).scalars().all())


async def _load_permissions(db: AsyncSession, permission_ids: list[int]) -> list[Permission]:
    if not permission_ids:
        return []
    stmt = select(Permission).where(Permission.id.in_(permission_ids))
    perms = list((await db.execute(stmt)).scalars().all())
    if len(perms) != len(set(permission_ids)):
        missing = set(permission_ids) - {p.id for p in perms}
        raise NotFoundError(f"permission(s) not found: {sorted(missing)}")
    return perms


async def create_role(
    db: AsyncSession,
    *,
    code: str,
    name: str,
    description: str | None = None,
    permission_ids: list[int] | None = None,
) -> Role:
    if await get_role_by_code(db, code):
        raise ConflictError(f"role code already taken: {code!r}")

    role = Role(code=code, name=name, description=description)
    if permission_ids:
        role.permissions = await _load_permissions(db, permission_ids)

    db.add(role)
    await db.commit()
    refreshed = await get_role_by_id(db, role.id)
    assert refreshed is not None
    return refreshed


async def update_role(
    db: AsyncSession,
    role: Role,
    *,
    name: str | None = None,
    description: str | None = None,
) -> Role:
    if name is not None:
        role.name = name
    if description is not None:
        role.description = description
    await db.commit()
    refreshed = await get_role_by_id(db, role.id)
    assert refreshed is not None
    return refreshed


async def set_role_permissions(db: AsyncSession, role: Role, permission_ids: list[int]) -> Role:
    role.permissions = await _load_permissions(db, permission_ids)
    await db.commit()
    refreshed = await get_role_by_id(db, role.id)
    assert refreshed is not None
    return refreshed


async def delete_role(db: AsyncSession, role: Role) -> None:
    await db.delete(role)
    await db.commit()


# ---------------------------------------------------------------------------
# Permission
# ---------------------------------------------------------------------------


async def get_permission_by_id(db: AsyncSession, permission_id: int) -> Permission | None:
    stmt = select(Permission).where(Permission.id == permission_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_permission_by_code(db: AsyncSession, code: str) -> Permission | None:
    stmt = select(Permission).where(Permission.code == code)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_permissions(db: AsyncSession, *, group: str | None = None) -> list[Permission]:
    stmt = select(Permission).order_by(Permission.group, Permission.code)
    if group:
        stmt = stmt.where(Permission.group == group)
    return list((await db.execute(stmt)).scalars().all())


async def create_permission(
    db: AsyncSession,
    *,
    code: str,
    name: str,
    group: str,
    description: str | None = None,
) -> Permission:
    if await get_permission_by_code(db, code):
        raise ConflictError(f"permission code already taken: {code!r}")
    perm = Permission(code=code, name=name, group=group, description=description)
    db.add(perm)
    await db.commit()
    await db.refresh(perm)
    return perm


async def update_permission(
    db: AsyncSession,
    perm: Permission,
    *,
    name: str | None = None,
    group: str | None = None,
    description: str | None = None,
) -> Permission:
    if name is not None:
        perm.name = name
    if group is not None:
        perm.group = group
    if description is not None:
        perm.description = description
    await db.commit()
    await db.refresh(perm)
    return perm


async def delete_permission(db: AsyncSession, perm: Permission) -> None:
    if perm.code in Permissions.all():
        raise ConflictError(f"built-in permission cannot be deleted: {perm.code!r}")
    await db.delete(perm)
    await db.commit()


# ---------------------------------------------------------------------------
# RBAC sync (bootstrap helper)
# ---------------------------------------------------------------------------


async def sync_rbac(
    db: AsyncSession,
) -> dict[str, list]:
    """Idempotently align `permission`, `role`, and `role_permission`
    with the `Permissions` and `ROLE_DEFINITIONS` constants. This is
    the entry point used by both `scripts.sync_rbac` and
    `scripts.create_superuser` on every deploy.

    Behavior, in order:
        1. INSERT any permission code from `Permissions` that's missing
           from the DB. `name` defaults to `PERMISSION_LABELS[code]` then
           to the code itself; `group` is taken from the part before `:`.
        2. INSERT any role from `ROLE_DEFINITIONS` whose code isn't in
           the DB, copying `name` / `description` from the constant.
        3. For each role definition, ensure every permission it lists
           is bound. `"permissions": "*"` means "every permission row
           currently in the DB" (the `admin` superset convention).

    Strictly additive: never DELETEs permissions, roles, or bindings.
    A permission code removed from `Permissions` stays in the DB until
    a migration removes it. A permission an operator added to a role
    through the CMS is preserved. Removals must go through explicit
    migrations so they're reviewable.

    Returns:
        {
            "added_permissions": [code, ...],
            "added_roles": [code, ...],
            "added_bindings": [(role_code, perm_code), ...],
        }
    """
    # 1. Permissions
    existing_perm_codes = set((await db.execute(select(Permission.code))).scalars().all())
    added_permissions: list[str] = []
    for code in Permissions.all():
        if code in existing_perm_codes:
            continue
        group = code.split(":", 1)[0] if ":" in code else "misc"
        db.add(
            Permission(
                code=code,
                name=PERMISSION_LABELS.get(code, code),
                group=group,
                description=None,
            )
        )
        added_permissions.append(code)
    if added_permissions:
        await db.flush()  # populate IDs so the binding step sees them

    # 2. Roles
    existing_role_codes = set((await db.execute(select(Role.code))).scalars().all())
    added_roles: list[str] = []
    for definition in ROLE_DEFINITIONS:
        code = definition["code"]
        if code in existing_role_codes:
            continue
        db.add(
            Role(
                code=code,
                name=definition["name"],
                description=definition.get("description"),
            )
        )
        added_roles.append(code)
    if added_roles:
        await db.flush()

    # 3. Bindings
    all_perms = list((await db.execute(select(Permission))).scalars().all())
    perm_by_code = {p.code: p for p in all_perms}

    added_bindings: list[tuple[str, str]] = []
    for definition in ROLE_DEFINITIONS:
        role = await get_role_by_code(db, definition["code"])
        if role is None:
            # We just inserted it; this only triggers on schema drift.
            continue
        wanted = definition["permissions"]
        target = (
            all_perms if wanted == "*" else [perm_by_code[c] for c in wanted if c in perm_by_code]
        )
        current_codes = {p.code for p in role.permissions}
        missing = [p for p in target if p.code not in current_codes]
        if missing:
            role.permissions = list(role.permissions) + missing
            added_bindings.extend((role.code, p.code) for p in missing)

    if added_permissions or added_roles or added_bindings:
        await db.commit()

    return {
        "added_permissions": added_permissions,
        "added_roles": added_roles,
        "added_bindings": added_bindings,
    }


# ---------------------------------------------------------------------------
# Convenience for tests / bootstrap
# ---------------------------------------------------------------------------


async def update_attributes(db: AsyncSession, instance: Any, **fields: Any) -> None:
    """Set arbitrary scalar attributes and commit. Tiny helper, mostly
    for bootstrap scripts and tests; avoid in routes (use the explicit
    update_* helpers above).
    """
    for k, v in fields.items():
        setattr(instance, k, v)
    await db.commit()
