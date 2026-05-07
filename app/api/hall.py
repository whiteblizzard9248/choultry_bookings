# app/api/routes/hall.py

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.hall import (
    HallCreate,
    HallUpdate,
    HallResponse,
)
from app.schemas.pagination import PaginatedResponse
from app.services.hall_service import HallService

router = APIRouter(prefix="/halls", tags=["Halls"])


@router.post("/", response_model=HallResponse)
async def create_hall(
    payload: HallCreate,
    db: AsyncSession = Depends(get_db),
):
    return await HallService.create(db, payload)


@router.get("/", response_model=PaginatedResponse[HallResponse])
async def list_halls(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(20, le=100),
    offset: int = Query(0),
    search: str | None = None,
    min_capacity: int | None = None,
):
    return await HallService.list(
        db,
        limit=limit,
        offset=offset,
        search=search,
        min_capacity=min_capacity,
    )


@router.get("/{hall_id}", response_model=HallResponse)
async def get_hall(
    hall_id: int,
    db: AsyncSession = Depends(get_db),
):
    hall = await HallService.get(db, hall_id)

    if not hall:
        raise HTTPException(404, "Hall not found")

    return hall


@router.put("/{hall_id}", response_model=HallResponse)
async def update_hall(
    hall_id: int,
    payload: HallUpdate,
    db: AsyncSession = Depends(get_db),
):
    hall = await HallService.get(db, hall_id)

    if not hall:
        raise HTTPException(404, "Hall not found")

    return await HallService.update(db, hall, payload)


@router.delete("/{hall_id}")
async def delete_hall(
    hall_id: int,
    db: AsyncSession = Depends(get_db),
):
    hall = await HallService.get(db, hall_id)

    if not hall:
        raise HTTPException(404, "Hall not found")

    await HallService.delete(db, hall)

    return {"message": "Hall deleted"}