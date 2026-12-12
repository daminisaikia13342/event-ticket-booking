
from sqlalchemy import Column, DateTime, Float, Integer, String
from app.db.database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    venue = Column(String(200), nullable=False)
    category = Column(String(100), nullable=False)
    event_date = Column(DateTime(timezone=True), nullable=False)
    price = Column(Float, nullable=False)
    available_seats = Column(Integer, nullable=False, default=0)
