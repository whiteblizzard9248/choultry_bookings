import enum
from typing import TYPE_CHECKING

from sqlalchemy import Enum, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, UTC

from app.core.database import Base
from app.schemas.enums import BookingStatus, BookingType

if TYPE_CHECKING:
    from app.models.booking_item import BookingItem
    from app.models.booking_person import BookingPerson
    from app.models.customer import Customer
    from app.models.payment import Payment


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)

    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id"), nullable=False)
    booking_type: Mapped[BookingType] = mapped_column(Enum(BookingType), nullable=False)

    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.DRAFT)
    # confirmed / cancelled / completed

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now(UTC))
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_by: Mapped[int | None] = mapped_column(Integer, nullable=True)

    customer: Mapped["Customer"] = relationship("Customer")
    items: Mapped[list["BookingItem"]] = relationship("BookingItem", back_populates="booking",cascade="all, delete-orphan")
    persons: Mapped[list["BookingPerson"]] = relationship(
        "BookingPerson",
        back_populates="booking",
        cascade="all, delete-orphan"
    )
    payments: Mapped[list["Payment"]] = relationship("Payment", back_populates="booking", cascade="all, delete-orphan")