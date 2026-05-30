"""Tencent COS storage adapter."""

from __future__ import annotations

from starlette.concurrency import run_in_threadpool

from src.core.config import settings
from src.core.storage.base import BaseStorage, StorageUploadResult


def _with_scheme(domain: str) -> str:
    if "://" in domain:
        return domain
    return f"https://{domain}"


class TencentCOSStorage(BaseStorage):
    storage_type = "tencent_cos"

    def __init__(
        self,
        *,
        secret_id: str | None = None,
        secret_key: str | None = None,
        region: str | None = None,
        bucket: str | None = None,
        domain: str | None = None,
    ) -> None:
        try:
            from qcloud_cos import CosConfig, CosS3Client
        except ImportError as exc:
            raise RuntimeError("cos-python-sdk-v5 is required when STORAGE_TYPE=cos") from exc

        config = CosConfig(
            Region=region or settings.TENCENT_COS_REGION,
            SecretId=secret_id or settings.TENCENT_COS_SECRET_ID,
            SecretKey=secret_key or settings.TENCENT_COS_SECRET_KEY,
        )
        self.client = CosS3Client(config)
        self.bucket = bucket or settings.TENCENT_COS_BUCKET
        self.domain = _with_scheme(domain or settings.TENCENT_COS_DOMAIN).rstrip("/")

    async def upload_file(
        self,
        content: bytes,
        path: str,
        *,
        content_type: str | None = None,
    ) -> StorageUploadResult:
        kwargs = {"ContentType": content_type} if content_type else {}
        await run_in_threadpool(
            lambda: self.client.put_object(
                Bucket=self.bucket,
                Body=content,
                Key=path,
                **kwargs,
            )
        )
        return StorageUploadResult(
            url=f"{self.domain}/{path}",
            path=path,
            storage=self.storage_type,
        )

    async def delete_file(self, path: str) -> None:
        await run_in_threadpool(
            lambda: self.client.delete_object(
                Bucket=self.bucket,
                Key=path,
            )
        )
