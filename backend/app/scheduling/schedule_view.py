from dataclasses import dataclass
from datetime import date, timedelta

from app.repositories.scheduling_repository import SchedulingRepository
from app.scheduling.logic import build_working_intervals
from app.scheduling.types import BookingView, Interval, MasterInfo


@dataclass
class ScheduleDay:
    day: date
    working: list[Interval]
    bookings: list[BookingView]


@dataclass
class MasterSchedule:
    master: MasterInfo
    days: list[ScheduleDay]


async def build_schedule(
    repo: SchedulingRepository,
    master_ids: list[int] | None,
    date_from: date,
    date_to: date,
) -> list[MasterSchedule]:
    masters = await repo.get_candidate_masters(service_id=None, master_ids=master_ids)
    if not masters:
        return []

    ids = [m.id for m in masters]
    weekly_rules = await repo.get_weekly_rules(ids)
    overrides = await repo.get_overrides(ids, date_from, date_to)
    bookings = await repo.get_bookings_with_service(ids, date_from, date_to)

    all_dates = [date_from + timedelta(days=i) for i in range((date_to - date_from).days + 1)]

    schedules: list[MasterSchedule] = []
    for master in masters:
        master_overrides = overrides.get(master.id, {})
        master_bookings = bookings.get(master.id, [])
        days: list[ScheduleDay] = []
        for day in all_dates:
            working = build_working_intervals([day], weekly_rules.get(master.id, []), master_overrides)
            day_bookings = [b for b in master_bookings if b.start.date() == day]
            days.append(ScheduleDay(day=day, working=working, bookings=day_bookings))
        schedules.append(MasterSchedule(master=master, days=days))
    return schedules
