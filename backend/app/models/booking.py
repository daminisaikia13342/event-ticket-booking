
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.sql import func

from app.db.database import Base


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    event_id = Column(
        Integer,
        ForeignKey("events.id"),
        nullable=False,
        index=True
    )

    quantity = Column(Integer, nullable=False)

    total_price = Column(Float, nullable=False)

    booked_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    status = Column(
        String(20),
        nullable=False,
        default="confirmed"
    )
