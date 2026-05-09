
from fastapi import APIRouter, Depends, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.aadhaar_job import AadhaarJob
from app.schemas.aadhar_data import AadhaarJobResponse

router = APIRouter(prefix="/aadhaar-jobs", tags=["Bookings"])

@router.get("/{job_id}", response_model=AadhaarJobResponse)
async def get_aadhaar_job(job_id: str, db: AsyncSession = Depends(get_db)):

    job = await db.get(AadhaarJob, job_id)

    if not job:
        from fastapi import HTTPException
        raise HTTPException(404, "Job not found")

    return job