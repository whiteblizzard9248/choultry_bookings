from enum import Enum

class BookingType(str, Enum):
    MARRIAGE = "marriage"
    OTHER = "other"


class PersonRole(str, Enum):
    BRIDE = "bride"
    GROOM = "groom"
    OTHER = "other"

class BookingStatus(str, Enum):
    DRAFT = "draft"
    PENDING_CONFIRMATION = "pending_confirmation"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"