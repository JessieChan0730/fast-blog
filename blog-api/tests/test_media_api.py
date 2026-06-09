"""Tests for the media upload endpoint and storage selection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.media.services import MAX_IMAGE_SIZE_BYTES
from src.apps.site_config.models import SiteConfig
from src.apps.site_config.services import clear_site_config_cache
from src.apps.user import services as user_services
from src.apps.user.models import User
from src.core.config import settings
from src.core.security import create_access_token
from src.core.storage.base import BaseStorage, StorageUploadResult
from src.core.storage.factory import get_storage
from src.core.storage.local import LocalStorage

API = settings.APP_PREFIX


class RecordingStorage(BaseStorage):
    storage_type = "test-cloud"

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def upload_file(
        self,
        content: bytes,
        path: str,
        *,
        content_type: str | None = None,
    ) -> StorageUploadResult:
        self.calls.append(
            {
                "content": content,
                "content_type": content_type,
                "path": path,
            }
        )
        return StorageUploadResult(
            url=f"https://cdn.example.com/{path}",
            path=path,
            storage=self.storage_type,
        )

    async def delete_file(self, path: str) -> None:
        self.calls.append({"delete": path})


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


async def _make_user(db: AsyncSession) -> User:
    return await user_services.create_user(
        db,
        username="media-admin",
        password="admin-pass-123",
        is_super=True,
    )


async def test_upload_image_uses_local_storage_by_default(
    client: AsyncClient,
    db_session: AsyncSession,
    tmp_path: Path,
) -> None:
    user = await _make_user(db_session)
    clear_site_config_cache()
    db_session.add_all(
        [
            SiteConfig(
                config_key="storage.type",
                config_value="local",
                group="storage",
                label="Storage type",
            ),
            SiteConfig(
                config_key="storage.local.static_dir",
                config_value=str(tmp_path),
                group="storage_local",
                label="Local static directory",
            ),
            SiteConfig(
                config_key="storage.local.static_url",
                config_value="/static-test",
                group="storage_local",
                label="Local static URL",
            ),
        ]
    )
    await db_session.commit()

    response = await client.post(
        f"{API}/media/upload",
        headers=_auth(user),
        files={"file": ("avatar.png", b"png-bytes", "image/png")},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["url"].startswith("/static-test/uploads/")
    assert data["filename"].endswith(".png")
    assert data["size_bytes"] == len(b"png-bytes")
    assert data["mime_type"] == "image/png"

    stored = next(tmp_path.rglob(data["filename"]))
    assert stored.read_bytes() == b"png-bytes"


async def test_upload_image_rejects_unsupported_mime(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(db_session)

    response = await client.post(
        f"{API}/media/upload",
        headers=_auth(user),
        files={"file": ("note.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["err"] == "不支持的文件类型：text/plain"


async def test_upload_image_error_uses_english_accept_language(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(db_session)

    response = await client.post(
        f"{API}/media/upload",
        headers={**_auth(user), "Accept-Language": "en-US,en;q=0.9"},
        files={"file": ("note.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["err"] == "Unsupported file type: text/plain"


async def test_upload_image_enforces_size_limit(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(db_session)
    payload = b"x" * (MAX_IMAGE_SIZE_BYTES + 1)

    response = await client.post(
        f"{API}/media/upload",
        headers=_auth(user),
        files={"file": ("too-big.jpg", payload, "image/jpeg")},
    )

    assert response.status_code == 413
    assert str(MAX_IMAGE_SIZE_BYTES) in response.json()["err"]


async def test_upload_image_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        f"{API}/media/upload",
        files={"file": ("avatar.png", b"png-bytes", "image/png")},
    )

    assert response.status_code == 401


async def test_upload_image_can_return_cloud_storage_url(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    user = await _make_user(db_session)
    storage = RecordingStorage()
    monkeypatch.setattr(
        "src.apps.media.services.build_storage",
        lambda _: storage,
    )

    response = await client.post(
        f"{API}/media/upload",
        headers=_auth(user),
        files={"file": ("cover.webp", b"webp-bytes", "image/webp")},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["url"].startswith("https://cdn.example.com/uploads/")
    assert data["filename"].endswith(".webp")
    assert data["size_bytes"] == len(b"webp-bytes")
    assert storage.calls[0]["content"] == b"webp-bytes"
    assert storage.calls[0]["content_type"] == "image/webp"
    assert storage.calls[0]["path"].endswith(f"/{data['filename']}")


def test_storage_factory_falls_back_to_local_for_incomplete_cloud_config(
    tmp_path: Path,
) -> None:
    original = {
        "STATIC_DIR": settings.STATIC_DIR,
        "STATIC_URL": settings.STATIC_URL,
        "STORAGE_TYPE": settings.STORAGE_TYPE,
        "ALIYUN_OSS_ACCESS_KEY_ID": settings.ALIYUN_OSS_ACCESS_KEY_ID,
        "ALIYUN_OSS_ACCESS_KEY_SECRET": settings.ALIYUN_OSS_ACCESS_KEY_SECRET,
        "ALIYUN_OSS_BUCKET": settings.ALIYUN_OSS_BUCKET,
        "ALIYUN_OSS_ENDPOINT": settings.ALIYUN_OSS_ENDPOINT,
        "ALIYUN_OSS_DOMAIN": settings.ALIYUN_OSS_DOMAIN,
    }
    settings.STATIC_DIR = str(tmp_path)
    settings.STATIC_URL = "/static-test"
    settings.STORAGE_TYPE = "aliyun"
    settings.ALIYUN_OSS_ACCESS_KEY_ID = "id"
    settings.ALIYUN_OSS_ACCESS_KEY_SECRET = ""
    settings.ALIYUN_OSS_BUCKET = "bucket"
    settings.ALIYUN_OSS_ENDPOINT = "oss-cn-beijing.aliyuncs.com"
    settings.ALIYUN_OSS_DOMAIN = "https://cdn.example.com"
    get_storage.cache_clear()

    try:
        storage = get_storage()
    finally:
        for key, value in original.items():
            setattr(settings, key, value)
        get_storage.cache_clear()

    assert isinstance(storage, LocalStorage)
