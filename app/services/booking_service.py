from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from datetime import datetime, UTC
from fastapi import HTTPException, UploadFile
import os
import uuid

from app.core.queue import aadhaar_queue
from app.jobs.aadhar_job import process_aadhaar_job
from app.models.aadhaar_job import AadhaarJob
from app.models.booking import Booking
from app.models.booking_item import BookingItem
from app.models.booking_person import BookingPerson
from app.models.blocked_date import BlockedDate

from app.models.time_slot import TimeSlot
from app.schemas.booking import BookingCreate, BookingUpdate
from app.schemas.enums import BookingStatus, BookingType, PersonRole

from app.services.eaadhar_reader import find_qr_in_pdf
from app.services.slot_rules import SlotRuleEngine
from app.utils.validate_aadhar import mask_aadhaar

# -----------------------------
# UTILITIES
# -----------------------------


async def save_upload(file: UploadFile) -> str:
    ext = str(file.filename).split(".")[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    path = f"./uploads/{filename}"

    os.makedirs("./uploads", exist_ok=True)

    with open(path, "wb") as f:
        f.write(await file.read())

    return path


# -----------------------------
# VALIDATION LAYER
# -----------------------------
async def check_blocked_dates(db: AsyncSession, hall_id: int, dates: list):
    result = await db.execute(
        select(BlockedDate).where(
            BlockedDate.hall_id == hall_id, BlockedDate.blocked_date.in_(dates)
        )
    )
    if result.scalars().first():
        raise HTTPException(400, "One or more dates are blocked")


async def check_availability(
    db: AsyncSession, hall_id: int, dates: list, time_slot_id: int
):
    result = await db.execute(
        select(BookingItem).where(
            BookingItem.hall_id == hall_id,
            BookingItem.booking_date.in_(dates),
            BookingItem.time_slot_id == time_slot_id,
        )
    )
    if result.scalars().first():
        raise HTTPException(409, "Slot already booked")


def validate_status_transition(current: BookingStatus, target: BookingStatus):
    allowed = {
        BookingStatus.DRAFT: [BookingStatus.CONFIRMED, BookingStatus.CANCELLED],
        BookingStatus.CONFIRMED: [BookingStatus.COMPLETED, BookingStatus.CANCELLED],
    }

    if target not in allowed.get(current, []):
        raise HTTPException(400, f"Invalid status transition: {current} → {target}")


def validate_marriage(persons: list[BookingPerson]):
    bride = next((p for p in persons if p.role == PersonRole.BRIDE), None)
    groom = next((p for p in persons if p.role == PersonRole.GROOM), None)

    if not bride or not groom:
        raise HTTPException(400, "Bride and Groom required")

    for p in [bride, groom]:
        if not p.id_proof_number:
            raise HTTPException(400, "Aadhaar required for bride and groom")


# -----------------------------
# SERVICE
# -----------------------------
class BookingService:

    # -----------------------------
    # CREATE
    # -----------------------------
    @staticmethod
    async def create(
        db: AsyncSession, payload: BookingCreate, created_by: int | None = None
    ):

        async with db.begin():

            await check_blocked_dates(db, payload.hall_id, payload.dates)
            await SlotRuleEngine.validate_booking_availability(
                db,
                hall_id=payload.hall_id,
                dates=payload.dates,
                requested_slot_id=payload.time_slot_id,
            )
            created_by = 0 if created_by is None else created_by
            booking = Booking(
                customer_id=payload.customer_id,
                booking_type=payload.booking_type,
                status=BookingStatus.DRAFT,
                updated_by=created_by,
            )

            booking.items = [
                BookingItem(
                    hall_id=payload.hall_id,
                    booking_date=d,
                    time_slot_id=payload.time_slot_id,
                )
                for d in payload.dates
            ]

            booking.persons = [
                BookingPerson(
                    role=p.role,
                    full_name=p.full_name,
                    id_proof_type=p.id_proof_type,
                    id_proof_number=p.id_proof_number,
                    id_proof_file=p.id_proof_file,
                )
                for p in payload.persons
            ]

            db.add(booking)
            await db.flush()

            return booking

    # -----------------------------
    # UPDATE
    # -----------------------------
    @staticmethod
    async def update(
        db: AsyncSession,
        booking_id: int,
        payload: BookingUpdate,
        updated_by: int | None = None,
    ):

        async with db.begin():

            result = await db.execute(
                select(Booking)
                .where(Booking.id == booking_id)
                .options(selectinload(Booking.items), selectinload(Booking.persons))
                .with_for_update()
            )

            booking = result.scalar_one_or_none()

            if not booking:
                raise HTTPException(404, "Booking not found")

            if booking.status == BookingStatus.CANCELLED:
                raise HTTPException(400, "Cannot update cancelled booking")

            await check_blocked_dates(db, payload.hall_id, payload.dates)
            await SlotRuleEngine.validate_booking_availability(
                db,
                hall_id=payload.hall_id,
                dates=payload.dates,
                requested_slot_id=payload.time_slot_id,
                exclude_booking_id=booking.id,
            )

            booking.booking_type = payload.booking_type
            booking.updated_at = datetime.now(UTC)
            booking.updated_by = updated_by or booking.updated_by

            booking.items = [
                BookingItem(
                    hall_id=payload.hall_id,
                    booking_date=d,
                    time_slot_id=payload.time_slot_id,
                )
                for d in payload.dates
            ]

            if payload.persons is not None:
                booking.persons = [
                    BookingPerson(
                        role=p.role,
                        full_name=p.full_name,
                        id_proof_type=p.id_proof_type,
                        id_proof_number=p.id_proof_number,
                        id_proof_file=p.id_proof_file,
                    )
                    for p in payload.persons
                ]

            await db.flush()

            return booking

    # -----------------------------
    # AADHAAR INGESTION
    # -----------------------------
    @staticmethod
    async def attach_aadhaar(
        db: AsyncSession, booking_id: int, role: PersonRole, file: UploadFile
    ):

        async with db.begin():

            result = await db.execute(
                select(Booking)
                .where(Booking.id == booking_id)
                .options(selectinload(Booking.persons))
                .with_for_update()
            )

            booking = result.scalar_one_or_none()

            if not booking:
                raise HTTPException(404, "Booking not found")

            if booking.booking_type != BookingType.MARRIAGE:
                raise HTTPException(400, "Aadhaar only required for marriage")

            file_path = await save_upload(file)

            data = find_qr_in_pdf(file_path)

            if not data or "Aadhaar_Number" not in data:
                raise HTTPException(400, "Failed to extract Aadhaar")

            aadhaar = mask_aadhaar(data["Aadhaar_Number"])

            if any(p.id_proof_number == aadhaar for p in booking.persons):
                raise HTTPException(400, "Duplicate Aadhaar")

            existing = {p.role: p for p in booking.persons}

            if role in existing:
                person = existing[role]
                person.full_name = str(data.get("Name"))
                person.id_proof_type = "aadhar"
                person.id_proof_number = aadhaar
                person.id_proof_file = file_path
            else:
                booking.persons.append(
                    BookingPerson(
                        role=role,
                        full_name=data.get("Name"),
                        id_proof_type="aadhar",
                        id_proof_number=aadhaar,
                        id_proof_file=file_path,
                    )
                )

            booking.updated_at = datetime.now(UTC)

            await db.flush()
            return booking

    # -----------------------------
    # CONFIRM
    # -----------------------------
    @staticmethod
    async def confirm(db: AsyncSession, booking_id: int, updated_by: int | None = None):

        async with db.begin():

            result = await db.execute(
                select(Booking)
                .where(Booking.id == booking_id)
                .options(selectinload(Booking.persons))
                .with_for_update()
            )

            booking = result.scalar_one_or_none()

            if not booking:
                raise HTTPException(404, "Booking not found")

            validate_status_transition(booking.status, BookingStatus.CONFIRMED)

            if booking.booking_type == BookingType.MARRIAGE:
                validate_marriage(booking.persons)

            booking.status = BookingStatus.CONFIRMED
            booking.updated_at = datetime.now(UTC)
            booking.updated_by = updated_by or booking.updated_by

            await db.flush()
            return booking

    # -----------------------------
    # CANCEL
    # -----------------------------
    @staticmethod
    async def cancel(db: AsyncSession, booking_id: int, updated_by: int | None = None):

        async with db.begin():

            result = await db.execute(
                select(Booking).where(Booking.id == booking_id).with_for_update()
            )

            booking = result.scalar_one_or_none()

            if not booking:
                raise HTTPException(404, "Booking not found")

            validate_status_transition(booking.status, BookingStatus.CANCELLED)

            booking.status = BookingStatus.CANCELLED
            booking.updated_at = datetime.now(UTC)
            booking.updated_by = updated_by or booking.updated_by

            await db.flush()
            return booking

    @staticmethod
    async def attach_aadhaar_async(db, booking_id, role, file):
        file_path = await save_upload(file)

        job_id = str(uuid.uuid4())

        job = AadhaarJob(
            id=job_id,
            booking_id=booking_id,
            role=role.value,
            status="queued",
            created_at=datetime.now(UTC),
        )

        db.add(job)
        await db.commit()

        aadhaar_queue.enqueue(
            process_aadhaar_job,
            job_id,
            booking_id,
            role.value,
            file_path,
        )

        return {"job_id": job_id, "message": "Aadhaar processing started"}
