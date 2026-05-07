# app/schemas/hall.py

from pydantic import BaseModel
from typing import Optional


class HallCreate(BaseModel):
    name: str
    location: Optional[str] = None
    capacity: Optional[int] = None
    description: Optional[str] = None


class HallUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    description: Optional[str] = None


class HallResponse(BaseModel):
    id: int
    name: str
    location: Optional[str]
    capacity: Optional[int]
    description: Optional[str]

    class Config:
        from_attributes = True