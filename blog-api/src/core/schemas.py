"""Shared API response schemas."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel

from src.core.i18n import t


# code and message enum
class ApiStatus(Enum):
    SUCCESS = (200, "请求成功")
    ERROR = (1, "error")

    @property
    def code(self) -> int:
        return self.value[0]

    @property
    def msg(self) -> str:
        return self.value[1]

    @property
    def message(self) -> str:
        return self.msg


class ApiResponse[T](BaseModel):
    code: int = ApiStatus.SUCCESS.code
    msg: str = ApiStatus.SUCCESS.msg
    data: T | None = None


class PageData[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int


def _response[T](
    status: ApiStatus,
    data: T | None = None,
    msg: str | None = None,
    message: str | None = None,
) -> ApiResponse[T]:
    return ApiResponse(
        code=status.code,
        msg=t(msg or message or status.msg),
        data=data,
    )


def success[T](
    data: T | None = None,
    msg: str | None = None,
    message: str | None = None,
) -> ApiResponse[T]:
    return _response(ApiStatus.SUCCESS, data=data, msg=msg, message=message)


def fail[T](
    status: ApiStatus = ApiStatus.ERROR,
    msg: str | None = None,
    message: str | None = None,
    data: T | None = None,
) -> ApiResponse[T]:
    return _response(status, data=data, msg=msg, message=message)


def ok_response[T](
    data: T,
    msg: str | None = None,
    message: str | None = None,
) -> ApiResponse[T]:
    return success(data, msg=msg, message=message)
