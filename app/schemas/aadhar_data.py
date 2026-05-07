from datetime import datetime
from typing import TypedDict, Optional, List, Union

from pydantic import BaseModel


class AadhaarData(TypedDict, total=False):
    Aadhaar_Number: str
    Name: str
    DOB: str
    Gender: str
    Address: str
    error: str


class AadhaarJobResponse(BaseModel):
    id: str
    booking_id: int
    role: str
    status: str

    result: Optional[str]
    error: Optional[str]

    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True