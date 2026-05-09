# app/jobs/aadhaar_job.py

import asyncio
from datetime import datetime, UTC
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import SessionLocal
from app.models.aadhaar_job import AadhaarJob
from app.models.booking import Booking
from app.models.booking_person import BookingPerson
from app.schemas.enums import PersonRole
from app.utils.validate_aadhar import mask_aadhaar

from app.core.process_pool import process_pool
from app.jobs.aadhaar_process import extract_aadhaar_data


async def _process(job_id: str, booking_id: int, role: str, file_path: str):

    async with SessionLocal() as db:

        # -----------------------------
        # Mark processing
        # -----------------------------
        job = await db.get(AadhaarJob, job_id)
        if not job:
            return

        job.status = "processing"
        job.started_at = datetime.now(UTC)
        await db.commit()

    try:
        loop = asyncio.get_running_loop()

        data = await asyncio.wait_for(
            loop.run_in_executor(
                process_pool,
                extract_aadhaar_data,
                file_path
            ),
            timeout=20
        )

        if not data or "Aadhaar_Number" not in data:
            raise ValueError("Aadhaar extraction failed")

        async with SessionLocal() as db:
            async with db.begin():

                # update booking
                result = await db.execute(
                    select(Booking)
                    .where(Booking.id == booking_id)
                    .options(selectinload(Booking.persons))
                    .with_for_update()
                )

                booking = result.scalar_one_or_none()
                if not booking:
                    raise ValueError("Booking not found")

                aadhaar = mask_aadhaar(data["Aadhaar_Number"])

                existing = {p.role: p for p in booking.persons}

                if role in existing:
                    person = existing[PersonRole(role)]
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
                            id_proof_file=file_path
                        )
                    )

                # update job success
                job = await db.get(AadhaarJob, job_id)
                if job:
                    job.status = "completed"
                    job.result = str(data)
                    job.completed_at = datetime.now(UTC)

    except Exception as e:

        async with SessionLocal() as db:
            job = await db.get(AadhaarJob, job_id)
            if job:
                job.status = "failed"
                job.error = str(e)
                job.completed_at = datetime.now(UTC)
            await db.commit()


def process_aadhaar_job(job_id, booking_id, role, file_path):
    asyncio.run(_process(job_id, booking_id, role, file_path))