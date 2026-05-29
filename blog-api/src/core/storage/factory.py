"""Storage adapter factory."""

from __future__ import annotations

from functools import lru_cache

from src.core.config import settings
from src.core.storage.base import BaseStorage
from src.core.storage.local import LocalStorage


def _has_values(*values: str) -> bool:
    return all(value.strip() for value in values)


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
