from pydantic import BaseModel, Field, field_validator
from typing import Optional

from app.schemas.enums import PersonRole


class BookingPersonBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    role: PersonRole

    id_proof_type: Optional[str] = None
    id_proof_number: Optional[str] = None
    id_proof_file: Optional[str] = None


class BookingPersonCreate(BookingPersonBase):

    @field_validator("id_proof_number")
    @classmethod
    def validate_aadhar_format(cls, v):
        if v is None:
            return v

        # basic check: 12 digits
        if not (v.isdigit() and len(v) == 12):
            raise ValueError("Invalid Aadhaar format")
        return v


class BookingPersonResponse(BookingPersonBase):
    id: int

    class Config:
        from_attributes = True