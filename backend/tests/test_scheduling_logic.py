from datetime import date, datetime, time

from app.scheduling.logic import (
    build_working_intervals,
    candidate_services,
    compute_load_percent,
    find_slots,
    rank_masters,
    subtract_intervals,
)
from app.scheduling.types import (
    DayOverride,
    Interval,
    MasterInfo,
    ServiceInfo,
    WeeklyRule,
)

EPOCH = date(2000, 1, 1)


def dt(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute)


def test_subtract_intervals_removes_overlap_in_the_middle() -> None:
    base = [Interval(dt(1, 10), dt(1, 14))]
    busy = [Interval(dt(1, 11), dt(1, 12))]

    free = subtract_intervals(base, busy)

    assert free == [Interval(dt(1, 10), dt(1, 11)), Interval(dt(1, 12), dt(1, 14))]


def test_subtract_intervals_ignores_non_overlapping_busy() -> None:
    base = [Interval(dt(1, 10), dt(1, 12))]
    busy = [Interval(dt(1, 13), dt(1, 14))]

    assert subtract_intervals(base, busy) == base


def test_compute_load_percent_no_bookings_is_zero() -> None:
    working = [Interval(dt(1, 10), dt(1, 14))]

    assert compute_load_percent(working, []) == 0.0


def test_compute_load_percent_fully_booked_is_one() -> None:
    working = [Interval(dt(1, 10), dt(1, 14))]
    busy = [Interval(dt(1, 10), dt(1, 14))]

    assert compute_load_percent(working, busy) == 1.0


def test_compute_load_percent_half_booked() -> None:
    working = [Interval(dt(1, 10), dt(1, 14))]
    busy = [Interval(dt(1, 10), dt(1, 12))]

    assert compute_load_percent(working, busy) == 0.5


def test_compute_load_percent_no_working_time_counts_as_fully_loaded() -> None:
    assert compute_load_percent([], []) == 1.0


def test_rank_masters_least_loaded_first() -> None:
    busy_master = MasterInfo(id=1, name="Busy")
    free_master = MasterInfo(id=2, name="Free")

    ranked = rank_masters([(busy_master, 0.9, 1000.0), (free_master, 0.1, 1000.0)])

    assert ranked == [free_master, busy_master]


def test_rank_masters_tie_break_by_price_descending() -> None:
    cheap = MasterInfo(id=1, name="Cheap")
    pricey = MasterInfo(id=2, name="Pricey")

    ranked = rank_masters([(cheap, 0.5, 1000.0), (pricey, 0.5, 5000.0)])

    assert ranked == [pricey, cheap]


def test_candidate_services_explicit_id_found() -> None:
    cheap = ServiceInfo(id=1, name="Cheap", duration_minutes=30, price=1000)
    pricey = ServiceInfo(id=2, name="Pricey", duration_minutes=60, price=5000)

    assert candidate_services([cheap, pricey], requested_id=1) == [cheap]


def test_candidate_services_explicit_id_not_offered_returns_empty() -> None:
    cheap = ServiceInfo(id=1, name="Cheap", duration_minutes=30, price=1000)

    assert candidate_services([cheap], requested_id=999) == []


def test_candidate_services_no_id_orders_by_price_descending() -> None:
    cheap = ServiceInfo(id=1, name="Cheap", duration_minutes=30, price=1000)
    mid = ServiceInfo(id=2, name="Mid", duration_minutes=45, price=3000)
    pricey = ServiceInfo(id=3, name="Pricey", duration_minutes=60, price=5000)

    assert candidate_services([cheap, pricey, mid], requested_id=None) == [pricey, mid, cheap]


def test_candidate_services_no_services_offered_returns_empty() -> None:
    assert candidate_services([], requested_id=None) == []


def test_find_slots_cuts_duration_sized_chunks() -> None:
    working = [Interval(dt(1, 10), dt(1, 11))]

    slots = find_slots(working, [], duration_minutes=20, limit=3)

    assert slots == [dt(1, 10), dt(1, 10, 20), dt(1, 10, 40)]


def test_find_slots_respects_limit() -> None:
    working = [Interval(dt(1, 10), dt(1, 14))]

    slots = find_slots(working, [], duration_minutes=30, limit=3)

    assert len(slots) == 3


def test_find_slots_skips_booked_time() -> None:
    working = [Interval(dt(1, 10), dt(1, 12))]
    busy = [Interval(dt(1, 10), dt(1, 11))]

    slots = find_slots(working, busy, duration_minutes=30, limit=5)

    assert slots == [dt(1, 11), dt(1, 11, 30)]


def test_find_slots_respects_not_before() -> None:
    working = [Interval(dt(1, 10), dt(1, 12))]

    slots = find_slots(working, [], duration_minutes=30, limit=5, not_before=dt(1, 11))

    assert slots == [dt(1, 11), dt(1, 11, 30)]


def test_build_working_intervals_applies_weekly_rule() -> None:
    tuesday = date(2026, 12, 1)  # Tuesday
    rules = [WeeklyRule(weekday=1, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)]

    intervals = build_working_intervals([tuesday], rules, overrides={})

    assert intervals == [Interval(datetime(2026, 12, 1, 10, 0), datetime(2026, 12, 1, 18, 0))]


def test_build_working_intervals_skips_day_without_matching_rule() -> None:
    wednesday = date(2026, 12, 2)
    rules = [WeeklyRule(weekday=1, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)]  # Tuesday only

    assert build_working_intervals([wednesday], rules, overrides={}) == []


def test_build_working_intervals_day_off_override_wins() -> None:
    tuesday = date(2026, 12, 1)
    rules = [WeeklyRule(weekday=1, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)]
    overrides = {tuesday: DayOverride(is_day_off=True, start=None, end=None)}

    assert build_working_intervals([tuesday], rules, overrides) == []


def test_build_working_intervals_custom_hours_override() -> None:
    tuesday = date(2026, 12, 1)
    rules = [WeeklyRule(weekday=1, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)]
    overrides = {tuesday: DayOverride(is_day_off=False, start=time(12, 0), end=time(15, 0))}

    intervals = build_working_intervals([tuesday], rules, overrides)

    assert intervals == [Interval(datetime(2026, 12, 1, 12, 0), datetime(2026, 12, 1, 15, 0))]


def test_build_working_intervals_picks_latest_rule_in_effect() -> None:
    """Schedule change: new hours apply from a given date, old hours stay valid before it."""
    before_change = date(2026, 12, 1)  # Tuesday
    after_change = date(2026, 12, 8)  # Tuesday, a week later
    old_rule = WeeklyRule(weekday=1, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)
    new_rule = WeeklyRule(weekday=1, start=time(12, 0), end=time(20, 0), valid_from=date(2026, 12, 5))

    intervals = build_working_intervals([before_change, after_change], [old_rule, new_rule], overrides={})

    assert intervals == [
        Interval(datetime(2026, 12, 1, 10, 0), datetime(2026, 12, 1, 18, 0)),
        Interval(datetime(2026, 12, 8, 12, 0), datetime(2026, 12, 8, 20, 0)),
    ]


def test_build_working_intervals_no_rule_valid_yet_skips_day() -> None:
    tuesday = date(2026, 12, 1)
    future_rule = WeeklyRule(weekday=1, start=time(10, 0), end=time(18, 0), valid_from=date(2027, 1, 1))

    assert build_working_intervals([tuesday], [future_rule], overrides={}) == []
