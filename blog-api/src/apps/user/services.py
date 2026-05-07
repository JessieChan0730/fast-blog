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

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.user.models import Permission, Role, User
from src.core.constants import PERMISSION_LABELS, Permissions, Roles, UserStatus
from src.core.security import hash_password, verify_password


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


# ---------------------------------------------------------------------------
# User: read
# ---------------------------------------------------------------------------


def _user_query(*, include_deleted: bool = False):
    stmt = select(User).options(
        selectinload(User.roles).selectinload(Role.permissions)
    )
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


async def list_users(
    db: AsyncSession,
    *,
    page: int = 1,
    size: int = 20,
    keyword: str | None = None,
    include_deleted: bool = False,
) -> tuple[list[User], int]:
    """Returns (items, total). Filters on username/email/nickname when
    `keyword` is provided.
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
    stmt = select(Role).where(Role.id.in_(role_ids)).options(
        selectinload(Role.permissions)
    )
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
        existing = (
            await db.execute(select(User).where(User.email == email))
        ).scalar_one_or_none()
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
    email: str | None = None,
    nickname: str | None = None,
    avatar: str | None = None,
    status: str | None = None,
    is_super: bool | None = None,
) -> User:
    if email is not None and email != user.email:
        existing = (
            await db.execute(
                select(User).where(User.email == email, User.id != user.id)
            )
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
    user.deleted_at = datetime.now(timezone.utc)
    user.status = UserStatus.DISABLED
    await db.commit()


async def admin_reset_password(
    db: AsyncSession, user: User, new_password: str
) -> None:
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


async def assign_user_roles(
    db: AsyncSession, user: User, role_ids: list[int]
) -> User:
    user.roles = await _load_roles(db, role_ids)
    await db.commit()
    refreshed = await get_user_by_id(db, user.id)
    assert refreshed is not None
    return refreshed


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


async def authenticate(
    db: AsyncSession, *, username: str, password: str
) -> User:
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


async def record_login(
    db: AsyncSession, user: User, *, ip: str | None = None
) -> None:
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = ip
    user.failed_login_count = 0
    await db.commit()


# ---------------------------------------------------------------------------
# Permission check (used by deps.require_permission)
# ---------------------------------------------------------------------------


async def get_user_permission_codes(db: AsyncSession, user_id: int) -> set[str]:
    user = await get_user_by_id(db, user_id)
    if user is None:
        return set()
    return {p.code for r in user.roles for p in r.permissions}


async def check_user_permission(
    db: AsyncSession, *, user_id: int, permission_code: str
) -> bool:
    user = await get_user_by_id(db, user_id)
    if user is None or user.status != UserStatus.NORMAL:
        return False
    if user.is_super:
        return True
    return any(
        p.code == permission_code for r in user.roles for p in r.permissions
    )


# ---------------------------------------------------------------------------
# Role
# ---------------------------------------------------------------------------


async def get_role_by_id(db: AsyncSession, role_id: int) -> Role | None:
    stmt = (
        select(Role)
        .where(Role.id == role_id)
        .options(selectinload(Role.permissions))
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_role_by_code(db: AsyncSession, code: str) -> Role | None:
    stmt = (
        select(Role)
        .where(Role.code == code)
        .options(selectinload(Role.permissions))
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_roles(db: AsyncSession) -> list[Role]:
    stmt = (
        select(Role).order_by(Role.id.asc()).options(selectinload(Role.permissions))
    )
    return list((await db.execute(stmt)).scalars().all())


async def _load_permissions(
    db: AsyncSession, permission_ids: list[int]
) -> list[Permission]:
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


async def set_role_permissions(
    db: AsyncSession, role: Role, permission_ids: list[int]
) -> Role:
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


async def get_permission_by_id(
    db: AsyncSession, permission_id: int
) -> Permission | None:
    stmt = select(Permission).where(Permission.id == permission_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_permission_by_code(
    db: AsyncSession, code: str
) -> Permission | None:
    stmt = select(Permission).where(Permission.code == code)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_permissions(
    db: AsyncSession, *, group: str | None = None
) -> list[Permission]:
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
    await db.delete(perm)
    await db.commit()


# ---------------------------------------------------------------------------
# Permission sync (bootstrap helper)
# ---------------------------------------------------------------------------


async def sync_permissions(
    db: AsyncSession, *, auto_bind_admin: bool = True
) -> dict[str, list[str]]:
    """Idempotently align the `permission` table with the `Permissions`
    constant — the convention for adding new permissions over time.

    Workflow when a new feature lands:
        1. Add a code to `src.core.constants.Permissions`.
        2. (Optional) add a friendly label to `PERMISSION_LABELS`.
        3. Run this (or the `create_superuser` script) on each env.

    Behavior:
        - Any code present in the constant but missing from the DB is
          INSERTed. `name` defaults to `PERMISSION_LABELS[code]`, then
          to the code itself; `group` is taken from the part before
          `:`.
        - Never deletes — removing a permission is a destructive op
          that must go through an explicit migration so the change is
          reviewable and rollback-able.
        - When `auto_bind_admin=True` (default), the `admin` role is
          updated so it holds *every* permission currently in the DB.
          This matches the project convention (admin = full superset).
          If the admin role doesn't exist yet (very first deploy before
          the seed migration ran) this step is silently skipped.

    Returns a `{"added": [...], "bound_to_admin": [...]}` summary so
    callers can log what changed.
    """
    canonical = Permissions.all()

    existing_codes = set(
        (await db.execute(select(Permission.code))).scalars().all()
    )
    missing = [c for c in canonical if c not in existing_codes]

    added: list[str] = []
    for code in missing:
        group = code.split(":", 1)[0] if ":" in code else "misc"
        db.add(
            Permission(
                code=code,
                name=PERMISSION_LABELS.get(code, code),
                group=group,
                description=None,
            )
        )
        added.append(code)

    if added:
        await db.flush()  # populate IDs before we read them back below

    bound: list[str] = []
    if auto_bind_admin:
        admin = await get_role_by_code(db, Roles.ADMIN)
        if admin is not None:
            current_perm_codes = {p.code for p in admin.permissions}
            all_perms = list(
                (await db.execute(select(Permission))).scalars().all()
            )
            new_for_admin = [
                p for p in all_perms if p.code not in current_perm_codes
            ]
            if new_for_admin:
                admin.permissions = list(admin.permissions) + new_for_admin
                bound = [p.code for p in new_for_admin]

    if added or bound:
        await db.commit()

    return {"added": added, "bound_to_admin": bound}


# ---------------------------------------------------------------------------
# Convenience for tests / bootstrap
# ---------------------------------------------------------------------------


async def update_attributes(
    db: AsyncSession, instance: Any, **fields: Any
) -> None:
    """Set arbitrary scalar attributes and commit. Tiny helper, mostly
    for bootstrap scripts and tests; avoid in routes (use the explicit
    update_* helpers above).
    """
    for k, v in fields.items():
        setattr(instance, k, v)
    await db.commit()
