"""Restricted script runner for scheduled tasks."""

from __future__ import annotations

import ast
import asyncio
import contextlib
import io
import ipaddress
import json
import socket
import traceback
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

BLOCKED_NAMES = {
    "__import__",
    "breakpoint",
    "compile",
    "delattr",
    "dir",
    "eval",
    "exec",
    "exit",
    "getattr",
    "globals",
    "help",
    "input",
    "locals",
    "open",
    "quit",
    "setattr",
    "vars",
}
SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "print": print,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
}


@dataclass
class ScriptExecutionResult:
    result: Any | None
    stdout: str
    stderr: str


class ScriptValidationError(ValueError):
    pass


class ScriptLogger:
    def __init__(self, output: io.StringIO) -> None:
        self._output = output

    def info(self, message: object = "", *args: object) -> None:
        self._write("INFO", message, *args)

    def warning(self, message: object = "", *args: object) -> None:
        self._write("WARNING", message, *args)

    def error(self, message: object = "", *args: object) -> None:
        self._write("ERROR", message, *args)

    def _write(self, level: str, message: object, *args: object) -> None:
        text = str(message)
        if args:
            try:
                text = text % args
            except TypeError:
                text = " ".join([text, *(str(arg) for arg in args)])
        self._output.write(f"[{level}] {text}\n")


class SafeHttpClient:
    def __init__(self, timeout: float = 10.0) -> None:
        self._timeout = min(max(timeout, 1.0), 30.0)

    async def get(self, url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
        return await asyncio.to_thread(self._request, "GET", url, headers, None)

    async def post(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: Any | None = None,
    ) -> dict[str, Any]:
        body = None
        request_headers = dict(headers or {})
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            request_headers.setdefault("content-type", "application/json")
        return await asyncio.to_thread(self._request, "POST", url, request_headers, body)

    def _request(
        self,
        method: str,
        url: str,
        headers: dict[str, str] | None,
        body: bytes | None,
    ) -> dict[str, Any]:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError("only http and https URLs are allowed")
        if not parsed.hostname:
            raise ValueError("URL must include a hostname")
        _assert_public_hostname(parsed.hostname)

        request = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                raw = response.read(256 * 1024)
                content_type = response.headers.get("content-type", "")
                text = raw.decode("utf-8", errors="replace")
                parsed_body: Any = text
                if "application/json" in content_type:
                    parsed_body = json.loads(text)
                return {
                    "body": parsed_body,
                    "headers": dict(response.headers.items()),
                    "status_code": response.status,
                    "url": response.url,
                }
        except urllib.error.HTTPError as exc:
            return {
                "body": exc.read(64 * 1024).decode("utf-8", errors="replace"),
                "headers": dict(exc.headers.items()),
                "status_code": exc.code,
                "url": url,
            }


@dataclass
class ScriptContext:
    params: dict[str, Any]
    db: AsyncSession
    redis: Redis | None
    logger: ScriptLogger
    http_client: SafeHttpClient


def _assert_public_hostname(hostname: str) -> None:
    for result in socket.getaddrinfo(hostname, None):
        address = result[4][0]
        ip = ipaddress.ip_address(address)
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            raise ValueError("private or local network targets are not allowed")


def _validate_script(tree: ast.AST) -> None:
    has_run = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            raise ScriptValidationError("import statements are not allowed")
        if isinstance(node, ast.Name):
            if node.id in BLOCKED_NAMES or node.id.startswith("__"):
                raise ScriptValidationError(f"name is not allowed: {node.id}")
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("__") or "__" in node.attr:
                raise ScriptValidationError(f"attribute is not allowed: {node.attr}")
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "run":
            has_run = True

    if not has_run:
        raise ScriptValidationError("script must define async def run(ctx)")


def _json_safe(value: Any) -> Any:
    try:
        return json.loads(json.dumps(value))
    except TypeError:
        return json.loads(json.dumps(value, default=str))


async def run_script(
    code: str,
    *,
    params: dict[str, Any],
    db: AsyncSession,
    redis: Redis | None,
    timeout_seconds: int,
) -> ScriptExecutionResult:
    try:
        tree = ast.parse(code, mode="exec")
        _validate_script(tree)
    except SyntaxError as exc:
        raise ScriptValidationError(str(exc)) from exc

    compiled = compile(tree, "<scheduled-task>", "exec")
    namespace: dict[str, Any] = {"__builtins__": SAFE_BUILTINS}
    stdout = io.StringIO()
    stderr = io.StringIO()
    logger = ScriptLogger(stdout)

    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        exec(compiled, namespace, namespace)
        run_func = namespace.get("run")
        if not asyncio.iscoroutinefunction(run_func):
            raise ScriptValidationError("run must be an async function")
        ctx = ScriptContext(
            params=params,
            db=db,
            redis=redis,
            logger=logger,
            http_client=SafeHttpClient(),
        )
        result = await asyncio.wait_for(run_func(ctx), timeout=timeout_seconds)

    return ScriptExecutionResult(
        result=_json_safe(result),
        stdout=stdout.getvalue(),
        stderr=stderr.getvalue(),
    )


def format_script_exception(exc: BaseException) -> str:
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
