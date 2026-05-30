"""Business logic for site-config APIs and dynamic runtime settings."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.site_config.models import SiteConfig
from src.apps.site_config.schemas import (
    PublicSiteConfigRead,
    SiteConfigBatchUpdate,
    SiteConfigItemRead,
)
from src.core.config import settings
from src.core.constants import ConfigValueType

COPYRIGHT_TEXT_KEY = "site.copyright_text"
ICP_RECORD_KEY = "site.icp_record"
PUBLIC_SITE_CONFIG_KEYS = (COPYRIGHT_TEXT_KEY, ICP_RECORD_KEY)

STORAGE_TYPE_KEY = "storage.type"
STORAGE_LOCAL_STATIC_DIR_KEY = "storage.local.static_dir"
STORAGE_LOCAL_STATIC_URL_KEY = "storage.local.static_url"
STORAGE_TENCENT_SECRET_ID_KEY = "storage.tencent_cos.secret_id"
STORAGE_TENCENT_SECRET_KEY_KEY = "storage.tencent_cos.secret_key"
STORAGE_TENCENT_REGION_KEY = "storage.tencent_cos.region"
STORAGE_TENCENT_BUCKET_KEY = "storage.tencent_cos.bucket"
STORAGE_TENCENT_DOMAIN_KEY = "storage.tencent_cos.domain"
STORAGE_ALIYUN_ACCESS_KEY_ID_KEY = "storage.aliyun_oss.access_key_id"
STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY = "storage.aliyun_oss.access_key_secret"
STORAGE_ALIYUN_BUCKET_KEY = "storage.aliyun_oss.bucket"
STORAGE_ALIYUN_ENDPOINT_KEY = "storage.aliyun_oss.endpoint"
STORAGE_ALIYUN_DOMAIN_KEY = "storage.aliyun_oss.domain"

ENCRYPTED_PREFIX = "enc:v1:"
FERNET_SECRET_PREFIX = "f:"
FALLBACK_SECRET_PREFIX = "h:"
SECRET_MASK = "******"
_DEFAULT_STORAGE_TYPE = "local"
_ALLOWED_STORAGE_TYPES = {"local", "tencent_cos", "aliyun_oss"}


@dataclass(frozen=True)
class ConfigDefinition:
    key: str
    value_type: str
    group: str
    label: str
    description: str
    default: str = ""
    is_secret: bool = False
    sort: int = 0
    env_name: str | None = None


@dataclass(frozen=True)
class DynamicStorageConfig:
    storage_type: str
    static_dir: str
    static_url: str
    aliyun_access_key_id: str
    aliyun_access_key_secret: str
    aliyun_bucket: str
    aliyun_endpoint: str
    aliyun_domain: str
    tencent_secret_id: str
    tencent_secret_key: str
    tencent_region: str
    tencent_bucket: str
    tencent_domain: str


SITE_CONFIG_DEFINITIONS: tuple[ConfigDefinition, ...] = (
    ConfigDefinition(
        key=COPYRIGHT_TEXT_KEY,
        value_type=ConfigValueType.STRING,
        group="general",
        label="版权信息",
        description="展示在公开站点页脚的版权文案。",
        env_name="SITE_COPYRIGHT_TEXT",
        sort=10,
    ),
    ConfigDefinition(
        key=ICP_RECORD_KEY,
        value_type=ConfigValueType.STRING,
        group="general",
        label="备案信息",
        description="展示在公开站点页脚的 ICP 备案号。",
        env_name="SITE_ICP_RECORD",
        sort=20,
    ),
    ConfigDefinition(
        key=STORAGE_TYPE_KEY,
        value_type=ConfigValueType.STRING,
        group="storage",
        label="图片存储方式",
        description="图片上传使用的存储后端：本地、腾讯 COS 或阿里云 OSS。",
        default=_DEFAULT_STORAGE_TYPE,
        env_name="STORAGE_TYPE",
        sort=100,
    ),
    ConfigDefinition(
        key=STORAGE_LOCAL_STATIC_DIR_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_local",
        label="本地静态文件目录",
        description="本地上传文件保存到服务器文件系统中的目录。",
        env_name="STATIC_DIR",
        sort=200,
    ),
    ConfigDefinition(
        key=STORAGE_LOCAL_STATIC_URL_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_local",
        label="本地静态访问地址",
        description="本地上传文件对外访问时使用的 URL 前缀。",
        env_name="STATIC_URL",
        sort=210,
    ),
    ConfigDefinition(
        key=STORAGE_TENCENT_SECRET_ID_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_tencent_cos",
        label="腾讯 COS SecretId",
        description="腾讯云 COS API 访问密钥 ID。",
        env_name="TENCENT_COS_SECRET_ID",
        is_secret=True,
        sort=300,
    ),
    ConfigDefinition(
        key=STORAGE_TENCENT_SECRET_KEY_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_tencent_cos",
        label="腾讯 COS SecretKey",
        description="腾讯云 COS API 访问密钥 SecretKey。",
        env_name="TENCENT_COS_SECRET_KEY",
        is_secret=True,
        sort=310,
    ),
    ConfigDefinition(
        key=STORAGE_TENCENT_REGION_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_tencent_cos",
        label="腾讯 COS 地域",
        description="腾讯云 COS Bucket 所在地域。",
        env_name="TENCENT_COS_REGION",
        sort=320,
    ),
    ConfigDefinition(
        key=STORAGE_TENCENT_BUCKET_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_tencent_cos",
        label="腾讯 COS Bucket",
        description="腾讯云 COS Bucket 名称。",
        env_name="TENCENT_COS_BUCKET",
        sort=330,
    ),
    ConfigDefinition(
        key=STORAGE_TENCENT_DOMAIN_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_tencent_cos",
        label="腾讯 COS 访问域名",
        description="腾讯云 COS 或 CDN 对外访问域名。",
        env_name="TENCENT_COS_DOMAIN",
        sort=340,
    ),
    ConfigDefinition(
        key=STORAGE_ALIYUN_ACCESS_KEY_ID_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_aliyun_oss",
        label="阿里云 OSS AccessKeyId",
        description="阿里云 OSS API 访问密钥 ID。",
        env_name="ALIYUN_OSS_ACCESS_KEY_ID",
        is_secret=True,
        sort=400,
    ),
    ConfigDefinition(
        key=STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_aliyun_oss",
        label="阿里云 OSS AccessKeySecret",
        description="阿里云 OSS API 访问密钥 Secret。",
        env_name="ALIYUN_OSS_ACCESS_KEY_SECRET",
        is_secret=True,
        sort=410,
    ),
    ConfigDefinition(
        key=STORAGE_ALIYUN_BUCKET_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_aliyun_oss",
        label="阿里云 OSS Bucket",
        description="阿里云 OSS Bucket 名称。",
        env_name="ALIYUN_OSS_BUCKET",
        sort=420,
    ),
    ConfigDefinition(
        key=STORAGE_ALIYUN_ENDPOINT_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_aliyun_oss",
        label="阿里云 OSS Endpoint",
        description="阿里云 OSS Endpoint，可填写带或不带 https:// 的地址。",
        env_name="ALIYUN_OSS_ENDPOINT",
        sort=430,
    ),
    ConfigDefinition(
        key=STORAGE_ALIYUN_DOMAIN_KEY,
        value_type=ConfigValueType.STRING,
        group="storage_aliyun_oss",
        label="阿里云 OSS 访问域名",
        description="阿里云 OSS 或 CDN 对外访问域名。",
        env_name="ALIYUN_OSS_DOMAIN",
        sort=440,
    ),
)

_DEFINITION_BY_KEY = {definition.key: definition for definition in SITE_CONFIG_DEFINITIONS}
_CONFIG_CACHE: dict[str, tuple[float, dict[str, str | None]]] = {}


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _setting_value(name: str | None) -> str:
    if name is None:
        return ""
    return str(getattr(settings, name, "") or "")


def _default_value(definition: ConfigDefinition) -> str:
    value = _setting_value(definition.env_name)
    return value if value != "" else definition.default


def _secret_key_material() -> bytes:
    secret = _clean(settings.SITE_CONFIG_SECRET_KEY) or _clean(settings.JWT_SECRET_KEY)
    if not secret or secret == "change-me-in-production":
        if settings.APP_ENV == "prod":
            raise RuntimeError("SITE_CONFIG_SECRET_KEY must be set in production")
        secret = "test-only-site-config-secret"
    return hashlib.sha256(secret.encode("utf-8")).digest()


def _encrypt_with_fernet(value: str) -> str:
    from cryptography.fernet import Fernet

    key = base64.urlsafe_b64encode(_secret_key_material())
    return Fernet(key).encrypt(value.encode("utf-8")).decode("ascii")


def _decrypt_with_fernet(token: str) -> str:
    from cryptography.fernet import Fernet

    key = base64.urlsafe_b64encode(_secret_key_material())
    return Fernet(key).decrypt(token.encode("ascii")).decode("utf-8")


def _derive_key(label: bytes) -> bytes:
    return hmac.new(_secret_key_material(), label, hashlib.sha256).digest()


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    blocks: list[bytes] = []
    counter = 0
    while sum(len(block) for block in blocks) < length:
        counter += 1
        blocks.append(hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest())
    return b"".join(blocks)[:length]


def _xor(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right, strict=True))


def _encrypt_with_fallback(value: str) -> str:
    plaintext = value.encode("utf-8")
    nonce = os.urandom(16)
    enc_key = _derive_key(b"site-config:enc:v1")
    mac_key = _derive_key(b"site-config:mac:v1")
    ciphertext = _xor(plaintext, _keystream(enc_key, nonce, len(plaintext)))
    tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + ciphertext + tag).decode("ascii")


def _decrypt_with_fallback(token: str) -> str:
    try:
        payload = base64.urlsafe_b64decode(token.encode("ascii"))
        nonce = payload[:16]
        tag = payload[-32:]
        ciphertext = payload[16:-32]
        mac_key = _derive_key(b"site-config:mac:v1")
        expected_tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected_tag):
            raise ValueError("invalid site config secret tag")
        enc_key = _derive_key(b"site-config:enc:v1")
        return _xor(ciphertext, _keystream(enc_key, nonce, len(ciphertext))).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise RuntimeError("Failed to decrypt site config secret") from exc


def _encrypt_secret(value: str) -> str:
    try:
        return f"{ENCRYPTED_PREFIX}{FERNET_SECRET_PREFIX}{_encrypt_with_fernet(value)}"
    except ImportError:
        return f"{ENCRYPTED_PREFIX}{FALLBACK_SECRET_PREFIX}{_encrypt_with_fallback(value)}"


def _decrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    if not value.startswith(ENCRYPTED_PREFIX):
        return value
    token = value.removeprefix(ENCRYPTED_PREFIX)

    if token.startswith(FERNET_SECRET_PREFIX):
        try:
            return _decrypt_with_fernet(token.removeprefix(FERNET_SECRET_PREFIX))
        except ImportError as exc:
            raise RuntimeError("cryptography.fernet is required for this secret") from exc
    if token.startswith(FALLBACK_SECRET_PREFIX):
        return _decrypt_with_fallback(token.removeprefix(FALLBACK_SECRET_PREFIX))

    return _decrypt_with_fallback(token)


def _public_config_value(row: SiteConfig) -> str | None:
    if row.is_secret:
        return SECRET_MASK if row.config_value else None
    return row.config_value


def _business_config_value(row: SiteConfig) -> str | None:
    if row.is_secret:
        return _decrypt_secret(row.config_value)
    return row.config_value


def _to_read(row: SiteConfig) -> SiteConfigItemRead:
    return SiteConfigItemRead(
        config_key=row.config_key,
        config_value=_public_config_value(row),
        value_type=row.value_type,
        group=row.group,
        label=row.label,
        description=row.description,
        is_secret=row.is_secret,
        has_value=bool(row.config_value),
        sort=row.sort,
        updated_at=row.updated_at,
    )


def clear_site_config_cache() -> None:
    _CONFIG_CACHE.clear()


def _cache_get(cache_key: str) -> dict[str, str | None] | None:
    cached = _CONFIG_CACHE.get(cache_key)
    if cached is None:
        return None
    expires_at, values = cached
    if time.monotonic() >= expires_at:
        _CONFIG_CACHE.pop(cache_key, None)
        return None
    return values


def _cache_set(cache_key: str, values: dict[str, str | None]) -> None:
    ttl = max(settings.SITE_CONFIG_CACHE_TTL_SECONDS, 0)
    if ttl <= 0:
        return
    _CONFIG_CACHE[cache_key] = (time.monotonic() + ttl, values)


async def get_config_values(
    db: AsyncSession,
    keys: Iterable[str],
    *,
    cache_key: str | None = None,
) -> dict[str, str | None]:
    key_list = list(dict.fromkeys(keys))
    if not key_list:
        return {}

    if cache_key and (cached := _cache_get(cache_key)) is not None:
        return cached

    rows = (
        await db.execute(select(SiteConfig).where(SiteConfig.config_key.in_(key_list)))
    ).scalars()
    values = {row.config_key: _business_config_value(row) for row in rows}
    for key in key_list:
        definition = _DEFINITION_BY_KEY.get(key)
        if key not in values and definition is not None:
            values[key] = _default_value(definition) or None

    if cache_key:
        _cache_set(cache_key, values)
    return values


async def get_public_site_config(db: AsyncSession) -> PublicSiteConfigRead:
    values = await get_config_values(
        db,
        PUBLIC_SITE_CONFIG_KEYS,
        cache_key="public",
    )
    return PublicSiteConfigRead(
        copyright_text=values.get(COPYRIGHT_TEXT_KEY),
        icp_record=values.get(ICP_RECORD_KEY),
    )


async def list_site_configs(db: AsyncSession) -> list[SiteConfigItemRead]:
    stmt = select(SiteConfig).order_by(SiteConfig.sort, SiteConfig.config_key)
    rows = list((await db.execute(stmt)).scalars().all())
    by_key = {row.config_key: row for row in rows}

    for definition in SITE_CONFIG_DEFINITIONS:
        if definition.key in by_key:
            continue
        row = SiteConfig(
            config_key=definition.key,
            config_value=None,
            value_type=definition.value_type,
            group=definition.group,
            label=definition.label,
            description=definition.description,
            is_secret=definition.is_secret,
            sort=definition.sort,
        )
        by_key[definition.key] = row
        rows.append(row)

    return [_to_read(row) for row in sorted(rows, key=lambda item: (item.sort, item.config_key))]


async def ensure_default_site_configs(db: AsyncSession) -> list[str]:
    existing = {
        row.config_key: row
        for row in (
            await db.execute(
                select(SiteConfig).where(
                    SiteConfig.config_key.in_(
                        [definition.key for definition in SITE_CONFIG_DEFINITIONS]
                    )
                )
            )
        ).scalars()
    }

    added: list[str] = []
    for definition in SITE_CONFIG_DEFINITIONS:
        if definition.key in existing:
            row = existing[definition.key]
            row.value_type = definition.value_type
            row.group = definition.group
            row.label = definition.label
            row.description = definition.description
            row.is_secret = definition.is_secret
            row.sort = definition.sort
            continue

        value = _clean(_default_value(definition))
        config_value = _encrypt_secret(value) if definition.is_secret and value else value
        db.add(
            SiteConfig(
                config_key=definition.key,
                config_value=config_value,
                value_type=definition.value_type,
                group=definition.group,
                label=definition.label,
                description=definition.description,
                is_secret=definition.is_secret,
                sort=definition.sort,
            )
        )
        added.append(definition.key)

    await db.commit()
    clear_site_config_cache()
    return added


def _validate_config_value(key: str, value: str | None) -> str | None:
    value = _clean(value)
    if key == STORAGE_TYPE_KEY:
        storage_type = (value or _DEFAULT_STORAGE_TYPE).lower()
        if storage_type not in _ALLOWED_STORAGE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"unsupported storage type: {storage_type}",
            )
        return storage_type
    return value


async def update_site_configs(
    db: AsyncSession,
    payload: SiteConfigBatchUpdate,
) -> list[SiteConfigItemRead]:
    if not payload.items:
        return await list_site_configs(db)

    unknown = [
        item.config_key for item in payload.items if item.config_key not in _DEFINITION_BY_KEY
    ]
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"unknown site config key(s): {', '.join(unknown)}",
        )

    keys = [item.config_key for item in payload.items]
    rows = {
        row.config_key: row
        for row in (
            await db.execute(select(SiteConfig).where(SiteConfig.config_key.in_(keys)))
        ).scalars()
    }

    for item in payload.items:
        definition = _DEFINITION_BY_KEY[item.config_key]
        row = rows.get(item.config_key)
        if row is None:
            row = SiteConfig(
                config_key=definition.key,
                config_value=None,
                value_type=definition.value_type,
                group=definition.group,
                label=definition.label,
                description=definition.description,
                is_secret=definition.is_secret,
                sort=definition.sort,
            )
            db.add(row)
            rows[item.config_key] = row

        row.value_type = definition.value_type
        row.group = definition.group
        row.label = definition.label
        row.description = definition.description
        row.is_secret = definition.is_secret
        row.sort = definition.sort

        if definition.is_secret:
            if item.clear_secret:
                row.config_value = None
                continue
            value = _clean(item.config_value)
            if value is None or value == SECRET_MASK:
                continue
            row.config_value = _encrypt_secret(value)
            continue

        row.config_value = _validate_config_value(item.config_key, item.config_value)

    await db.commit()
    clear_site_config_cache()
    return await list_site_configs(db)


def _value(values: dict[str, str | None], key: str, default: str = "") -> str:
    return _clean(values.get(key)) or default


async def get_dynamic_storage_config(db: AsyncSession) -> DynamicStorageConfig:
    values = await get_config_values(
        db,
        (
            STORAGE_TYPE_KEY,
            STORAGE_LOCAL_STATIC_DIR_KEY,
            STORAGE_LOCAL_STATIC_URL_KEY,
            STORAGE_ALIYUN_ACCESS_KEY_ID_KEY,
            STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY,
            STORAGE_ALIYUN_BUCKET_KEY,
            STORAGE_ALIYUN_ENDPOINT_KEY,
            STORAGE_ALIYUN_DOMAIN_KEY,
            STORAGE_TENCENT_SECRET_ID_KEY,
            STORAGE_TENCENT_SECRET_KEY_KEY,
            STORAGE_TENCENT_REGION_KEY,
            STORAGE_TENCENT_BUCKET_KEY,
            STORAGE_TENCENT_DOMAIN_KEY,
        ),
        cache_key="storage",
    )
    storage_type = _value(values, STORAGE_TYPE_KEY, settings.STORAGE_TYPE).lower()
    if storage_type == "cos":
        storage_type = "tencent_cos"
    if storage_type == "aliyun":
        storage_type = "aliyun_oss"
    if storage_type not in _ALLOWED_STORAGE_TYPES:
        storage_type = _DEFAULT_STORAGE_TYPE

    return DynamicStorageConfig(
        storage_type=storage_type,
        static_dir=_value(values, STORAGE_LOCAL_STATIC_DIR_KEY, settings.STATIC_DIR),
        static_url=_value(values, STORAGE_LOCAL_STATIC_URL_KEY, settings.STATIC_URL),
        aliyun_access_key_id=_value(
            values,
            STORAGE_ALIYUN_ACCESS_KEY_ID_KEY,
            settings.ALIYUN_OSS_ACCESS_KEY_ID,
        ),
        aliyun_access_key_secret=_value(
            values,
            STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY,
            settings.ALIYUN_OSS_ACCESS_KEY_SECRET,
        ),
        aliyun_bucket=_value(values, STORAGE_ALIYUN_BUCKET_KEY, settings.ALIYUN_OSS_BUCKET),
        aliyun_endpoint=_value(values, STORAGE_ALIYUN_ENDPOINT_KEY, settings.ALIYUN_OSS_ENDPOINT),
        aliyun_domain=_value(values, STORAGE_ALIYUN_DOMAIN_KEY, settings.ALIYUN_OSS_DOMAIN),
        tencent_secret_id=_value(
            values,
            STORAGE_TENCENT_SECRET_ID_KEY,
            settings.TENCENT_COS_SECRET_ID,
        ),
        tencent_secret_key=_value(
            values,
            STORAGE_TENCENT_SECRET_KEY_KEY,
            settings.TENCENT_COS_SECRET_KEY,
        ),
        tencent_region=_value(values, STORAGE_TENCENT_REGION_KEY, settings.TENCENT_COS_REGION),
        tencent_bucket=_value(values, STORAGE_TENCENT_BUCKET_KEY, settings.TENCENT_COS_BUCKET),
        tencent_domain=_value(values, STORAGE_TENCENT_DOMAIN_KEY, settings.TENCENT_COS_DOMAIN),
    )


def config_to_plain_dict(config: DynamicStorageConfig) -> dict[str, Any]:
    return {
        "storage_type": config.storage_type,
        "static_dir": config.static_dir,
        "static_url": config.static_url,
        "aliyun_access_key_id": config.aliyun_access_key_id,
        "aliyun_access_key_secret": config.aliyun_access_key_secret,
        "aliyun_bucket": config.aliyun_bucket,
        "aliyun_endpoint": config.aliyun_endpoint,
        "aliyun_domain": config.aliyun_domain,
        "tencent_secret_id": config.tencent_secret_id,
        "tencent_secret_key": config.tencent_secret_key,
        "tencent_region": config.tencent_region,
        "tencent_bucket": config.tencent_bucket,
        "tencent_domain": config.tencent_domain,
    }
