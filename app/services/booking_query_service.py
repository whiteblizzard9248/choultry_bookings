from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.models.booking import Booking
from app.models.booking_item import BookingItem


class BookingQueryService:

    @staticmethod
    async def list(
        db,
        *,
        limit: int,
        offset: int,
        status=None,
        hall_id=None,
        from_date=None,
        to_date=None,
    ):
        query = select(Booking).options(
            selectinload(Booking.items),
            selectinload(Booking.persons),
        )

        # -----------------------------
        # FILTERS
        # -----------------------------
        if status:
            query = query.where(Booking.status == status)

        if hall_id or from_date or to_date:
            query = query.join(BookingItem)

            if hall_id:
                query = query.where(BookingItem.hall_id == hall_id)

            if from_date:
                query = query.where(BookingItem.booking_date >= from_date)

            if to_date:
                query = query.where(BookingItem.booking_date <= to_date)

        # -----------------------------
        # COUNT (separate query)
        # -----------------------------
        count_query = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_query)).scalar()

        # -----------------------------
        # PAGINATION
        # -----------------------------
        query = query.limit(limit).offset(offset)

        result = await db.execute(query)
        items = result.scalars().unique().all()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": items
        }