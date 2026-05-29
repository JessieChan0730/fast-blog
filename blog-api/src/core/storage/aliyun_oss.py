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

    def __init__(self) -> None:
        try:
            import oss2
        except ImportError as exc:
            raise RuntimeError("oss2 is required when STORAGE_TYPE=aliyun") from exc

        auth = oss2.Auth(
            settings.ALIYUN_OSS_ACCESS_KEY_ID,
            settings.ALIYUN_OSS_ACCESS_KEY_SECRET,
        )
        self.bucket = oss2.Bucket(
            auth,
            _with_scheme(settings.ALIYUN_OSS_ENDPOINT),
            settings.ALIYUN_OSS_BUCKET,
        )
        self.domain = settings.ALIYUN_OSS_DOMAIN.rstrip("/")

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
