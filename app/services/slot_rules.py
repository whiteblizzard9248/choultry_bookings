# app/services/slot_rules.py

from collections.abc import Iterable
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking
from app.models.booking_item import BookingItem
from app.models.time_slot import TimeSlot


class SlotRuleEngine:

    @staticmethod
    def build_slot_lookup(
        slots: Iterable[TimeSlot]
    ) -> dict[str, int]:

        return {
            slot.name.strip().lower(): slot.id
            for slot in slots
        }

    @staticmethod
    def apply_availability_rules(
        slots: Iterable[TimeSlot],
        booked_slot_ids: set[int],
    ) -> dict[int, bool]:

        slot_lookup = SlotRuleEngine.build_slot_lookup(slots)

        morning_id = slot_lookup.get("morning")
        evening_id = slot_lookup.get("evening")
        full_day_id = slot_lookup.get("full day")

        full_day_booked = (
            full_day_id is not None
            and full_day_id in booked_slot_ids
        )

        partial_booked = any(
            slot_id in booked_slot_ids
            for slot_id in [morning_id, evening_id]
            if slot_id is not None
        )

        availability: dict[int, bool] = {}

        for slot in slots:

            available = slot.id not in booked_slot_ids

            slot_name = slot.name.strip().lower()

            # -----------------------------
            # Full day blocks everything
            # -----------------------------
            if full_day_booked:
                available = False

            # -----------------------------
            # Partial slot blocks full day
            # -----------------------------
            elif (
                slot_name == "full day"
                and partial_booked
            ):
                available = False

            availability[slot.id] = available

        return availability

    @staticmethod
    def validate_booking_conflict(
        slots: Iterable[TimeSlot],
        existing_booked_slot_ids: set[int],
        requested_slot_id: int,
    ) -> bool:

        availability = SlotRuleEngine.apply_availability_rules(
            slots,
            existing_booked_slot_ids,
        )

        return availability.get(requested_slot_id, False)
    
    @staticmethod
    async def validate_booking_availability(
    db: AsyncSession,
    *,
    hall_id: int,
    dates: list,
    requested_slot_id: int,
    exclude_booking_id: int | None = None,):

        # -----------------------------
        # Fetch all slots
        # -----------------------------
        slot_result = await db.execute(
            select(TimeSlot)
        )

        slots = slot_result.scalars().all()

        for booking_date in dates:

            # -----------------------------
            # Existing bookings
            # -----------------------------
            query = (
                select(BookingItem.time_slot_id)
                .join(Booking)
                .where(
                    BookingItem.hall_id == hall_id,
                    BookingItem.booking_date == booking_date,
                )
            )

            # -----------------------------
            # Exclude current booking
            # -----------------------------
            if exclude_booking_id is not None:
                query = query.where(
                    BookingItem.booking_id != exclude_booking_id
                )

            result = await db.execute(query)

            booked_slot_ids = set(
                result.scalars().all()
            )

            # -----------------------------
            # Apply rule engine
            # -----------------------------
            allowed = SlotRuleEngine.validate_booking_conflict(
                slots,
                booked_slot_ids,
                requested_slot_id,
            )

            if not allowed:
                raise HTTPException(
                    409,
                    f"Time slot unavailable for {booking_date}"
                )