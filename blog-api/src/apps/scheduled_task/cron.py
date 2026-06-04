"""Small 5-field cron parser used by the scheduler worker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True)
class CronField:
    values: set[int]
    wildcard: bool = False


@dataclass(frozen=True)
class CronSchedule:
    minute: CronField
    hour: CronField
    day: CronField
    month: CronField
    weekday: CronField


FIELD_SPECS = (
    ("minute", 0, 59),
    ("hour", 0, 23),
    ("day", 1, 31),
    ("month", 1, 12),
    ("weekday", 0, 7),
)


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _normalize_weekday(value: int) -> int:
    return 0 if value == 7 else value


def _parse_part(part: str, minimum: int, maximum: int, *, weekday: bool) -> set[int]:
    if not part:
        raise ValueError("empty cron field segment")

    step = 1
    base = part
    if "/" in part:
        base, raw_step = part.split("/", 1)
        if not raw_step.isdigit():
            raise ValueError(f"invalid cron step: {part}")
        step = int(raw_step)
        if step <= 0:
            raise ValueError(f"invalid cron step: {part}")

    if base == "*":
        start, end = minimum, maximum
    elif "-" in base:
        raw_start, raw_end = base.split("-", 1)
        if not raw_start.isdigit() or not raw_end.isdigit():
            raise ValueError(f"invalid cron range: {part}")
        start, end = int(raw_start), int(raw_end)
    elif base.isdigit():
        start = end = int(base)
    else:
        raise ValueError(f"invalid cron field segment: {part}")

    if start < minimum or end > maximum or start > end:
        raise ValueError(f"cron field out of range: {part}")

    values = set(range(start, end + 1, step))
    if weekday:
        values = {_normalize_weekday(value) for value in values}
    return values


def _parse_field(raw: str, minimum: int, maximum: int, *, weekday: bool = False) -> CronField:
    raw = raw.strip()
    if raw == "*":
        values = set(range(minimum, maximum + 1))
        if weekday:
            values = {_normalize_weekday(value) for value in values}
        return CronField(values=values, wildcard=True)

    values: set[int] = set()
    for part in raw.split(","):
        values.update(_parse_part(part.strip(), minimum, maximum, weekday=weekday))
    if not values:
        raise ValueError("cron field has no values")
    return CronField(values=values, wildcard=False)


def parse_cron_expr(expr: str) -> CronSchedule:
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError("cron expression must contain exactly 5 fields")

    parsed: list[CronField] = []
    for index, (name, minimum, maximum) in enumerate(FIELD_SPECS):
        parsed.append(
            _parse_field(
                parts[index],
                minimum,
                maximum,
                weekday=name == "weekday",
            )
        )

    return CronSchedule(
        minute=parsed[0],
        hour=parsed[1],
        day=parsed[2],
        month=parsed[3],
        weekday=parsed[4],
    )


def validate_timezone(timezone: str) -> ZoneInfo:
    try:
        return ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"unknown timezone: {timezone}") from exc


def _matches_day(schedule: CronSchedule, candidate: datetime) -> bool:
    day_match = candidate.day in schedule.day.values
    weekday_match = (candidate.isoweekday() % 7) in schedule.weekday.values

    if schedule.day.wildcard or schedule.weekday.wildcard:
        return day_match and weekday_match
    return day_match or weekday_match


def _matches(schedule: CronSchedule, candidate: datetime) -> bool:
    return (
        candidate.minute in schedule.minute.values
        and candidate.hour in schedule.hour.values
        and candidate.month in schedule.month.values
        and _matches_day(schedule, candidate)
    )


def compute_next_run_at(
    cron_expr: str,
    timezone: str,
    *,
    after: datetime | None = None,
) -> datetime:
    schedule = parse_cron_expr(cron_expr)
    zone = validate_timezone(timezone)
    base_utc = (after or utc_now()).replace(tzinfo=UTC)
    candidate = base_utc.astimezone(zone).replace(second=0, microsecond=0) + timedelta(minutes=1)
    end = candidate + timedelta(days=366)

    while candidate <= end:
        if _matches(schedule, candidate):
            return candidate.astimezone(UTC).replace(tzinfo=None)
        candidate += timedelta(minutes=1)

    raise ValueError("cron expression has no matching time in the next 366 days")


def validate_cron_expr(expr: str, timezone: str) -> None:
    compute_next_run_at(expr, timezone, after=utc_now())
