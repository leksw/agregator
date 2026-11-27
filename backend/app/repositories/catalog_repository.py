from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import DbSession
from app.models.master import Master
from app.models.service import Service


class CatalogRepository:
    """Read-only lookups for populating selectors (active masters, all services)."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def list_active_masters(self) -> list[Master]:
        stmt = select(Master).where(Master.is_active.is_(True)).order_by(Master.name)
        result = await self._db.execute(stmt)
        return list(result.scalars().all())

    async def list_services(self) -> list[Service]:
        stmt = select(Service).order_by(Service.name)
        result = await self._db.execute(stmt)
        return list(result.scalars().all())


def get_catalog_repository(db: DbSession) -> CatalogRepository:
    return CatalogRepository(db)


CatalogRepositoryDep = Annotated[CatalogRepository, Depends(get_catalog_repository)]
