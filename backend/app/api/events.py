
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, update
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.event import Event
from app.models.user import User
from app.models.booking import Booking
from app.schemas.events import (
    EventCreate,
    EventResponse,
    AddSeatsRequest
)
from app.schemas.bookings import BookingCreate, BookingResponse
from app.api.dependencies import get_admin_user, get_current_user


router = APIRouter(
    prefix="/api/events",
    tags=["Events"]
)


# --------------------------------------------------
# LIST, SEARCH AND FILTER EVENTS
# --------------------------------------------------

@router.get("/", response_model=list[EventResponse])
def list_events(
    search: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Event)

    if search and search.strip():
        search_term = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Event.name.ilike(search_term),
                Event.event_code.ilike(search_term)
            )
        )

    if category and category.strip():
        query = query.filter(
            Event.category.ilike(category.strip())
        )

    return query.order_by(Event.event_date.asc()).all()


# --------------------------------------------------
# CREATE EVENT
# --------------------------------------------------

@router.post(
    "/",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED
)
def create_event(
    event_data: EventCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    existing_event = db.query(Event).filter(
        Event.event_code == event_data.event_code
    ).first()

    if existing_event:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists"
        )

    new_event = Event(**event_data.model_dump())

    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return new_event


# --------------------------------------------------
# UPDATE EVENT
# --------------------------------------------------

@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    event_data: EventCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    duplicate_event = db.query(Event).filter(
        Event.event_code == event_data.event_code,
        Event.id != event_id
    ).first()

    if duplicate_event:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists"
        )

    updated_data = event_data.model_dump()

    for field, value in updated_data.items():
        setattr(event, field, value)

    db.commit()
    db.refresh(event)

    return event


# --------------------------------------------------
# DELETE EVENT
# --------------------------------------------------

@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    db.delete(event)
    db.commit()

    return None


# --------------------------------------------------
# BOOK EVENT
# --------------------------------------------------

@router.post(
    "/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED
)
def book_event(
    event_id: int,
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    now = datetime.now(timezone.utc)
    event_date = event.event_date

    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)

    if event_date <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot book tickets for an event that has already started"
        )

    # Atomically decrement seats only when sufficient seats remain.
    seat_update = db.execute(
        update(Event)
        .where(
            Event.id == event_id,
            Event.available_seats >= booking_data.quantity
        )
        .values(
            available_seats=Event.available_seats - booking_data.quantity
        )
    )

    if seat_update.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not enough seats available"
        )

    total_price = event.price * booking_data.quantity

    booking = Booking(
        user_id=current_user.id,
        event_id=event.id,
        quantity=booking_data.quantity,
        total_price=total_price,
        status="confirmed"
    )

    db.add(booking)

    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise

    return booking


# --------------------------------------------------
# ADMIN: ADD EVENT SEATS
# --------------------------------------------------

@router.post(
    "/{event_id}/add-seats",
    response_model=EventResponse
)
def add_event_seats(
    event_id: int,
    seat_data: AddSeatsRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    event.available_seats += seat_data.quantity

    db.commit()
    db.refresh(event)

    return event
