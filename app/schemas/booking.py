from pydantic import BaseModel, Field, model_validator
from typing import List, Optional
from datetime import date, datetime

from app.schemas.enums import BookingType, PersonRole
from app.schemas.booking_person import BookingPersonCreate, BookingPersonResponse


class BookingCreate(BaseModel):
    customer_id: int

    booking_type: BookingType

    hall_id: int
    time_slot_id: int

    dates: List[date] = Field(..., min_length=1)

    persons: List[BookingPersonCreate] = Field(default_factory=list)
    
class BookingItemResponse(BaseModel):
    hall_id: int
    booking_date: date
    time_slot_id: int

    class Config:
        from_attributes = True


class BookingResponse(BaseModel):
    id: int
    customer_id: int
    booking_type: BookingType
    status: str
    created_at: datetime

    items: List[BookingItemResponse]
    persons: List[BookingPersonResponse]

    class Config:
        from_attributes = True

class BookingCreateResponse(BaseModel):
    id: int
    message: str = "Booking created successfully"

class BookingUpdate(BaseModel):
    booking_type: BookingType
    hall_id: int
    time_slot_id: int
    dates: list[date]
    persons: Optional[list[BookingPersonCreate]] = None
