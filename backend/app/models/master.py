from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.master_service import MasterService
    from app.models.schedule_exception import ScheduleException
    from app.models.working_hours import WorkingHours


class Master(Base):
    __tablename__ = "masters"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    services: Mapped[list["MasterService"]] = relationship(back_populates="master")
    working_hours: Mapped[list["WorkingHours"]] = relationship(back_populates="master")
    schedule_exceptions: Mapped[list["ScheduleException"]] = relationship(back_populates="master")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="master")
