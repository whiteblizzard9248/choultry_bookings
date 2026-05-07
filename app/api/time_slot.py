# app/api/routes/time_slot.py

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.pagination import PaginatedResponse
from app.schemas.time_slot import TimeSlotCreate, TimeSlotResponse, TimeSlotUpdate
from app.services.time_slot_service import TimeSlotService

router = APIRouter(prefix="/time-slots", tags=["Time Slots"])


@router.post("/", response_model=TimeSlotResponse)
async def create_time_slot(
    payload: TimeSlotCreate,
    db: AsyncSession = Depends(get_db),
):
    return await TimeSlotService.create(db, payload)


@router.get("/", response_model=PaginatedResponse[TimeSlotResponse])
async def list_time_slots(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(20, le=100),
    offset: int = Query(0),
    search: str | None = None,
    min_capacity: int | None = None,
):
    return await TimeSlotService.list(
        db,
        limit=limit,
        offset=offset,
        search=search,
    )


@router.get("/{time_slot_id}", response_model=TimeSlotResponse)
async def get_time_slot(
    time_slot_id: int,
    db: AsyncSession = Depends(get_db),
):
    time_slot = await TimeSlotService.get(db, time_slot_id)

    if not time_slot:
        raise HTTPException(404, "Time slot not found")

    return time_slot


@router.put("/{time_slot_id}", response_model=TimeSlotResponse)
async def update_time_slot(
    time_slot_id: int,
    payload: TimeSlotUpdate,
    db: AsyncSession = Depends(get_db),
):
    time_slot = await TimeSlotService.get(db, time_slot_id)

    if not time_slot:
        raise HTTPException(404, "Time slot not found")

    return await TimeSlotService.update(db, time_slot, payload)


@router.delete("/{time_slot_id}")
async def delete_time_slot(
    time_slot_id: int,
    db: AsyncSession = Depends(get_db),
):
    time_slot = await TimeSlotService.get(db, time_slot_id)

    if not time_slot:
        raise HTTPException(404, "Time slot not found")

    await TimeSlotService.delete(db, time_slot)

    return {"message": "Time slot deleted"}