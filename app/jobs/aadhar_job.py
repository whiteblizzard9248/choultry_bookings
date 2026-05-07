# app/jobs/aadhaar_job.py

import asyncio
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from datetime import datetime, UTC

from app.core.database import SessionLocal
from app.jobs.aadhaar_process import run_extractor, run_with_timeout
from app.models.booking import Booking
from app.models.booking_person import BookingPerson
from app.schemas.enums import PersonRole
from app.utils.validate_aadhar import mask_aadhaar

import logging
logger = logging.getLogger(__name__)


async def _process_aadhaar_async(booking_id: int, role: str, file_path: str):
    loop = asyncio.get_running_loop()
    data = await run_with_timeout(
        loop,
        run_extractor,
        file_path,
        timeout=20
    )

    if not data or "Aadhaar_Number" not in data:
        return

    async with SessionLocal() as db:
        async with db.begin():

            result = await db.execute(
                select(Booking)
                .where(Booking.id == booking_id)
                .options(selectinload(Booking.persons))
                .with_for_update()
            )

            booking = result.scalar_one_or_none()

            if not booking:
                return

            aadhaar = mask_aadhaar(data["Aadhaar_Number"])

            existing = {p.role: p for p in booking.persons}

            if role in existing:
                person = existing[PersonRole(role)]
                person.name = str(data.get("Name"))
                person.id_proof_type = "aadhar"
                person.id_proof_number = aadhaar
                person.id_proof_file = file_path
            else:
                booking.persons.append(
                    BookingPerson(
                        role=PersonRole(role),
                        name=str(data.get("Name")),
                        id_proof_type="aadhar",
                        id_proof_number=aadhaar,
                        id_proof_file=file_path
                    )
                )

            booking.updated_at = datetime.now(UTC)


def process_aadhaar_job(booking_id: int, role: str, file_path: str):
    try:
        asyncio.run(_process_aadhaar_async(booking_id, role, file_path))
    except Exception as e:
        logger.error(f"Error processing Aadhaar job for booking {booking_id}: {e}")
