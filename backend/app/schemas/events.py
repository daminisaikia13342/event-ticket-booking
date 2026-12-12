
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EventCreate(BaseModel):
    event_code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    venue: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    event_date: datetime
    price: float = Field(ge=0)
    available_seats: int = Field(ge=0)


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_date: datetime
    price: float
    available_seats: int


class AddSeatsRequest(BaseModel):
    quantity: int = Field(ge=1)
