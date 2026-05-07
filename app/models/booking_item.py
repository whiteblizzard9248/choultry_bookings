from datetime import date
from sqlalchemy import Integer, ForeignKey, Date, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

class BookingItem(Base):
    __tablename__ = "booking_items"

    id: Mapped[int] = mapped_column(primary_key=True)

    booking_id: Mapped[int] = mapped_column(Integer, ForeignKey("bookings.id"), nullable=False)
    hall_id: Mapped[int] = mapped_column(Integer, ForeignKey("halls.id"), nullable=False)
    booking_date: Mapped[date] = mapped_column(nullable=False)

    time_slot_id: Mapped[int] = mapped_column(Integer, ForeignKey("time_slots.id"), nullable=False)

    booking = relationship("Booking", back_populates="items")
    hall = relationship("Hall")
    time_slot = relationship("TimeSlot")

    __table_args__ = (
        UniqueConstraint(
            "hall_id", "booking_date", "time_slot_id",
            name="unique_hall_booking"
        ),
    )