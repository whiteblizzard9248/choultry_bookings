from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

class BlockedDate(Base):
    __tablename__ = "blocked_dates"

    id: Mapped[int] = mapped_column(primary_key=True)

    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id"), nullable=False)
    blocked_date: Mapped[date] = mapped_column(nullable=False)
    reason: Mapped[str] = mapped_column(String(255))

    __table_args__ = (
        UniqueConstraint("hall_id", "blocked_date", name="unique_blocked_date"),
    )