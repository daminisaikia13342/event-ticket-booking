
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import Base, engine
from app.models.user import User
from app.models.event import Event
from app.models.booking import Booking

from app.api.auth import router as auth_router
from app.api.events import router as events_router
from app.api.bookings import router as bookings_router


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Event Ticket Booking API",
    description="Backend API for an event ticket booking platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)


@app.get("/")
def root():
    return {"message": "Event Ticket Booking API is running"}
