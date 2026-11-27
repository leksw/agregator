from datetime import date, datetime, time
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import DbSession
from app.models.booking import Booking
from app.models.master import Master
from app.models.master_service import MasterService
from app.models.schedule_exception import ScheduleException
from app.models.service import Service
from app.models.working_hours import WorkingHours
from app.scheduling.types import (
    BookingView,
    DayOverride,
    Interval,
    MasterInfo,
    ServiceInfo,
    WeeklyRule,
)


class SchedulingRepository:
    """Read-only data access for the recommendation use case.

    Returns plain dataclasses (app.scheduling.types) rather than ORM objects, so the
    business logic in app.scheduling never depends on SQLAlchemy.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_candidate_masters(
        self, service_id: int | None, master_ids: list[int] | None
    ) -> list[MasterInfo]:
        stmt = select(Master).where(Master.is_active.is_(True))
        if master_ids:
            stmt = stmt.where(Master.id.in_(master_ids))
        if service_id is not None:
            stmt = stmt.join(MasterService, MasterService.master_id == Master.id).where(
                MasterService.service_id == service_id
            )
        result = await self._db.execute(stmt)
        return [MasterInfo(id=m.id, name=m.name) for m in result.scalars().unique().all()]

    async def get_weekly_rules(self, master_ids: list[int]) -> dict[int, list[WeeklyRule]]:
        stmt = select(WorkingHours).where(WorkingHours.master_id.in_(master_ids))
        result = await self._db.execute(stmt)
        rules: dict[int, list[WeeklyRule]] = {}
        for row in result.scalars().all():
            rules.setdefault(row.master_id, []).append(
                WeeklyRule(row.weekday, row.start_time, row.end_time, row.valid_from)
            )
        return rules

    async def get_service_catalog(
        self, master_ids: list[int], service_id: int | None
    ) -> dict[int, list[ServiceInfo]]:
        stmt = (
            select(MasterService, Service)
            .join(Service, Service.id == MasterService.service_id)
            .where(MasterService.master_id.in_(master_ids))
        )
        if service_id is not None:
            stmt = stmt.where(MasterService.service_id == service_id)
        result = await self._db.execute(stmt)
        catalog: dict[int, list[ServiceInfo]] = {}
        for master_service, service in result.all():
            catalog.setdefault(master_service.master_id, []).append(
                ServiceInfo(
                    id=service.id,
                    name=service.name,
                    duration_minutes=service.duration_minutes,
                    price=float(master_service.price),
                )
            )
        return catalog

    async def get_overrides(
        self, master_ids: list[int], date_from: date, date_to: date
    ) -> dict[int, dict[date, DayOverride]]:
        stmt = select(ScheduleException).where(
            ScheduleException.master_id.in_(master_ids),
            ScheduleException.date >= date_from,
            ScheduleException.date <= date_to,
        )
        result = await self._db.execute(stmt)
        overrides: dict[int, dict[date, DayOverride]] = {}
        for row in result.scalars().all():
            overrides.setdefault(row.master_id, {})[row.date] = DayOverride(
                row.is_day_off, row.start_time, row.end_time
            )
        return overrides

    async def get_bookings(
        self, master_ids: list[int], date_from: date, date_to: date
    ) -> dict[int, list[Interval]]:
        window_start = datetime.combine(date_from, time.min)
        window_end = datetime.combine(date_to, time.max)
        stmt = select(Booking).where(
            Booking.master_id.in_(master_ids),
            Booking.status == "confirmed",
            Booking.start_time < window_end,
            Booking.end_time > window_start,
        )
        result = await self._db.execute(stmt)
        bookings: dict[int, list[Interval]] = {}
        for row in result.scalars().all():
            bookings.setdefault(row.master_id, []).append(Interval(row.start_time, row.end_time))
        return bookings

    async def get_bookings_with_service(
        self, master_ids: list[int], date_from: date, date_to: date
    ) -> dict[int, list[BookingView]]:
        window_start = datetime.combine(date_from, time.min)
        window_end = datetime.combine(date_to, time.max)
        stmt = (
            select(Booking, Service)
            .join(Service, Service.id == Booking.service_id)
            .where(
                Booking.master_id.in_(master_ids),
                Booking.status == "confirmed",
                Booking.start_time < window_end,
                Booking.end_time > window_start,
            )
            .order_by(Booking.start_time)
        )
        result = await self._db.execute(stmt)
        bookings: dict[int, list[BookingView]] = {}
        for booking, service in result.all():
            bookings.setdefault(booking.master_id, []).append(
                BookingView(booking.start_time, booking.end_time, service.name)
            )
        return bookings


def get_scheduling_repository(db: DbSession) -> SchedulingRepository:
    return SchedulingRepository(db)


SchedulingRepositoryDep = Annotated[SchedulingRepository, Depends(get_scheduling_repository)]
