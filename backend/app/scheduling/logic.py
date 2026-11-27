from datetime import date, datetime, timedelta

from app.scheduling.types import (
    DayOverride,
    Interval,
    MasterInfo,
    ServiceInfo,
    WeeklyRule,
)


def subtract_intervals(base: list[Interval], busy: list[Interval]) -> list[Interval]:
    """Free sub-intervals of `base` after removing everything that overlaps `busy`."""
    free: list[Interval] = []
    for interval in base:
        cursor = interval.start
        overlapping = sorted(
            (b for b in busy if b.start < interval.end and b.end > interval.start),
            key=lambda b: b.start,
        )
        for busy_interval in overlapping:
            if busy_interval.start > cursor:
                free.append(Interval(cursor, min(busy_interval.start, interval.end)))
            cursor = max(cursor, busy_interval.end)
            if cursor >= interval.end:
                break
        if cursor < interval.end:
            free.append(Interval(cursor, interval.end))
    return [i for i in free if i.minutes > 0]


def compute_load_percent(working_intervals: list[Interval], busy_intervals: list[Interval]) -> float:
    """Share of working time already booked. A master with no working time at all counts as fully loaded."""
    available_minutes = sum(i.minutes for i in working_intervals)
    if available_minutes <= 0:
        return 1.0
    free_minutes = sum(i.minutes for i in subtract_intervals(working_intervals, busy_intervals))
    booked_minutes = available_minutes - free_minutes
    return max(0.0, min(1.0, booked_minutes / available_minutes))


def rank_masters(candidates: list[tuple[MasterInfo, float, float]]) -> list[MasterInfo]:
    """Least loaded first; ties broken by the highest price (most "premium")."""
    ordered = sorted(candidates, key=lambda c: (c[1], -c[2]))
    return [master for master, _load, _price in ordered]


def candidate_services(offered: list[ServiceInfo], requested_id: int | None) -> list[ServiceInfo]:
    """Services worth trying for this master, costliest first.

    If a specific service was requested, only that one is tried (empty if not offered).
    Otherwise every offered service is a candidate, so a master isn't skipped entirely just
    because their single most expensive service has no free slots.
    """
    if requested_id is not None:
        match = next((s for s in offered if s.id == requested_id), None)
        return [match] if match else []
    return sorted(offered, key=lambda s: -s.price)


def find_slots(
    working_intervals: list[Interval],
    busy_intervals: list[Interval],
    duration_minutes: int,
    limit: int = 3,
    not_before: datetime | None = None,
) -> list[datetime]:
    """Earliest start times of free slots sized `duration_minutes`, cut from `working_intervals`."""
    duration = timedelta(minutes=duration_minutes)
    slots: list[datetime] = []
    for free in subtract_intervals(working_intervals, busy_intervals):
        cursor = free.start if not_before is None else max(free.start, not_before)
        while cursor + duration <= free.end:
            slots.append(cursor)
            if len(slots) >= limit:
                return slots
            cursor += duration
    return slots


def _applicable_rule(weekly_rules: list[WeeklyRule], day: date) -> WeeklyRule | None:
    """The weekly rule in effect on `day`: same weekday, latest `valid_from` not after `day`."""
    candidates = [r for r in weekly_rules if r.weekday == day.weekday() and r.valid_from <= day]
    if not candidates:
        return None
    return max(candidates, key=lambda r: r.valid_from)


def build_working_intervals(
    dates: list[date],
    weekly_rules: list[WeeklyRule],
    overrides: dict[date, DayOverride],
) -> list[Interval]:
    """Concrete working intervals for each requested date, applying per-date overrides."""
    intervals: list[Interval] = []
    for day in sorted(dates):
        override = overrides.get(day)
        if override is not None:
            if override.is_day_off or override.start is None or override.end is None:
                continue
            intervals.append(Interval(datetime.combine(day, override.start), datetime.combine(day, override.end)))
            continue
        rule = _applicable_rule(weekly_rules, day)
        if rule is not None:
            intervals.append(Interval(datetime.combine(day, rule.start), datetime.combine(day, rule.end)))
    return intervals
