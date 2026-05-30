"""Upload orchestration for media files."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.media.schemas import MediaUploadRead
from src.apps.site_config.services import get_dynamic_storage_config
from src.core.storage.base import BaseStorage
from src.core.storage.factory import build_storage, get_storage

ALLOWED_IMAGE_MIME = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
_CHUNK_SIZE = 1024 * 1024


class MediaUploadService:
    def __init__(
        self,
        storage: BaseStorage | None = None,
        *,
        db: AsyncSession | None = None,
    ) -> None:
        self.storage = storage
        self.db = db

    async def upload_image(self, file: UploadFile) -> MediaUploadRead:
        mime = (file.content_type or "").lower()
        if mime not in ALLOWED_IMAGE_MIME:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"unsupported file type: {mime or 'unknown'}",
            )

        path = self._build_path(self._extension_for(file, mime))
        try:
            content = await self._read_limited(file)
            storage = await self._get_storage()
            result = await storage.upload_file(content, path, content_type=mime)
        finally:
            await file.close()

        return MediaUploadRead(
            url=result.url,
            filename=Path(result.path).name,
            size_bytes=len(content),
            mime_type=mime,
        )

    @staticmethod
    async def _read_limited(file: UploadFile) -> bytes:
        chunks: list[bytes] = []
        size_bytes = 0
        while True:
            chunk = await file.read(_CHUNK_SIZE)
            if not chunk:
                break
            size_bytes += len(chunk)
            if size_bytes > MAX_IMAGE_SIZE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    detail=f"file exceeds {MAX_IMAGE_SIZE_BYTES} bytes",
                )
            chunks.append(chunk)
        return b"".join(chunks)

    @staticmethod
    def _extension_for(file: UploadFile, mime: str) -> str:
        ext = ALLOWED_IMAGE_MIME[mime]
        if file.filename:
            client_ext = Path(file.filename).suffix.lower()
            if client_ext in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
                ext = ".jpg" if client_ext == ".jpeg" else client_ext
        return ext

    @staticmethod
    def _build_path(ext: str) -> str:
        now = datetime.now(UTC)
        return f"uploads/{now.year:04d}/{now.month:02d}/{now.day:02d}/{uuid.uuid4().hex}{ext}"

    async def _get_storage(self) -> BaseStorage:
        if self.storage is not None:
            return self.storage
        if self.db is None:
            return get_storage()
        return build_storage(await get_dynamic_storage_config(self.db))
