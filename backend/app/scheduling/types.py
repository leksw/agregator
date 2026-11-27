from dataclasses import dataclass
from datetime import date, datetime, time


@dataclass(frozen=True)
class ServiceInfo:
    id: int
    name: str
    duration_minutes: int
    price: float


@dataclass(frozen=True)
class MasterInfo:
    id: int
    name: str


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime

    @property
    def minutes(self) -> float:
        return (self.end - self.start).total_seconds() / 60


@dataclass(frozen=True)
class WeeklyRule:
    weekday: int  # 0=Monday .. 6=Sunday
    start: time
    end: time
    valid_from: date


@dataclass(frozen=True)
class DayOverride:
    is_day_off: bool
    start: time | None
    end: time | None


@dataclass(frozen=True)
class BookingView:
    start: datetime
    end: datetime
    service_name: str
