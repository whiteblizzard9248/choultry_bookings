from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.time_slot import TimeSlot
from app.models.booking_item import BookingItem
from app.models.blocked_date import BlockedDate
from app.services.slot_rules import SlotRuleEngine


class AvailabilityService:

    @staticmethod
    async def get_day_availability(
        db: AsyncSession,
        hall_id: int,
        target_date
    ):
        # -----------------------------
        # 1. Check blocked date
        # -----------------------------
        blocked_result = await db.execute(
            select(BlockedDate).where(
                BlockedDate.hall_id == hall_id,
                BlockedDate.blocked_date == target_date
            )
        )

        is_blocked = blocked_result.scalar_one_or_none() is not None

        # -----------------------------
        # 2. Get all slots
        # -----------------------------
        slot_result = await db.execute(select(TimeSlot))
        slots = slot_result.scalars().all()

        # -----------------------------
        # 3. Get booked slots
        # -----------------------------
        booked_result = await db.execute(
            select(BookingItem.time_slot_id).where(
                BookingItem.hall_id == hall_id,
                BookingItem.booking_date == target_date
            )
        )

        booked_slot_ids = set(booked_result.scalars().all())

        # -----------------------------
        # 4. Build response
        # -----------------------------
        response_slots = []

        slot_availability = SlotRuleEngine.apply_availability_rules(slots,booked_slot_ids)

        for slot in slots:
            available = (slot_availability.get(slot.id, False)and not is_blocked)

            response_slots.append({
                "time_slot_id": slot.id,
                "name": slot.name,
                "available": available
            })

        return {
            "hall_id": hall_id,
            "date": target_date,
            "is_blocked": is_blocked,
            "slots": response_slots
        }
    
    @staticmethod
    async def get_range_availability(
        db: AsyncSession,
        hall_id: int,
        start_date: date,
        end_date: date
    ):
        # -----------------------------
        # 1. Fetch all time slots
        # -----------------------------
        slot_result = await db.execute(select(TimeSlot))
        slots = slot_result.scalars().all()

        slot_map = {s.id: s.name for s in slots}

        # -----------------------------
        # 2. Fetch blocked dates
        # -----------------------------
        blocked_result = await db.execute(
            select(BlockedDate.blocked_date).where(
                BlockedDate.hall_id == hall_id,
                BlockedDate.blocked_date >= start_date,
                BlockedDate.blocked_date <= end_date
            )
        )
        blocked_dates = set(blocked_result.scalars().all())

        # -----------------------------
        # 3. Fetch bookings
        # -----------------------------
        booking_result = await db.execute(
            select(
                BookingItem.booking_date,
                BookingItem.time_slot_id
            ).where(
                BookingItem.hall_id == hall_id,
                BookingItem.booking_date >= start_date,
                BookingItem.booking_date <= end_date
            )
        )

        bookings_map = {}

        for booking_date, slot_id in booking_result.all():
            bookings_map.setdefault(booking_date, set()).add(slot_id)

        # -----------------------------
        # 4. Build calendar
        # -----------------------------
        current = start_date
        days = []

        total_slots = len(slot_map)

        while current <= end_date:

            is_blocked = current in blocked_dates
            booked_slots = bookings_map.get(current, set())

            slot_list = []
            slot_availability = SlotRuleEngine.apply_availability_rules(slots,booked_slots)

            for slot_id, name in slot_map.items():
                available = (slot_availability.get(slot_id, False) and not is_blocked)

                slot_list.append({
                    "time_slot_id": slot_id,
                    "name": name,
                    "available": available
                })

            fully_booked = is_blocked or (len(booked_slots) == total_slots)

            days.append({
                "date": current,
                "is_blocked": is_blocked,
                "fully_booked": fully_booked,
                "slots": slot_list
            })

            current += timedelta(days=1)

        return {
            "hall_id": hall_id,
            "range": {
                "start": start_date,
                "end": end_date
            },
            "days": days
        }
