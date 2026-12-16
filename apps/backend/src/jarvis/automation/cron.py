"""Minimal 5-field cron expressions (AUTO-003) without a scheduler dependency.

Fields: minute hour day-of-month month day-of-week. Each accepts ``*``, numbers,
ranges ``a-b``, steps ``*/n`` / ``a-b/n`` and comma lists. Day-of-week is 0-6 with
0 (or 7) = Sunday. As in Vixie cron, when both day fields are restricted a day matches
if *either* matches. ``@every <seconds>`` is the interval form (minimum 60 s).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
_ALIASES = {"@hourly": "0 * * * *", "@daily": "0 0 * * *", "@weekly": "0 0 * * 0", "@monthly": "0 0 1 * *"}
MIN_INTERVAL_S = 60
MAX_INTERVAL_S = 7 * 86400


class CronError(ValueError):
    pass


def _field(text: str, lo: int, hi: int) -> frozenset[int]:
    out: set[int] = set()
    for part in text.split(","):
        if not part:
            raise CronError("empty list item")
        base, _, step_s = part.partition("/")
        step = 1
        if step_s:
            if not step_s.isdigit() or int(step_s) < 1:
                raise CronError(f"bad step {step_s!r}")
            step = int(step_s)
        if base == "*":
            a, b = lo, hi
        elif "-" in base:
            a_s, b_s = base.split("-", 1)
            if not (a_s.isdigit() and b_s.isdigit()):
                raise CronError(f"bad range {base!r}")
            a, b = int(a_s), int(b_s)
        elif base.isdigit():
            a = b = int(base)
            if step_s:
                b = hi
        else:
            raise CronError(f"bad value {base!r}")
        if not (lo <= a <= hi and lo <= b <= hi and a <= b):
            raise CronError(f"{base!r} outside {lo}-{hi}")
        out.update(range(a, b + 1, step))
    return frozenset(out)


@dataclass(frozen=True)
class CronSpec:
    minutes: frozenset[int]
    hours: frozenset[int]
    days: frozenset[int]
    months: frozenset[int]
    weekdays: frozenset[int]
    dom_any: bool
    dow_any: bool

    def _day_ok(self, d: datetime) -> bool:
        dom = d.day in self.days
        dow = (d.isoweekday() % 7) in self.weekdays
        if self.dom_any or self.dow_any:
            return dom and dow
        return dom or dow

    def next_after(self, after: datetime, tz: tzinfo) -> datetime:
        """First matching wall-clock minute strictly after ``after`` (aware), returned aware in ``tz``."""
        t = after.astimezone(tz).replace(tzinfo=None, second=0, microsecond=0) + timedelta(minutes=1)
        limit = t + timedelta(days=366 * 5)
        while t < limit:
            if t.month not in self.months:
                t = (t.replace(day=1, hour=0, minute=0) + timedelta(days=32)).replace(day=1)
                continue
            if not self._day_ok(t):
                t = t.replace(hour=0, minute=0) + timedelta(days=1)
                continue
            if t.hour not in self.hours:
                t = t.replace(minute=0) + timedelta(hours=1)
                continue
            if t.minute not in self.minutes:
                t += timedelta(minutes=1)
                continue
            return t.replace(tzinfo=tz)
        raise CronError("expression never fires")


def parse(expr: str) -> CronSpec:
    expr = _ALIASES.get(expr.strip(), expr.strip())
    parts = expr.split()
    if len(parts) != 5:
        raise CronError("expected 5 fields: minute hour day month weekday")
    sets = [_field(p, lo, hi) for p, (lo, hi) in zip(parts, _RANGES, strict=True)]
    weekdays = frozenset(d % 7 for d in sets[4])
    return CronSpec(sets[0], sets[1], sets[2], sets[3], weekdays, parts[2] == "*", parts[4] == "*")


def resolve_tz(name: str) -> tzinfo:
    if name in ("", "local"):
        tz = datetime.now().astimezone().tzinfo
        assert tz is not None
        return tz
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise CronError(f"unknown timezone {name!r}") from exc


def interval_seconds(expr: str) -> int | None:
    if not expr.startswith("@every "):
        return None
    s = expr.removeprefix("@every ").strip()
    if not s.isdigit() or not MIN_INTERVAL_S <= int(s) <= MAX_INTERVAL_S:
        raise CronError(f"interval must be {MIN_INTERVAL_S}-{MAX_INTERVAL_S} seconds")
    return int(s)


def validate(expr: str, timezone: str = "local") -> None:
    resolve_tz(timezone)
    if interval_seconds(expr) is None:
        parse(expr)


def next_fire(expr: str, timezone: str, after: datetime) -> datetime:
    every = interval_seconds(expr)
    if every is not None:
        return after + timedelta(seconds=every)
    return parse(expr).next_after(after, resolve_tz(timezone))
