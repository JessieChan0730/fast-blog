"""Request-scoped API message translation helpers."""

from __future__ import annotations

import re
from contextvars import ContextVar, Token
from typing import Any

try:
    from babel.core import Locale, UnknownLocaleError
except ModuleNotFoundError:  # pragma: no cover - Babel is a declared runtime dependency.
    Locale = None  # type: ignore[assignment]

    class UnknownLocaleError(ValueError):
        pass


DEFAULT_LOCALE = "zh-CN"
DEFAULT_EMAIL_LOCALE = "en-US"
SUPPORTED_LOCALES = ("zh-CN", "en-US")

_current_locale: ContextVar[str] = ContextVar("current_locale", default=DEFAULT_LOCALE)
_current_email_locale: ContextVar[str] = ContextVar(
    "current_email_locale", default=DEFAULT_EMAIL_LOCALE
)

_EN_TRANSLATIONS: dict[str, str] = {
    "请求成功": "Request successful",
    "error": "Error",
    "Could not validate credentials": "Could not validate credentials",
    "Account is disabled": "Account is disabled",
    "Permission denied": "Permission denied",
    "Data already exists": "Data already exists",
    "Related data does not exist": "Related data does not exist",
    "Data constraint conflict; please check your input": (
        "Data constraint conflict; please check your input"
    ),
    "Database operation failed; please try again later": (
        "Database operation failed; please try again later"
    ),
    "Internal server error": "Internal server error",
    "Blog not found": "Blog not found",
    "Category not found": "Category not found",
    "Tag not found": "Tag not found",
    "Photo not found": "Photo not found",
    "Comment not found": "Comment not found",
    "Parent comment not found": "Parent comment not found",
    "CMS menu not found": "CMS menu not found",
    "User not found": "User not found",
    "Role not found": "Role not found",
    "Permission not found": "Permission not found",
    "Friend link not found": "Friend link not found",
    "Profile not configured": "Profile not configured",
    "Notification not found": "Notification not found",
    "Redis key not found": "Redis key not found",
    "Scheduled task not found": "Scheduled task not found",
    "Operation log not found": "Operation log not found",
    "Exception log not found": "Exception log not found",
    "Visitor log not found": "Visitor log not found",
    "Login log not found": "Login log not found",
    "Invalid refresh token": "Invalid refresh token",
    "User unavailable": "User unavailable",
    "invalid or expired code": "Invalid or expired code",
    "Cannot delete your own account": "Cannot delete your own account",
    "Comments are disabled for this post": "Comments are disabled for this post",
    "Parent comment does not belong to this post": "Parent comment does not belong to this post",
    "Parent comment is not available": "Parent comment is not available",
    "Cannot reply to a rejected or spam comment": ("Cannot reply to a rejected or spam comment"),
    "Category name must not be empty": "Category name must not be empty",
    "Tag name must not be empty": "Tag name must not be empty",
    "Blog title must not be empty": "Blog title must not be empty",
    "Blog content must not be empty": "Blog content must not be empty",
    "Photo title must not be empty": "Photo title must not be empty",
    "image_url must not be empty": "image_url must not be empty",
    "Invalid slug": "Invalid slug",
    "Category is referenced by existing content": "Category is referenced by existing content",
    "Tag is referenced by existing content": "Tag is referenced by existing content",
    "reject_reason is required when rejecting a friend link": (
        "reject_reason is required when rejecting a friend link"
    ),
    "invalid username or password": "Invalid username or password",
    "account is disabled": "Account is disabled",
    "account is temporarily locked": "Account is temporarily locked",
    "old password is incorrect": "Old password is incorrect",
    "No matching super-admin user was found": "No matching super-admin user was found",
    "This super-admin account has no email configured": (
        "This super-admin account has no email configured"
    ),
    "No matching normal user was found": "No matching normal user was found",
    "invalid or expired reset token": "Invalid or expired reset token",
    "cannot demote or disable the last active super-admin": (
        "Cannot demote or disable the last active super-admin"
    ),
    "cannot delete the last active super-admin": "Cannot delete the last active super-admin",
    "previous run is still active": "Previous run is still active",
    "length must be positive": "Length must be positive",
    "username is required": "Username is required",
    "URL must be a valid http or https URL": "URL must be a valid http or https URL",
    "empty cron field segment": "Empty cron field segment",
    "cron field has no values": "Cron field has no values",
    "cron expression must contain exactly 5 fields": (
        "Cron expression must contain exactly 5 fields"
    ),
    "cron expression has no matching time in the next 366 days": (
        "Cron expression has no matching time in the next 366 days"
    ),
    "only http and https URLs are allowed": "Only http and https URLs are allowed",
    "URL must include a hostname": "URL must include a hostname",
    "private or local network targets are not allowed": (
        "Private or local network targets are not allowed"
    ),
}

_ZH_TRANSLATIONS: dict[str, str] = {
    "请求成功": "请求成功",
    "error": "错误",
    "Could not validate credentials": "无法验证凭据",
    "Account is disabled": "账号已被禁用",
    "Permission denied": "权限不足",
    "Data already exists": "数据已存在",
    "Related data does not exist": "关联数据不存在",
    "Data constraint conflict; please check your input": "数据约束冲突，请检查输入",
    "Database operation failed; please try again later": "数据库操作失败，请稍后重试",
    "Internal server error": "服务器内部错误",
    "Blog not found": "文章不存在",
    "Category not found": "分类不存在",
    "Tag not found": "标签不存在",
    "Photo not found": "照片不存在",
    "Comment not found": "评论不存在",
    "Parent comment not found": "父评论不存在",
    "CMS menu not found": "CMS 菜单不存在",
    "User not found": "用户不存在",
    "Role not found": "角色不存在",
    "Permission not found": "权限不存在",
    "Friend link not found": "友链不存在",
    "Profile not configured": "个人资料未配置",
    "Notification not found": "通知不存在",
    "Redis key not found": "Redis 键不存在",
    "Scheduled task not found": "定时任务不存在",
    "Operation log not found": "操作日志不存在",
    "Exception log not found": "异常日志不存在",
    "Visitor log not found": "访问日志不存在",
    "Login log not found": "登录日志不存在",
    "Invalid refresh token": "刷新令牌无效",
    "User unavailable": "用户不可用",
    "invalid or expired code": "验证码无效或已过期",
    "Cannot delete your own account": "不能删除自己的账号",
    "Comments are disabled for this post": "该文章已关闭评论",
    "Parent comment does not belong to this post": "父评论不属于该文章",
    "Parent comment is not available": "父评论不可用",
    "Cannot reply to a rejected or spam comment": "不能回复已拒绝或垃圾评论",
    "Category name must not be empty": "分类名称不能为空",
    "Tag name must not be empty": "标签名称不能为空",
    "Blog title must not be empty": "文章标题不能为空",
    "Blog content must not be empty": "文章内容不能为空",
    "Photo title must not be empty": "照片标题不能为空",
    "image_url must not be empty": "图片地址不能为空",
    "Invalid slug": "无效的 slug",
    "Category is referenced by existing content": "分类已被现有内容引用",
    "Tag is referenced by existing content": "标签已被现有内容引用",
    "reject_reason is required when rejecting a friend link": "拒绝友链时必须填写拒绝原因",
    "invalid username or password": "用户名或密码错误",
    "account is disabled": "账号已被禁用",
    "account is temporarily locked": "账号已被临时锁定",
    "old password is incorrect": "旧密码不正确",
    "No matching super-admin user was found": "未找到匹配的超级管理员用户",
    "This super-admin account has no email configured": "该超级管理员账号未配置邮箱",
    "No matching normal user was found": "未找到匹配的普通用户",
    "invalid or expired reset token": "重置令牌无效或已过期",
    "cannot demote or disable the last active super-admin": (
        "不能降级或禁用最后一个可用的超级管理员"
    ),
    "cannot delete the last active super-admin": "不能删除最后一个可用的超级管理员",
    "previous run is still active": "上一次运行仍在执行",
    "length must be positive": "长度必须为正数",
    "username is required": "用户名不能为空",
    "URL must be a valid http or https URL": "URL 必须是有效的 HTTP 或 HTTPS 地址",
    "empty cron field segment": "cron 字段片段不能为空",
    "cron field has no values": "cron 字段没有可用值",
    "cron expression must contain exactly 5 fields": "cron 表达式必须包含 5 个字段",
    "cron expression has no matching time in the next 366 days": (
        "cron 表达式在未来 366 天内没有匹配时间"
    ),
    "only http and https URLs are allowed": "只允许 HTTP 和 HTTPS URL",
    "URL must include a hostname": "URL 必须包含主机名",
    "private or local network targets are not allowed": "不允许访问私有或本地网络目标",
}

_TRANSLATIONS = {
    "zh-CN": _ZH_TRANSLATIONS,
    "en-US": _EN_TRANSLATIONS,
}

_DYNAMIC_TRANSLATIONS: tuple[tuple[re.Pattern[str], dict[str, str]], ...] = (
    (
        re.compile(r"^Category not found: (?P<value>.+)$"),
        {"zh-CN": "分类不存在：{value}", "en-US": "Category not found: {value}"},
    ),
    (
        re.compile(r"^Category (?P<value>.+) is not a blog category$"),
        {"zh-CN": "分类 {value} 不是文章分类", "en-US": "Category {value} is not a blog category"},
    ),
    (
        re.compile(r"^Category (?P<value>.+) is not a photo category$"),
        {"zh-CN": "分类 {value} 不是照片分类", "en-US": "Category {value} is not a photo category"},
    ),
    (
        re.compile(r"^Tag\(s\) not found: (?P<value>.+)$"),
        {"zh-CN": "标签不存在：{value}", "en-US": "Tag(s) not found: {value}"},
    ),
    (
        re.compile(r"^Tag not found: (?P<value>.+)$"),
        {"zh-CN": "标签不存在：{value}", "en-US": "Tag not found: {value}"},
    ),
    (
        re.compile(r"^Invalid status: (?P<value>.+)$"),
        {"zh-CN": "无效状态：{value}", "en-US": "Invalid status: {value}"},
    ),
    (
        re.compile(r"^unsupported scheduled task status: (?P<value>.+)$"),
        {
            "zh-CN": "不支持的定时任务状态：{value}",
            "en-US": "Unsupported scheduled task status: {value}",
        },
    ),
    (
        re.compile(r"^unsupported trigger type: (?P<value>.+)$"),
        {"zh-CN": "不支持的触发类型：{value}", "en-US": "Unsupported trigger type: {value}"},
    ),
    (
        re.compile(r"^unsupported file type: (?P<value>.+)$"),
        {"zh-CN": "不支持的文件类型：{value}", "en-US": "Unsupported file type: {value}"},
    ),
    (
        re.compile(r"^file exceeds (?P<value>.+) bytes$"),
        {"zh-CN": "文件超过 {value} 字节", "en-US": "File exceeds {value} bytes"},
    ),
    (
        re.compile(r"^unsupported storage type: (?P<value>.+)$"),
        {"zh-CN": "不支持的存储类型：{value}", "en-US": "Unsupported storage type: {value}"},
    ),
    (
        re.compile(r"^unknown site config key\(s\): (?P<value>.+)$"),
        {"zh-CN": "未知站点配置键：{value}", "en-US": "Unknown site config key(s): {value}"},
    ),
    (
        re.compile(r"^Category name already exists: (?P<value>.+)$"),
        {"zh-CN": "分类名称已存在：{value}", "en-US": "Category name already exists: {value}"},
    ),
    (
        re.compile(r"^Category slug already exists: (?P<value>.+)$"),
        {"zh-CN": "分类 slug 已存在：{value}", "en-US": "Category slug already exists: {value}"},
    ),
    (
        re.compile(r"^Invalid category type: (?P<value>.+)$"),
        {"zh-CN": "无效分类类型：{value}", "en-US": "Invalid category type: {value}"},
    ),
    (
        re.compile(r"^Tag name already exists: (?P<value>.+)$"),
        {"zh-CN": "标签名称已存在：{value}", "en-US": "Tag name already exists: {value}"},
    ),
    (
        re.compile(r"^Tag slug already exists: (?P<value>.+)$"),
        {"zh-CN": "标签 slug 已存在：{value}", "en-US": "Tag slug already exists: {value}"},
    ),
    (
        re.compile(r"^role\(s\) not found: (?P<value>.+)$"),
        {"zh-CN": "角色不存在：{value}", "en-US": "Role(s) not found: {value}"},
    ),
    (
        re.compile(r"^permission\(s\) not found: (?P<value>.+)$"),
        {"zh-CN": "权限不存在：{value}", "en-US": "Permission(s) not found: {value}"},
    ),
    (
        re.compile(r"^username already taken: (?P<value>.+)$"),
        {"zh-CN": "用户名已被占用：{value}", "en-US": "Username already taken: {value}"},
    ),
    (
        re.compile(r"^email already taken: (?P<value>.+)$"),
        {"zh-CN": "邮箱已被占用：{value}", "en-US": "Email already taken: {value}"},
    ),
    (
        re.compile(r"^role code already taken: (?P<value>.+)$"),
        {"zh-CN": "角色编码已被占用：{value}", "en-US": "Role code already taken: {value}"},
    ),
    (
        re.compile(r"^permission code already taken: (?P<value>.+)$"),
        {"zh-CN": "权限编码已被占用：{value}", "en-US": "Permission code already taken: {value}"},
    ),
    (
        re.compile(r"^invalid cron step: (?P<value>.+)$"),
        {"zh-CN": "无效的 cron 步长：{value}", "en-US": "Invalid cron step: {value}"},
    ),
    (
        re.compile(r"^invalid cron range: (?P<value>.+)$"),
        {"zh-CN": "无效的 cron 范围：{value}", "en-US": "Invalid cron range: {value}"},
    ),
    (
        re.compile(r"^invalid cron field segment: (?P<value>.+)$"),
        {"zh-CN": "无效的 cron 字段片段：{value}", "en-US": "Invalid cron field segment: {value}"},
    ),
    (
        re.compile(r"^cron field out of range: (?P<value>.+)$"),
        {"zh-CN": "cron 字段超出范围：{value}", "en-US": "Cron field out of range: {value}"},
    ),
    (
        re.compile(r"^unknown timezone: (?P<value>.+)$"),
        {"zh-CN": "未知时区：{value}", "en-US": "Unknown timezone: {value}"},
    ),
    (
        re.compile(r"^task exceeded timeout of (?P<value>.+) seconds$"),
        {"zh-CN": "任务执行超过 {value} 秒", "en-US": "Task exceeded timeout of {value} seconds"},
    ),
)


def _match_supported_locale(value: str | None) -> str | None:
    """Map a single language tag to a supported locale, if it matches one."""
    primary = _primary_language(value)
    if primary == "en":
        return "en-US"
    if primary == "zh":
        return "zh-CN"
    return None


def _primary_language(value: str | None) -> str | None:
    if not value:
        return None

    tag = value.strip().replace("_", "-")
    if not tag:
        return None

    if Locale is None:
        primary = tag.split("-", 1)[0].lower()
    else:
        try:
            locale = Locale.parse(tag, sep="-")
        except (UnknownLocaleError, ValueError):
            primary = tag.split("-", 1)[0].lower()
        else:
            primary = locale.language.lower()
    return primary


def normalize_locale(value: str | None) -> str:
    """Map a raw language tag to one of the locales supported by the API."""
    locale = _match_supported_locale(value)
    if locale is not None:
        return locale
    return DEFAULT_LOCALE


def parse_accept_language(header: str | None) -> str:
    """Parse an Accept-Language header and return the preferred supported locale."""
    if not header:
        return DEFAULT_LOCALE

    candidates: list[tuple[float, int, str]] = []
    for index, item in enumerate(header.split(",")):
        parts = [part.strip() for part in item.split(";")]
        if not parts[0]:
            continue
        quality = 1.0
        for param in parts[1:]:
            if not param.startswith("q="):
                continue
            try:
                quality = float(param[2:])
            except ValueError:
                quality = 0.0
        if quality <= 0:
            continue
        candidates.append((quality, index, parts[0]))

    for _, _, tag in sorted(candidates, key=lambda candidate: (-candidate[0], candidate[1])):
        locale = _match_supported_locale(tag)
        if locale is not None:
            return locale
    return DEFAULT_LOCALE


def parse_email_locale(header: str | None) -> str:
    """Return zh-CN only for a Chinese preferred language; otherwise en-US."""
    if not header:
        return DEFAULT_EMAIL_LOCALE

    candidates: list[tuple[float, int, str]] = []
    for index, item in enumerate(header.split(",")):
        parts = [part.strip() for part in item.split(";")]
        if not parts[0]:
            continue
        quality = 1.0
        for param in parts[1:]:
            if not param.startswith("q="):
                continue
            try:
                quality = float(param[2:])
            except ValueError:
                quality = 0.0
        if quality <= 0:
            continue
        candidates.append((quality, index, parts[0]))

    for _, _, tag in sorted(candidates, key=lambda candidate: (-candidate[0], candidate[1])):
        return "zh-CN" if _primary_language(tag) == "zh" else "en-US"
    return DEFAULT_EMAIL_LOCALE


def get_locale() -> str:
    return _current_locale.get()


def get_email_locale() -> str:
    return _current_email_locale.get()


def set_locale(locale: str) -> Token[str]:
    return _current_locale.set(normalize_locale(locale))


def set_email_locale(locale: str) -> Token[str]:
    target_locale = "zh-CN" if _primary_language(locale) == "zh" else "en-US"
    return _current_email_locale.set(target_locale)


def reset_locale(token: Token[str]) -> None:
    _current_locale.reset(token)


def reset_email_locale(token: Token[str]) -> None:
    _current_email_locale.reset(token)


def translate(message: Any, *, locale: str | None = None) -> Any:
    """Translate API-facing message values while preserving non-string payloads."""
    if isinstance(message, str):
        target_locale = normalize_locale(locale or get_locale())
        translated = _TRANSLATIONS[target_locale].get(message)
        if translated is not None:
            return translated

        for pattern, templates in _DYNAMIC_TRANSLATIONS:
            match = pattern.match(message)
            if match is None:
                continue
            return templates[target_locale].format(**match.groupdict())
        return message

    if isinstance(message, dict):
        translated_payload = dict(message)
        for key in ("msg", "message", "err"):
            if isinstance(translated_payload.get(key), str):
                translated_payload[key] = translate(translated_payload[key], locale=locale)
        return translated_payload

    return message


def t(message: Any, *, locale: str | None = None) -> Any:
    return translate(message, locale=locale)
