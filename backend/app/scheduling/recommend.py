from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.core.config import get_settings
from app.repositories.scheduling_repository import SchedulingRepository
from app.scheduling.logic import (
    build_working_intervals,
    candidate_services,
    compute_load_percent,
    find_slots,
    rank_masters,
)
from app.scheduling.types import Interval, MasterInfo, ServiceInfo

settings = get_settings()


@dataclass
class RecommendationResult:
    master: MasterInfo | None
    service: ServiceInfo | None
    slots: list[datetime]
    reason: str | None = None


async def recommend_master(
    repo: SchedulingRepository,
    service_id: int | None,
    master_ids: list[int] | None,
    dates: list[date] | None,
) -> RecommendationResult:
    candidates = await repo.get_candidate_masters(service_id, master_ids)
    if not candidates:
        return RecommendationResult(None, None, [], reason="no_matching_masters")

    candidate_ids = [m.id for m in candidates]
    weekly_rules = await repo.get_weekly_rules(candidate_ids)
    service_catalog = await repo.get_service_catalog(candidate_ids, service_id)

    explicit_dates = sorted(set(dates)) if dates else None
    horizon_days = settings.default_search_horizon_days
    now = datetime.now()

    while True:
        window_dates = explicit_dates or _upcoming_dates(horizon_days)
        date_from, date_to = window_dates[0], window_dates[-1]

        overrides = await repo.get_overrides(candidate_ids, date_from, date_to)
        bookings = await repo.get_bookings(candidate_ids, date_from, date_to)

        working_map: dict[int, list[Interval]] = {}
        busy_map: dict[int, list[Interval]] = {}
        ranking_input: list[tuple[MasterInfo, float, float]] = []
        for master in candidates:
            working = build_working_intervals(window_dates, weekly_rules.get(master.id, []), overrides.get(master.id, {}))
            busy = bookings.get(master.id, [])
            working_map[master.id] = working
            busy_map[master.id] = busy
            load = compute_load_percent(working, busy)
            offered = service_catalog.get(master.id, [])
            qualification_price = max((s.price for s in offered), default=0.0)
            ranking_input.append((master, load, qualification_price))

        ranked = rank_masters(ranking_input)

        for master in ranked:
            for service in candidate_services(service_catalog.get(master.id, []), service_id):
                slots = find_slots(
                    working_map[master.id], busy_map[master.id], service.duration_minutes, limit=3, not_before=now
                )
                if slots:
                    return RecommendationResult(master, service, slots)

        if explicit_dates or horizon_days >= settings.max_search_horizon_days:
            return RecommendationResult(None, None, [], reason="no_availability")
        horizon_days = min(horizon_days + settings.search_expand_step_days, settings.max_search_horizon_days)


def _upcoming_dates(horizon_days: int) -> list[date]:
    today = date.today()
    return [today + timedelta(days=i) for i in range(horizon_days)]
