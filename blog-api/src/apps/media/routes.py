"""HTTP routes for the media app.

For now this only exposes a self-service `POST /upload` that writes the
file to `STATIC_DIR/uploads/<yyyy>/<mm>/<dd>/<uuid>.<ext>` and returns
the relative URL under `STATIC_URL`. The `Media` table is intentionally
left untouched — this is the minimal hook that lets the CMS upload an
avatar today. Once the image-host abstraction lands we'll start
recording rows here.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from src.apps.media.schemas import MediaUploadRead
from src.core.config import settings
from src.core.deps import CurrentUser
from src.core.schemas import ApiResponse, success

router = APIRouter()

# Image-only for now; widen when the image-host plugin lands.
_ALLOWED_MIME = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
_MAX_SIZE_BYTES = 5 * 1024 * 1024  # 5 MiB
_CHUNK = 1024 * 1024  # 1 MiB streaming chunk


def _static_root() -> Path:
    """Same anchoring logic as src/main.py uses for the StaticFiles mount."""
    root = Path(settings.STATIC_DIR)
    if not root.is_absolute():
        root = Path(__file__).resolve().parents[3] / root
    return root


@router.post(
    "/upload",
    response_model=ApiResponse[MediaUploadRead],
    status_code=status.HTTP_201_CREATED,
    summary="Upload a single image and return its public URL",
)
async def upload_file(
    _: CurrentUser,
    file: Annotated[UploadFile, File(...)],
) -> ApiResponse[MediaUploadRead]:
    mime = (file.content_type or "").lower()
    if mime not in _ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"unsupported file type: {mime or 'unknown'}",
        )

    # Pick extension: prefer the one declared via MIME so we don't trust the
    # client-supplied filename for the on-disk path.
    ext = _ALLOWED_MIME[mime]
    if file.filename:
        client_ext = Path(file.filename).suffix.lower()
        if client_ext in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
            ext = ".jpg" if client_ext == ".jpeg" else client_ext

    now = datetime.utcnow()
    rel_dir = Path("uploads") / f"{now.year:04d}" / f"{now.month:02d}" / f"{now.day:02d}"
    target_dir = _static_root() / rel_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    name = f"{uuid.uuid4().hex}{ext}"
    target_path = target_dir / name

    size_bytes = 0
    try:
        with target_path.open("wb") as fp:
            while True:
                chunk = await file.read(_CHUNK)
                if not chunk:
                    break
                size_bytes += len(chunk)
                if size_bytes > _MAX_SIZE_BYTES:
                    fp.close()
                    target_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"file exceeds {_MAX_SIZE_BYTES} bytes",
                    )
                fp.write(chunk)
    except HTTPException:
        raise
    except Exception:
        target_path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    # Build the public URL relative to STATIC_URL so it stays correct under
    # both the dev Vite proxy and the prod Nginx alias.
    url = f"{settings.STATIC_URL.rstrip('/')}/{rel_dir.as_posix()}/{name}"
    return success(
        MediaUploadRead(
            url=url,
            filename=name,
            size_bytes=size_bytes,
            mime_type=mime,
        )
    )
