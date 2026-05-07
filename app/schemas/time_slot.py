# app/schemas/time_slot.py

from pydantic import BaseModel


class TimeSlotCreate(BaseModel):
    name: str


class TimeSlotUpdate(BaseModel):
    name: str


class TimeSlotResponse(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True