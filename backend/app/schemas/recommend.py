from datetime import date, datetime

from pydantic import BaseModel, field_validator


class RecommendRequest(BaseModel):
    service_id: int | None = None
    master_ids: list[int] | None = None
    dates: list[date] | None = None

    @field_validator("dates")
    @classmethod
    def dates_not_in_the_past(cls, value: list[date] | None) -> list[date] | None:
        if value is None:
            return value
        today = date.today()
        if any(d < today for d in value):
            raise ValueError("dates must not be in the past")
        return value


class MasterOut(BaseModel):
    id: int
    name: str


class ServiceOut(BaseModel):
    id: int
    name: str
    duration_minutes: int
    price: float


class RecommendResponse(BaseModel):
    master: MasterOut | None
    service: ServiceOut | None
    slots: list[datetime]
    reason: str | None = None
