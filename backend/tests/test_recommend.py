from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import pytest

from app.scheduling.recommend import recommend_master
from app.scheduling.types import (
    DayOverride,
    Interval,
    MasterInfo,
    ServiceInfo,
    WeeklyRule,
)

EPOCH = date(2000, 1, 1)


@dataclass
class FakeSchedulingRepository:
    """In-memory stand-in for SchedulingRepository, used to test recommend_master without a DB."""

    masters: list[MasterInfo]
    weekly_rules: dict[int, list[WeeklyRule]] = field(default_factory=dict)
    service_catalog: dict[int, list[ServiceInfo]] = field(default_factory=dict)
    overrides: dict[int, dict[date, DayOverride]] = field(default_factory=dict)
    bookings: dict[int, list[Interval]] = field(default_factory=dict)

    async def get_candidate_masters(
        self, service_id: int | None, master_ids: list[int] | None
    ) -> list[MasterInfo]:
        candidates = self.masters
        if master_ids:
            candidates = [m for m in candidates if m.id in master_ids]
        if service_id is not None:
            candidates = [
                m for m in candidates if service_id in {s.id for s in self.service_catalog.get(m.id, [])}
            ]
        return candidates

    async def get_weekly_rules(self, master_ids: list[int]) -> dict[int, list[WeeklyRule]]:
        return {mid: rules for mid, rules in self.weekly_rules.items() if mid in master_ids}

    async def get_service_catalog(
        self, master_ids: list[int], service_id: int | None
    ) -> dict[int, list[ServiceInfo]]:
        catalog = {mid: services for mid, services in self.service_catalog.items() if mid in master_ids}
        if service_id is not None:
            catalog = {mid: [s for s in services if s.id == service_id] for mid, services in catalog.items()}
        return catalog

    async def get_overrides(
        self, master_ids: list[int], date_from: date, date_to: date
    ) -> dict[int, dict[date, DayOverride]]:
        return {mid: ov for mid, ov in self.overrides.items() if mid in master_ids}

    async def get_bookings(
        self, master_ids: list[int], date_from: date, date_to: date
    ) -> dict[int, list[Interval]]:
        return {mid: b for mid, b in self.bookings.items() if mid in master_ids}


@pytest.mark.asyncio
async def test_recommend_master_no_candidates_returns_no_matching_masters() -> None:
    repo = FakeSchedulingRepository(masters=[])

    result = await recommend_master(repo, service_id=None, master_ids=None, dates=None)

    assert result.master is None
    assert result.service is None
    assert result.slots == []
    assert result.reason == "no_matching_masters"


@pytest.mark.asyncio
async def test_recommend_master_no_working_hours_returns_no_availability() -> None:
    master = MasterInfo(id=1, name="A")
    service = ServiceInfo(id=10, name="Cut", duration_minutes=30, price=100)
    repo = FakeSchedulingRepository(
        masters=[master],
        weekly_rules={1: []},
        service_catalog={1: [service]},
    )

    result = await recommend_master(repo, service_id=None, master_ids=None, dates=[date.today() + timedelta(days=3)])

    assert result.master is None
    assert result.reason == "no_availability"


@pytest.mark.asyncio
async def test_recommend_master_picks_least_loaded_over_higher_price() -> None:
    test_date = date.today() + timedelta(days=3)
    weekday = test_date.weekday()

    busy_master = MasterInfo(id=1, name="Busy")
    free_master = MasterInfo(id=2, name="Free")
    pricey_service = ServiceInfo(id=10, name="Cut", duration_minutes=30, price=5000)
    cheap_service = ServiceInfo(id=11, name="Cut", duration_minutes=30, price=100)
    rule = WeeklyRule(weekday=weekday, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)

    repo = FakeSchedulingRepository(
        masters=[busy_master, free_master],
        weekly_rules={1: [rule], 2: [rule]},
        service_catalog={1: [pricey_service], 2: [cheap_service]},
        bookings={
            1: [Interval(datetime.combine(test_date, time(10, 0)), datetime.combine(test_date, time(18, 0)))],
            2: [],
        },
    )

    result = await recommend_master(repo, service_id=None, master_ids=None, dates=[test_date])

    assert result.master == free_master
    assert result.service == cheap_service
    assert result.slots[0] == datetime.combine(test_date, time(10, 0))


@pytest.mark.asyncio
async def test_recommend_master_tie_break_by_price_descending() -> None:
    test_date = date.today() + timedelta(days=3)
    weekday = test_date.weekday()
    rule = WeeklyRule(weekday=weekday, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)

    cheap_master = MasterInfo(id=1, name="Cheap")
    pricey_master = MasterInfo(id=2, name="Pricey")
    cheap_service = ServiceInfo(id=10, name="Cut", duration_minutes=30, price=1000)
    pricey_service = ServiceInfo(id=11, name="Cut", duration_minutes=30, price=5000)

    repo = FakeSchedulingRepository(
        masters=[cheap_master, pricey_master],
        weekly_rules={1: [rule], 2: [rule]},
        service_catalog={1: [cheap_service], 2: [pricey_service]},
    )

    result = await recommend_master(repo, service_id=None, master_ids=None, dates=[test_date])

    assert result.master == pricey_master
    assert result.service == pricey_service


@pytest.mark.asyncio
async def test_recommend_master_falls_back_to_cheaper_service_of_same_master() -> None:
    """If the master's priciest service doesn't fit, try their other services before giving up on them."""
    test_date = date.today() + timedelta(days=3)
    weekday = test_date.weekday()

    master = MasterInfo(id=1, name="A")
    long_pricey = ServiceInfo(id=10, name="Massage", duration_minutes=120, price=5000)
    short_cheap = ServiceInfo(id=11, name="Haircut", duration_minutes=30, price=500)
    # Only a 40-minute window is free -> too short for the 120-minute service.
    rule = WeeklyRule(weekday=weekday, start=time(10, 0), end=time(10, 40), valid_from=EPOCH)

    repo = FakeSchedulingRepository(
        masters=[master],
        weekly_rules={1: [rule]},
        service_catalog={1: [long_pricey, short_cheap]},
    )

    result = await recommend_master(repo, service_id=None, master_ids=None, dates=[test_date])

    assert result.master == master
    assert result.service == short_cheap
    assert result.slots[0] == datetime.combine(test_date, time(10, 0))


@pytest.mark.asyncio
async def test_recommend_master_requested_service_not_offered_is_excluded() -> None:
    master = MasterInfo(id=1, name="A")
    offered = ServiceInfo(id=10, name="Cut", duration_minutes=30, price=100)
    repo = FakeSchedulingRepository(
        masters=[master],
        weekly_rules={1: [WeeklyRule(weekday=0, start=time(10, 0), end=time(18, 0), valid_from=EPOCH)]},
        service_catalog={1: [offered]},
    )

    result = await recommend_master(repo, service_id=999, master_ids=None, dates=[date.today() + timedelta(days=3)])

    assert result.master is None
    assert result.reason == "no_matching_masters"
