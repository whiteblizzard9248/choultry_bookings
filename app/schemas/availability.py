from datetime import date

from pydantic import BaseModel


class TimeSlotAvailability(BaseModel):
    time_slot_id: int
    name: str
    available: bool

class AvailabilityResponse(BaseModel):
    hall_id: int
    date: date
    is_blocked: bool
    slots: list[TimeSlotAvailability]

class SlotAvailability(BaseModel):
    time_slot_id: int
    name: str
    available: bool

class DayAvailability(BaseModel):
    date: date
    is_blocked: bool
    fully_booked: bool
    slots: list[SlotAvailability]

class RangeAvailabilityResponse(BaseModel):
    hall_id: int
    range: dict
    days: list[DayAvailability]