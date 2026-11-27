from fastapi import APIRouter
from sqlalchemy import select

from app.core.database import DbSession
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemRead

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/items", response_model=list[ItemRead])
async def list_items(db: DbSession) -> list[Item]:
    result = await db.execute(select(Item).order_by(Item.id))
    return list(result.scalars().all())


@router.post("/items", response_model=ItemRead, status_code=201)
async def create_item(payload: ItemCreate, db: DbSession) -> Item:
    item = Item(title=payload.title)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item
