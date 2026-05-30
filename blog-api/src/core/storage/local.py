"""Local StaticFiles-backed storage adapter."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

from src.core.config import settings
from src.core.storage.base import BaseStorage, StorageUploadResult


class LocalStorage(BaseStorage):
    storage_type = "local"

    def __init__(self, root: Path | None = None, base_url: str | None = None) -> None:
        self.root = self._resolve_root(root) if root is not None else self._static_root()
        self.root.mkdir(parents=True, exist_ok=True)
        self.base_url = (base_url or settings.STATIC_URL).rstrip("/")

    @staticmethod
    def _static_root() -> Path:
        root = Path(settings.STATIC_DIR)
        return LocalStorage._resolve_root(root)

    @staticmethod
    def _resolve_root(root: Path) -> Path:
        if not root.is_absolute():
            root = Path(__file__).resolve().parents[3] / root
        return root.resolve()

    def _target_path(self, path: str) -> tuple[Path, str]:
        pure_path = PurePosixPath(path)
        if pure_path.is_absolute() or ".." in pure_path.parts:
            raise ValueError("invalid storage path")

        normalized = pure_path.as_posix().lstrip("/")
        target = (self.root / Path(*pure_path.parts)).resolve()
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise ValueError("invalid storage path") from exc
        return target, normalized

    async def upload_file(
        self,
        content: bytes,
        path: str,
        *,
        content_type: str | None = None,
    ) -> StorageUploadResult:
        target, normalized = self._target_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)

        try:
            target.write_bytes(content)
        except Exception:
            target.unlink(missing_ok=True)
            raise

        return StorageUploadResult(
            url=f"{self.base_url}/{normalized}",
            path=normalized,
            storage=self.storage_type,
        )

    async def delete_file(self, path: str) -> None:
        target, _ = self._target_path(path)
        target.unlink(missing_ok=True)
