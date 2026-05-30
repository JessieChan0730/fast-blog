"""Aliyun OSS storage adapter."""

from __future__ import annotations

from starlette.concurrency import run_in_threadpool

from src.core.config import settings
from src.core.storage.base import BaseStorage, StorageUploadResult


def _with_scheme(endpoint: str) -> str:
    if "://" in endpoint:
        return endpoint
    return f"https://{endpoint}"


class AliyunOSSStorage(BaseStorage):
    storage_type = "aliyun"

    def __init__(
        self,
        *,
        access_key_id: str | None = None,
        access_key_secret: str | None = None,
        bucket: str | None = None,
        endpoint: str | None = None,
        domain: str | None = None,
    ) -> None:
        try:
            import oss2
        except ImportError as exc:
            raise RuntimeError("oss2 is required when STORAGE_TYPE=aliyun") from exc

        auth = oss2.Auth(
            access_key_id or settings.ALIYUN_OSS_ACCESS_KEY_ID,
            access_key_secret or settings.ALIYUN_OSS_ACCESS_KEY_SECRET,
        )
        self.bucket = oss2.Bucket(
            auth,
            _with_scheme(endpoint or settings.ALIYUN_OSS_ENDPOINT),
            bucket or settings.ALIYUN_OSS_BUCKET,
        )
        self.domain = _with_scheme(domain or settings.ALIYUN_OSS_DOMAIN).rstrip("/")

    async def upload_file(
        self,
        content: bytes,
        path: str,
        *,
        content_type: str | None = None,
    ) -> StorageUploadResult:
        headers = {"Content-Type": content_type} if content_type else None
        await run_in_threadpool(lambda: self.bucket.put_object(path, content, headers=headers))
        return StorageUploadResult(
            url=f"{self.domain}/{path}",
            path=path,
            storage=self.storage_type,
        )

    async def delete_file(self, path: str) -> None:
        await run_in_threadpool(lambda: self.bucket.delete_object(path))
