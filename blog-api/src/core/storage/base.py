"""Common storage adapter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StorageUploadResult:
    url: str
    path: str
    storage: str


class BaseStorage(ABC):
    storage_type: str

    @abstractmethod
    async def upload_file(
        self,
        content: bytes,
        path: str,
        *,
        content_type: str | None = None,
    ) -> StorageUploadResult:
        """Upload content and return its public URL."""

    @abstractmethod
    async def delete_file(self, path: str) -> None:
        """Delete an object by storage path."""
