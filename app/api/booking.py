from datetime import date

from fastapi import APIRouter, Depends, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.booking import Booking
from app.schemas.booking import (
    BookingCreate,
    BookingUpdate,
    BookingResponse,
    BookingCreateResponse,
)
from app.schemas.enums import BookingStatus, PersonRole
from app.schemas.pagination import PaginatedResponse
from app.services.booking_query_service import BookingQueryService
from app.services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["Bookings"])


# -----------------------------
# CREATE
# -----------------------------
@router.post("/", response_model=BookingCreateResponse)
async def create_booking(
    payload: BookingCreate,
    db: AsyncSession = Depends(get_db),
):
    booking = await BookingService.create(db, payload)
    return {"id": booking.id, "message": "Booking created"}


# -----------------------------
# GET LIST
# -----------------------------
@router.get("", response_model=PaginatedResponse[BookingResponse])
async def list_all_bookings(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(10, gt=0, le=100),
    offset: int = Query(0),
    status: BookingStatus | None = None,
    hall_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
):
    return await BookingQueryService.list(
        db,
        limit=limit,
        offset=offset,
        status=status,
        hall_id=hall_id,
        from_date=from_date,
        to_date=to_date,
    )


# -----------------------------
# GET SINGLE
# -----------------------------
@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(booking_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(
            selectinload(Booking.items),
            selectinload(Booking.persons),
        )
    )

    booking = result.scalar_one_or_none()

    if not booking:
        from fastapi import HTTPException
        raise HTTPException(404, "Booking not found")

    return booking


# -----------------------------
# UPDATE
# -----------------------------
@router.put("/{booking_id}", response_model=BookingCreateResponse)
async def update_booking(
    booking_id: int,
    payload: BookingUpdate,
    db: AsyncSession = Depends(get_db),
):
    booking = await BookingService.update(db, booking_id, payload)
    return {"id": booking.id, "message": "Booking updated"}


# -----------------------------
# CONFIRM
# -----------------------------
@router.post("/{booking_id}/confirm", response_model=BookingCreateResponse)
async def confirm_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
):
    booking = await BookingService.confirm(db, booking_id)
    return {"id": booking.id, "message": "Booking confirmed"}


# -----------------------------
# CANCEL
# -----------------------------
@router.post("/{booking_id}/cancel", response_model=BookingCreateResponse)
async def cancel_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
):
    booking = await BookingService.cancel(db, booking_id)
    return {"id": booking.id, "message": "Booking cancelled"}


# -----------------------------
# AADHAAR UPLOAD
# -----------------------------
@router.post("/{booking_id}/aadhaar/{role}", response_model=BookingCreateResponse)
async def upload_aadhaar(
    booking_id: int,
    role: PersonRole,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    booking = await BookingService.attach_aadhaar(
        db=db,
        booking_id=booking_id,
        role=role,
        file=file,
    )

    return {"id": booking.id, "message": "Aadhaar processed"}

@router.post("/{booking_id}/aadhaar/{role}/async")
async def upload_aadhaar_async(
    booking_id: int,
    role: PersonRole,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService.attach_aadhaar_async(
        db,
        booking_id,
        role,
        file
    )


@router.get("/v2/", response_model=PaginatedResponse[BookingResponse])
async def list_bookings(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(10, gt=0, le=100),
    offset: int = Query(0),
    status: BookingStatus | None = None,
    hall_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
):
    return await BookingQueryService.list(
        db,
        limit=limit,
        offset=offset,
        status=status,
        hall_id=hall_id,
        from_date=from_date,
        to_date=to_date,
    )