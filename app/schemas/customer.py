# app/schemas/customer.py

from pydantic import BaseModel, EmailStr
from typing import Optional


class CustomerCreate(BaseModel):
    fullname: str
    phone: str
    email: Optional[EmailStr] = None


class CustomerUpdate(BaseModel):
    fullname: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None


class CustomerResponse(BaseModel):
    id: int
    fullname: str
    phone: str
    email: Optional[str]

    class Config:
        from_attributes = True