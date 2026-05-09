# app/models/aadhaar_job.py

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text
from datetime import datetime, UTC

from app.core.database import Base


class AadhaarJob(Base):
    __tablename__ = "aadhaar_jobs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # UUID
    booking_id: Mapped[int] = mapped_column(index=True)
    role: Mapped[str] = mapped_column(String(20))

    status: Mapped[str] = mapped_column(String(20))  # queued, processing, completed, failed

    result: Mapped[str | None] = mapped_column(Text)  # JSON string
    error: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(default=datetime.now(UTC))
    started_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]