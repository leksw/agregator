from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query

from app.repositories.catalog_repository import CatalogRepositoryDep
from app.repositories.scheduling_repository import SchedulingRepositoryDep
from app.scheduling.recommend import recommend_master
from app.scheduling.schedule_view import build_schedule
from app.schemas.catalog import MasterListItem, ServiceListItem
from app.schemas.recommend import (
    MasterOut,
    RecommendRequest,
    RecommendResponse,
    ServiceOut,
)
from app.schemas.schedule import (
    BookingOut,
    MasterScheduleOut,
    ScheduleDayOut,
    WorkingWindowOut,
)

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/masters", response_model=list[MasterListItem])
async def list_masters(repo: CatalogRepositoryDep) -> list[MasterListItem]:
    masters = await repo.list_active_masters()
    return [MasterListItem(id=m.id, name=m.name) for m in masters]


@router.get("/services", response_model=list[ServiceListItem])
async def list_services(repo: CatalogRepositoryDep) -> list[ServiceListItem]:
    services = await repo.list_services()
    return [ServiceListItem(id=s.id, name=s.name, duration_minutes=s.duration_minutes) for s in services]


@router.get("/schedule", response_model=list[MasterScheduleOut])
async def schedule(
    repo: SchedulingRepositoryDep,
    date_from: date | None = None,
    date_to: date | None = None,
    master_ids: Annotated[list[int] | None, Query()] = None,
) -> list[MasterScheduleOut]:
    if date_from is None:
        today = date.today()
        date_from = today - timedelta(days=today.weekday())
    if date_to is None:
        date_to = date_from + timedelta(days=6)

    schedules = await build_schedule(repo, master_ids, date_from, date_to)
    return [
        MasterScheduleOut(
            master=MasterOut(id=s.master.id, name=s.master.name),
            days=[
                ScheduleDayOut(
                    date=d.day,
                    working=[WorkingWindowOut(start=w.start.time(), end=w.end.time()) for w in d.working],
                    bookings=[
                        BookingOut(start=b.start, end=b.end, service_name=b.service_name) for b in d.bookings
                    ],
                )
                for d in s.days
            ],
        )
        for s in schedules
    ]


@router.post("/recommendations", response_model=RecommendResponse)
async def recommend(payload: RecommendRequest, repo: SchedulingRepositoryDep) -> RecommendResponse:
    result = await recommend_master(repo, payload.service_id, payload.master_ids, payload.dates)
    return RecommendResponse(
        master=MasterOut(**result.master.__dict__) if result.master else None,
        service=ServiceOut(**result.service.__dict__) if result.service else None,
        slots=result.slots,
        reason=result.reason,
    )
