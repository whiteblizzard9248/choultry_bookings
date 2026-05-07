# app/services/time_slot_service.py

from sqlalchemy import select, func
from app.models.time_slot import TimeSlot


class TimeSlotService:

    @staticmethod
    async def create(db, payload):
        item = TimeSlot(**payload.model_dump())

        db.add(item)
        await db.commit()
        await db.refresh(item)

        return item

    @staticmethod
    async def get(db, item_id: int):
        return await db.get(TimeSlot, item_id)

    @staticmethod
    async def update(db, item, payload):
        item.name = payload.name

        await db.commit()
        await db.refresh(item)

        return item

    @staticmethod
    async def delete(db, item):
        await db.delete(item)
        await db.commit()

    @staticmethod
    async def list(db, limit: int, offset: int, search: str | None = None):

        query = select(TimeSlot)

        if search:
            query = query.where(TimeSlot.name.ilike(f"%{search}%"))

        total = (
            await db.execute(
                select(func.count()).select_from(query.subquery())
            )
        ).scalar()

        result = await db.execute(
            query.limit(limit).offset(offset)
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": result.scalars().all()
        }