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

    # -----------------------------
    # CROSS-FIELD VALIDATION
    # -----------------------------
    @model_validator(mode="after")
    def validate_marriage_rules(self):
        if self.booking_type != BookingType.MARRIAGE:
            return self

        bride = next((p for p in self.persons if p.role == PersonRole.BRIDE), None)
        groom = next((p for p in self.persons if p.role == PersonRole.GROOM), None)

        if not bride or not groom:
            raise ValueError("Bride and Groom are required for marriage booking")

        for person in [bride, groom]:
            if person.id_proof_type != "aadhar" or not person.id_proof_number:
                raise ValueError("Aadhaar is mandatory for bride and groom")

        return self
    
class BookingItemResponse(BaseModel):
    hall_id: int
    date: date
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
