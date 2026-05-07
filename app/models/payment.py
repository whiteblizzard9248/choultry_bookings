from sqlalchemy import Integer, ForeignKey, Float, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, UTC

from app.core.database import Base
from app.models.booking import Booking

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    booking_id: Mapped[int] = mapped_column(Integer, ForeignKey("bookings.id"), nullable=False)

    amount: Mapped[float] = mapped_column(Float, nullable=False)
    method: Mapped[str] = mapped_column(String(50))  # cash / upi / card
    status: Mapped[str] = mapped_column(String(50), default="completed")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now(UTC))

    booking: Mapped["Booking"] = relationship("Booking", back_populates="payments")