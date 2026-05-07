from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date

from app.core.database import get_db
from app.services.availability_service import AvailabilityService
from app.schemas.availability import AvailabilityResponse, RangeAvailabilityResponse

router = APIRouter(prefix="/availability", tags=["Availability"])


@router.get("", response_model=AvailabilityResponse)
async def get_availability(
    hall_id: int = Query(...),
    date_value: date = Query(..., alias="date"),
    db: AsyncSession = Depends(get_db),
):
    return await AvailabilityService.get_day_availability(
        db,
        hall_id,
        date_value
    )

@router.get("/range", response_model=RangeAvailabilityResponse)
async def get_range_availability(
    hall_id: int = Query(...),
    start: date = Query(...),
    end: date = Query(...),
    db: AsyncSession = Depends(get_db),
):
    if start > end:
        from fastapi import HTTPException
        raise HTTPException(400, "Invalid date range")

    return await AvailabilityService.get_range_availability(
        db,
        hall_id,
        start,
        end
    )