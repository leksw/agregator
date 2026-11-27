"""Sample data for local/manual testing of the recommendation endpoint.

Idempotent: wipes existing rows in these tables and re-inserts a richer fixture
(overlapping services, varying load per master, a day off and a short day).

Run with: uv run python -m app.seed
"""

import asyncio
from datetime import date, datetime, time, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory
from app.models import (
    Booking,
    Master,
    MasterService,
    ScheduleException,
    Service,
    WorkingHours,
)

EPOCH = date(2000, 1, 1)  # "has always been valid" for rules with no real start date


def _next_weekday(target_weekday: int, *, skip_today: bool = True) -> date:
    """Next date (today inclusive unless skip_today) that falls on the given weekday (0=Mon)."""
    today = date.today()
    days_ahead = (target_weekday - today.weekday()) % 7
    if days_ahead == 0 and skip_today:
        days_ahead = 7
    return today + timedelta(days=days_ahead)


async def _clear(session: AsyncSession) -> None:
    await session.execute(
        text(
            "TRUNCATE bookings, schedule_exceptions, master_services, working_hours, masters, services "
            "RESTART IDENTITY CASCADE"
        )
    )
    await session.commit()


async def seed() -> None:
    async with async_session_factory() as session:
        await _clear(session)

        haircut = Service(name="Стрижка", duration_minutes=30)
        massage = Service(name="Массаж спины", duration_minutes=90)
        manicure = Service(name="Маникюр", duration_minutes=60)
        pedicure = Service(name="Педикюр", duration_minutes=60)
        coloring = Service(name="Окрашивание", duration_minutes=120)
        styling = Service(name="Укладка", duration_minutes=45)
        session.add_all([haircut, massage, manicure, pedicure, coloring, styling])
        await session.flush()

        anna = Master(name="Анна")
        boris = Master(name="Борис")
        vera = Master(name="Вера")
        galina = Master(name="Галина")
        denis = Master(name="Денис")
        session.add_all([anna, boris, vera, galina, denis])
        await session.flush()

        session.add_all(
            [
                MasterService(master_id=anna.id, service_id=haircut.id, price=2000),
                MasterService(master_id=anna.id, service_id=massage.id, price=5000),
                MasterService(master_id=anna.id, service_id=coloring.id, price=7000),
                MasterService(master_id=boris.id, service_id=haircut.id, price=1200),
                MasterService(master_id=boris.id, service_id=manicure.id, price=1800),
                MasterService(master_id=boris.id, service_id=styling.id, price=1500),
                MasterService(master_id=vera.id, service_id=haircut.id, price=800),
                MasterService(master_id=vera.id, service_id=manicure.id, price=1000),
                MasterService(master_id=galina.id, service_id=massage.id, price=4500),
                MasterService(master_id=galina.id, service_id=pedicure.id, price=2500),
                MasterService(master_id=denis.id, service_id=coloring.id, price=6000),
                MasterService(master_id=denis.id, service_id=styling.id, price=1300),
                MasterService(master_id=denis.id, service_id=haircut.id, price=1000),
            ]
        )

        for master in (anna, vera, denis):
            for weekday in range(5):  # Mon-Fri
                session.add(
                    WorkingHours(
                        master_id=master.id,
                        weekday=weekday,
                        start_time=time(10, 0),
                        end_time=time(18, 0),
                        valid_from=EPOCH,
                    )
                )
        for weekday in range(1, 6):  # Tue-Sat, different schedule on purpose
            session.add(
                WorkingHours(
                    master_id=galina.id, weekday=weekday, start_time=time(9, 0), end_time=time(17, 0), valid_from=EPOCH
                )
            )

        # Boris's hours change in three weeks: current 10-18 stays valid until then, after which
        # he switches to 11-19. Both rows stay in the table, so past/near-term weeks keep showing
        # the schedule that was actually in effect.
        schedule_change_date = date.today() + timedelta(weeks=3)
        for weekday in range(5):  # Mon-Fri
            session.add(
                WorkingHours(
                    master_id=boris.id,
                    weekday=weekday,
                    start_time=time(10, 0),
                    end_time=time(18, 0),
                    valid_from=EPOCH,
                )
            )
            session.add(
                WorkingHours(
                    master_id=boris.id,
                    weekday=weekday,
                    start_time=time(11, 0),
                    end_time=time(19, 0),
                    valid_from=schedule_change_date,
                )
            )

        next_monday = _next_weekday(0)
        next_tuesday = _next_weekday(1)
        next_wednesday = _next_weekday(2)

        # Anna takes a day off next Monday.
        session.add(ScheduleException(master_id=anna.id, date=next_monday, is_day_off=True))
        # Boris works a short day next Wednesday.
        session.add(
            ScheduleException(
                master_id=boris.id,
                date=next_wednesday,
                is_day_off=False,
                start_time=time(10, 0),
                end_time=time(14, 0),
            )
        )

        session.add_all(
            [
                # Anna has a busy next Tuesday (two real-length appointments, with gaps between them)
                # -> noticeably more loaded than the others despite her priciest services.
                Booking(
                    master_id=anna.id,
                    service_id=massage.id,
                    start_time=datetime.combine(next_tuesday, time(10, 0)),
                    end_time=datetime.combine(next_tuesday, time(11, 30)),
                    status="confirmed",
                ),
                Booking(
                    master_id=anna.id,
                    service_id=coloring.id,
                    start_time=datetime.combine(next_tuesday, time(13, 0)),
                    end_time=datetime.combine(next_tuesday, time(15, 0)),
                    status="confirmed",
                ),
                # Vera has two short appointments next Monday, with a gap between them.
                Booking(
                    master_id=vera.id,
                    service_id=haircut.id,
                    start_time=datetime.combine(next_monday, time(10, 0)),
                    end_time=datetime.combine(next_monday, time(10, 30)),
                    status="confirmed",
                ),
                Booking(
                    master_id=vera.id,
                    service_id=manicure.id,
                    start_time=datetime.combine(next_monday, time(11, 30)),
                    end_time=datetime.combine(next_monday, time(12, 30)),
                    status="confirmed",
                ),
                # A cancelled booking should not count against load.
                Booking(
                    master_id=denis.id,
                    service_id=coloring.id,
                    start_time=datetime.combine(next_monday, time(10, 0)),
                    end_time=datetime.combine(next_monday, time(12, 0)),
                    status="cancelled",
                ),
            ]
        )
        # Boris and Galina stay fully free for contrast.

        await session.commit()
        print(
            "Seeded: "
            f"masters={[anna.id, boris.id, vera.id, galina.id, denis.id]} "
            f"services={[haircut.id, massage.id, manicure.id, pedicure.id, coloring.id, styling.id]} "
            f"next_monday={next_monday} next_tuesday={next_tuesday} next_wednesday={next_wednesday} "
            f"boris_schedule_change={schedule_change_date}"
        )


if __name__ == "__main__":
    asyncio.run(seed())
