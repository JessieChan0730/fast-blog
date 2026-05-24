"""Pydantic schemas for the media app."""

from __future__ import annotations

from pydantic import BaseModel


class MediaUploadRead(BaseModel):
    """Result of a self-service upload.

    `url` is the path the browser should request (e.g. `/static/uploads/...`);
    the host is whatever serves the API in the current environment — in dev
    the Vite proxy maps `/static` to the FastAPI server, in prod Nginx serves
    the same path directly.
    """

    url: str
    filename: str
    size_bytes: int
    mime_type: str | None = None
