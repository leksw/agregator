from datetime import date, datetime, time

from pydantic import BaseModel

from app.schemas.recommend import MasterOut


class WorkingWindowOut(BaseModel):
    start: time
    end: time


class BookingOut(BaseModel):
    start: datetime
    end: datetime
    service_name: str


class ScheduleDayOut(BaseModel):
    date: date
    working: list[WorkingWindowOut]
    bookings: list[BookingOut]


class MasterScheduleOut(BaseModel):
    master: MasterOut
    days: list[ScheduleDayOut]
