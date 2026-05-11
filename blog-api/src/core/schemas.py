"""Shared API response schemas."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


# code 和 message 的枚举
class ApiStatus(Enum):
    SUCCESS = (0, "success")
    ERROR = (1, "error")

    @property
    def code(self) -> int:
        return self.value[0]

    @property
    def message(self) -> str:
        return self.value[1]


class ApiResponse[T](BaseModel):
    code: int = ApiStatus.SUCCESS.code
    message: str = ApiStatus.SUCCESS.message
    data: T | None = None


class PageData[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int


def _response[T](
    status: ApiStatus,
    data: T | None = None,
    message: str | None = None,
) -> ApiResponse[T]:
    return ApiResponse(
        code=status.code,
        message=message or status.message,
        data=data,
    )


def success[T](data: T | None = None, message: str | None = None) -> ApiResponse[T]:
    return _response(ApiStatus.SUCCESS, data=data, message=message)


def fail[T](
    status: ApiStatus = ApiStatus.ERROR,
    message: str | None = None,
    data: T | None = None,
) -> ApiResponse[T]:
    return _response(status, data=data, message=message)


def ok_response[T](data: T, message: str | None = None) -> ApiResponse[T]:
    return success(data, message=message)
