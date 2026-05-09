from sqlalchemy import Integer, ForeignKey, String, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.booking import Booking
from app.schemas.enums import PersonRole


class BookingPerson(Base):
    __tablename__ = "booking_persons"

    id: Mapped[int] = mapped_column(primary_key=True)

    booking_id: Mapped[int] = mapped_column(Integer, ForeignKey("bookings.id"), nullable=False)

    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[PersonRole] = mapped_column(Enum(PersonRole), nullable=False)

    id_proof_type: Mapped[str] = mapped_column(String(50))  # aadhar
    id_proof_number: Mapped[str] = mapped_column(String(50), nullable=True)
    id_proof_file: Mapped[str] = mapped_column(String(255), nullable=True)  # path to uploaded file

    booking: Mapped["Booking"] = relationship("Booking")