# app/services/hall_service.py

from sqlalchemy import select, func
from app.models.hall import Hall


class HallService:

    @staticmethod
    async def create(db, payload):
        hall = Hall(**payload.model_dump())

        db.add(hall)
        await db.commit()
        await db.refresh(hall)

        return hall

    @staticmethod
    async def get(db, hall_id: int):
        return await db.get(Hall, hall_id)

    @staticmethod
    async def update(db, hall, payload):
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(hall, key, value)

        await db.commit()
        await db.refresh(hall)

        return hall

    @staticmethod
    async def delete(db, hall):
        await db.delete(hall)
        await db.commit()

    @staticmethod
    async def list(
        db,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        min_capacity: int | None = None,
    ):

        query = select(Hall)

        if search:
            query = query.where(Hall.name.ilike(f"%{search}%"))

        if min_capacity:
            query = query.where(Hall.capacity >= min_capacity)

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