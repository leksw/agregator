from datetime import date, time
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Index, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.master import Master


class WorkingHours(Base):
    """Recurring weekly schedule for a master. weekday: 0=Monday .. 6=Sunday.

    `valid_from` lets a master's schedule change over time: several rows can share the same
    weekday with different `valid_from` dates, and the one with the latest `valid_from` that
    is still <= the date being looked up is the one in effect (older rows stay in the table,
    so past weeks keep showing the schedule that was actually in effect then).
    """

    __tablename__ = "working_hours"
    __table_args__ = (Index("ix_working_hours_master_id", "master_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    master_id: Mapped[int] = mapped_column(ForeignKey("masters.id"), nullable=False)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)

    master: Mapped["Master"] = relationship(back_populates="working_hours")
