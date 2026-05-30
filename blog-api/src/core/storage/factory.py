"""Storage adapter factory."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from src.apps.site_config.services import DynamicStorageConfig
from src.core.config import settings
from src.core.storage.base import BaseStorage
from src.core.storage.local import LocalStorage


def _has_values(*values: str) -> bool:
    return all(value.strip() for value in values)


def build_storage(config: DynamicStorageConfig) -> BaseStorage:
    storage_type = config.storage_type.strip().lower()

    if storage_type in {"aliyun", "aliyun_oss"} and _has_values(
        config.aliyun_access_key_id,
        config.aliyun_access_key_secret,
        config.aliyun_bucket,
        config.aliyun_endpoint,
        config.aliyun_domain,
    ):
        from src.core.storage.aliyun_oss import AliyunOSSStorage

        return AliyunOSSStorage(
            access_key_id=config.aliyun_access_key_id,
            access_key_secret=config.aliyun_access_key_secret,
            bucket=config.aliyun_bucket,
            endpoint=config.aliyun_endpoint,
            domain=config.aliyun_domain,
        )

    if storage_type in {"cos", "tencent_cos"} and _has_values(
        config.tencent_secret_id,
        config.tencent_secret_key,
        config.tencent_region,
        config.tencent_bucket,
        config.tencent_domain,
    ):
        from src.core.storage.tencent_cos import TencentCOSStorage

        return TencentCOSStorage(
            secret_id=config.tencent_secret_id,
            secret_key=config.tencent_secret_key,
            region=config.tencent_region,
            bucket=config.tencent_bucket,
            domain=config.tencent_domain,
        )

    return LocalStorage(root=Path(config.static_dir), base_url=config.static_url)


@lru_cache
def get_storage() -> BaseStorage:
    storage_type = settings.STORAGE_TYPE.strip().lower()

    if storage_type == "aliyun" and _has_values(
        settings.ALIYUN_OSS_ACCESS_KEY_ID,
        settings.ALIYUN_OSS_ACCESS_KEY_SECRET,
        settings.ALIYUN_OSS_BUCKET,
        settings.ALIYUN_OSS_ENDPOINT,
        settings.ALIYUN_OSS_DOMAIN,
    ):
        from src.core.storage.aliyun_oss import AliyunOSSStorage

        return AliyunOSSStorage()

    if storage_type in {"cos", "tencent_cos"} and _has_values(
        settings.TENCENT_COS_SECRET_ID,
        settings.TENCENT_COS_SECRET_KEY,
        settings.TENCENT_COS_REGION,
        settings.TENCENT_COS_BUCKET,
        settings.TENCENT_COS_DOMAIN,
    ):
        from src.core.storage.tencent_cos import TencentCOSStorage

        return TencentCOSStorage()

    return LocalStorage()
